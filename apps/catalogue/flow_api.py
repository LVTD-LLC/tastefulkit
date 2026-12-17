"""Private, retry-safe product flow submissions against existing reviewed captures."""

from typing import Annotated
from uuid import UUID

from django.db import transaction
from ninja import Router, Schema
from ninja.errors import HttpError
from pydantic import ConfigDict, Field, StringConstraints

from apps.api.auth import superuser_api_auth
from apps.catalogue.arena import eligible_designs
from apps.catalogue.models import ProductFlow
from apps.catalogue.schemas import Platform, RightsBasis, State

router = Router(tags=["flows"], auth=superuser_api_auth)
Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=160, pattern=r"^[^\p{Cc}]+$"),
]
Note = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=400, pattern=r"^[^\p{Cc}]+$"),
]


class StepIn(Schema):
    model_config = ConfigDict(extra="forbid")
    design_id: UUID
    pattern: Title
    state: State
    action: Note
    alternative: Note | None = None


class FlowIn(Schema):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=100)
    title: Title
    objective: Note
    platform: Platform
    rights_basis: RightsBasis
    steps: list[StepIn] = Field(min_length=2, max_length=24)
    expected_revision: int = Field(default=0, ge=0)


class FlowReceipt(Schema):
    id: UUID
    revision: int
    published: bool


def validate_receipts(payload, by_id):
    seen = set()
    for step in payload.steps:
        receipt = getattr(by_id[step.design_id], "receipt", None)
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
    sites = {d.site_id for d in by_id.values()}
    if len(ids) != len(payload.steps) or len(by_id) != len(ids) or len(sites) != 1 or None in sites:
        raise HttpError(422, "Use distinct visible visual captures linked to one site.")
    validate_receipts(payload, by_id)
    desktop = payload.platform == "desktop_web"
    if any((d.viewport_width >= 768) != desktop for d in by_id.values()):
        raise HttpError(422, "Capture widths must match the platform.")
    steps = [
        {**step.model_dump(mode="json"), "capture": by_id[step.design_id].screenshot.name}
        for step in payload.steps
    ]
    return {
        "site_id": sites.pop(),
        "steps": steps,
        "title": payload.title,
        "objective": payload.objective,
        "platform": payload.platform,
        "rights_basis": payload.rights_basis,
    }


@router.post(
    "",
    include_in_schema=False,
    response={201: FlowReceipt, 200: FlowReceipt, 401: dict, 409: dict, 422: dict},
)
@transaction.atomic
def submit_flow(request, payload: FlowIn):
    values = manifest(payload)
    flows = ProductFlow.objects.select_for_update()
    user = request.auth.user
    if not payload.expected_revision:
        flow, created = flows.get_or_create(
            key=payload.key, defaults={**values, "submitted_by": user}
        )
        if created:
            return 201, flow
    else:
        flow = flows.filter(key=payload.key).first()
    if flow and all(getattr(flow, k) == v for k, v in values.items()):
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
    return 200, flow
