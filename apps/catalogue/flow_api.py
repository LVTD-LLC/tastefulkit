"""Private, retry-safe product flow submissions against existing reviewed captures."""

from uuid import UUID

from django.db import transaction
from django.http import HttpResponse
from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import ConfigDict, Field

from apps.api.auth import superuser_api_auth
from apps.catalogue.arena import eligible_designs
from apps.catalogue.models import ProductFlow
from apps.catalogue.moderation import can_publish, offer_review
from apps.catalogue.schemas import FlowFields, FlowPlan, ScreenLedger, StepFields

router = Router(tags=["flows"], auth=superuser_api_auth)


class StepIn(StepFields):
    design_id: UUID


class FlowIn(FlowFields[StepIn]):
    pass


class FlowReceipt(Schema):
    id: UUID
    revision: int
    published: bool


class FlowApproval(Schema):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    revision: int = Field(ge=1)
    review_version: str = Field(pattern=r"^[a-f0-9]{64}$")
    manifest: FlowIn


def validate_receipts(payload, by_id):
    seen = set()
    for step in payload.steps:
        design = by_id[step.design_id]
        if payload.rights_basis == "no_prohibition_found" and design.video:
            raise HttpError(422, "Screenshot review does not cover video.")
        receipt = getattr(design, "receipt", None)
        if not receipt:
            continue
        if (receipt.platform, receipt.state, receipt.rights_basis) != (
            payload.platform,
            step.state,
            payload.rights_basis,
        ):
            raise HttpError(422, "Step conflicts with the capture platform, state or rights basis.")
        if receipt.screenshot_digest in seen:
            raise HttpError(422, "Distinct states require distinct screenshots.")
        seen.add(receipt.screenshot_digest)


def validate_captures(payload, by_id):
    ids = {step.design_id for step in payload.steps}
    sites = {d.site_id for d in by_id.values()}
    if len(ids) != len(payload.steps) or set(by_id) != ids or len(sites) != 1 or None in sites:
        raise HttpError(422, "Use distinct visible visual captures linked to one site.")
    validate_receipts(payload, by_id)
    desktop = payload.platform == "desktop_web"
    if any((d.viewport_width >= 768) != desktop for d in by_id.values()):
        raise HttpError(422, "Capture widths must match the platform.")
    return sites.pop()


def manifest(payload):
    ids = {step.design_id for step in payload.steps}
    designs = (
        eligible_designs()
        .select_for_update()
        .filter(pk__in=ids)
        .prefetch_related("receipt")
        .order_by("pk")
    )
    by_id = {d.pk: d for d in designs}
    site_id = validate_captures(payload, by_id)
    steps = [
        {**step.model_dump(mode="json"), "capture": by_id[step.design_id].screenshot.name}
        for step in payload.steps
    ]
    return {
        "site_id": site_id,
        "steps": steps,
        "title": payload.title,
        "objective": payload.objective,
        "platform": payload.platform,
        "rights_basis": payload.rights_basis,
    }


class ResolutionIn(ScreenLedger):
    plan: FlowPlan


@router.post(
    "/resolve",
    include_in_schema=False,
    response={200: FlowIn, 401: dict, 409: dict, 422: dict},
)
def resolve_flow(request, payload: ResolutionIn, response: HttpResponse):
    """Build a reviewable submission, never a draft, from exact owned receipts."""
    response["Cache-Control"] = "private, no-store"
    plan = payload.plan
    keys = [step.capture_key for step in plan.steps]
    if keys != [item.key for item in payload.entries]:
        raise HttpError(422, "Supply the exact capture ledger in plan order.")
    # Resolve visibility, ownership and provenance together in a single read.
    designs = (
        eligible_designs()
        .filter(receipt__key__in=keys, submitted_by_id=request.auth.user_id)
        .select_related("receipt")
    )
    receipts = {design.receipt.key: design.receipt for design in designs}
    if any(
        item.key not in receipts or receipts[item.key].digest != item.digest
        for item in payload.entries
    ):
        raise HttpError(409, "Check the original capture receipts before resolving.")
    steps = [
        StepIn(
            **step.model_dump(exclude={"capture_key"}),
            design_id=receipts[step.capture_key].design_id,
        )
        for step in plan.steps
    ]
    submission = FlowIn(**plan.model_dump(exclude={"steps"}), steps=steps)
    validate_captures(submission, {d.pk: d for d in designs})
    return 200, submission


def matches_manifest(flow, values):
    return all(getattr(flow, k) == v for k, v in values.items())


@router.post(
    "/check",
    include_in_schema=False,
    response={200: FlowReceipt, 401: dict, 404: dict, 409: dict, 422: dict},
)
@transaction.atomic
def check_flow(request, payload: FlowIn, response: HttpResponse):
    """Reconcile the exact submission after a timeout without replaying a write."""
    response["Cache-Control"] = "private, no-store"
    values = manifest(payload)
    flow = ProductFlow.objects.filter(key=payload.key).first()
    if not flow:
        raise HttpError(404, "No current flow for this key. Check for withdrawals before retrying.")
    if flow.submitted_by_id != request.auth.user_id or not matches_manifest(flow, values):
        raise HttpError(409, "Check the original submitter and reviewed manifest.")
    return 200, flow


@router.post(
    "/publish",
    include_in_schema=False,
    response={200: FlowReceipt, 401: dict, 409: dict, 422: dict},
)
@transaction.atomic
def publish_flow(request, payload: FlowApproval, response: HttpResponse):
    """Publish only the reviewed revision with all current steps still eligible."""
    response["Cache-Control"] = "private, no-store"
    values = manifest(payload.manifest)
    flow = (
        ProductFlow.objects.select_for_update()
        .filter(pk=payload.id, revision=payload.revision, key=payload.manifest.key)
        .first()
    )
    if not can_publish(flow, request.auth.user_id, payload.review_version) or not matches_manifest(
        flow, values
    ):
        raise HttpError(409, "Check the reviewed flow revision and manifest.")
    flow.published = True
    flow.save(update_fields=["published", "updated_at"])
    return 200, flow


@router.post(
    "",
    include_in_schema=False,
    response={201: FlowReceipt, 200: FlowReceipt, 401: dict, 409: dict, 422: dict},
)
@transaction.atomic
def submit_flow(request, payload: FlowIn, response: HttpResponse):
    values = manifest(payload)
    flows = ProductFlow.objects.select_for_update()
    user = request.auth.user
    if not payload.expected_revision:
        flow, created = flows.get_or_create(
            key=payload.key, defaults={**values, "submitted_by": user}
        )
        if created:
            offer_review(response, flow)
            return 201, flow
    else:
        flow = flows.filter(key=payload.key).first()
    if flow and matches_manifest(flow, values):
        return 200, flow
    if not flow or flow.revision != payload.expected_revision:
        raise HttpError(
            409, "Key or revision conflict. Check the current manifest before replacing."
        )
    for key, value in values.items():
        setattr(flow, key, value)
    flow.revision += 1
    flow.published = False
    flow.submitted_by = user
    flow.save()
    offer_review(response, flow)
    return 200, flow
