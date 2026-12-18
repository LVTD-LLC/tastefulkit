from typing import Literal
from uuid import UUID

from django.db import transaction
from django.db.models import Exists, OuterRef
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from ninja import File, Router, Schema, UploadedFile
from ninja.errors import HttpError
from pydantic import Field

from apps.api.auth import api_key_auth, superuser_api_auth
from apps.catalogue.arena import eligible_designs
from apps.catalogue.ingestion import CaptureConflict, IngestionUnavailable, submit_design
from apps.catalogue.models import CaptureReceipt, Design
from apps.catalogue.moderation import can_publish, offer_review
from apps.catalogue.schemas import DesignIn, LedgerEntry, ScreenIn, ScreenLedger, SiteLinkIn
from apps.catalogue.services import design_detail, design_page, serialize_design
from apps.catalogue.sites import prepare_site, resolve_site

router = Router(tags=["designs"], auth=api_key_auth)


capture_router = Router(tags=["screen-captures"], auth=superuser_api_auth)


class ScreenOut(Schema):
    id: UUID
    published: bool


class ScreenCheck(Schema):
    status: Literal["missing", "conflict", "withheld", "ready"]
    id: UUID | None = None


def check_entry(entry, receipt, user_id):
    if not receipt:
        return ScreenCheck(status="missing")
    if receipt.design__submitted_by_id != user_id or receipt.digest != entry.digest:
        return ScreenCheck(status="conflict")
    desktop = receipt.design__viewport_width >= 768
    ready = receipt.visible and desktop == (receipt.platform == "desktop_web")
    return ScreenCheck(status="ready" if ready else "withheld", id=receipt.design_id)


@capture_router.post("/check", include_in_schema=False, response=list[ScreenCheck])
def check_screens(request, payload: ScreenLedger, response: HttpResponse):
    """Compare local preflight digests without reuploading, indexing or publishing."""
    response["Cache-Control"] = "private, no-store"
    visible = eligible_designs().filter(pk=OuterRef("design_id"), site__isnull=False)
    rows = (
        CaptureReceipt.objects.filter(key__in=[item.key for item in payload.entries])
        .annotate(visible=Exists(visible))
        .values_list(
            "key",
            "digest",
            "design_id",
            "platform",
            "visible",
            "design__submitted_by_id",
            "design__viewport_width",
            named=True,
        )
    )
    receipts = {row.key: row for row in rows}
    return [
        check_entry(item, receipts.get(item.key), request.auth.user_id) for item in payload.entries
    ]


class ScreenApproval(LedgerEntry):
    id: UUID
    review_version: str = Field(pattern=r"^[a-f0-9]{64}$")


class ApprovedBatch(ScreenLedger):
    entries: list[ScreenApproval] = Field(min_length=1, max_length=24)


@capture_router.post(
    "/publish",
    include_in_schema=False,
    response={200: list[ScreenOut], 401: dict, 409: dict, 422: dict},
)
@transaction.atomic
def publish_screens(request, payload: ApprovedBatch, response: HttpResponse):
    """First publication of an exact reviewed batch, never a replay or unhide."""
    response["Cache-Control"] = "private, no-store"
    designs = (
        Design.objects.select_for_update()
        .select_related("receipt")
        .filter(
            pk__in=[e.id for e in payload.entries],
            receipt__isnull=False,
            capture_status=Design.Status.READY,
        )
        .exclude(kind=Design.Kind.UI_LIBRARY)
        .exclude(screenshot="")
        .exclude(thumbnail="")
        .order_by("pk")
    )
    by_id = {d.pk: d for d in designs}
    for entry in payload.entries:
        d = by_id.get(entry.id)
        if (
            not can_publish(d, request.auth.user_id, entry.review_version)
            or d.receipt.key != entry.key
            or d.receipt.digest != entry.digest
            or (d.viewport_width >= 768) != (d.receipt.platform == "desktop_web")
        ):
            raise HttpError(409, "Check the reviewed draft and original receipt.")
    for d in by_id.values():
        d.published = True
        d.save(update_fields=["published", "updated_at"])
    return 200, [by_id[e.id] for e in payload.entries]


def persist_bundle(request, payload, screenshot, thumbnail, design_md, video):
    try:
        return submit_design(
            payload,
            request.auth.user,
            screenshot,
            thumbnail,
            design_md,
            video=video,
            repair=request.headers.get("X-Repair-Version"),
        )
    except ValueError as exc:
        raise HttpError(422, str(exc)) from None
    except CaptureConflict:
        raise HttpError(409, "Capture key or repair version conflict.") from None
    except IngestionUnavailable:
        raise HttpError(
            503, "Storage or indexing unavailable. Retry the complete submission."
        ) from None


@capture_router.post(
    "",
    include_in_schema=False,
    response={200: ScreenOut, 201: ScreenOut, 401: dict, 409: dict, 422: dict, 503: dict},
)
def create_screen(
    request,
    response: HttpResponse,
    payload: ScreenIn,
    screenshot: File[UploadedFile],
    thumbnail: File[UploadedFile],
    design_md: File[UploadedFile],
    video: File[UploadedFile] = None,
):
    """Submit an immutable screen state for moderation; never publish on upload."""
    design, created = persist_bundle(request, payload, screenshot, thumbnail, design_md, video)
    if created:
        offer_review(response, design)
    return (201 if created else 200), design


@router.post(
    "",
    auth=superuser_api_auth,
    include_in_schema=False,
    response={200: dict, 201: dict, 401: dict, 409: dict, 422: dict, 503: dict},
)
def create_design(
    request,
    payload: DesignIn,
    screenshot: File[UploadedFile],
    thumbnail: File[UploadedFile],
    design_md: File[UploadedFile],
    video: File[UploadedFile] = None,
):
    """Admin-only prepared submission: store supplied assets and index supplied vector.

    Multipart fields: payload (JSON), screenshot, thumbnail, design_md (UTF-8 DESIGN.md).
    No captures, transformations, inference or background enrichment are performed.
    """
    design, created = persist_bundle(request, payload, screenshot, thumbnail, design_md, video)
    return (201 if created else 200), serialize_design(
        design, admin=True, detail=True, include_design_markdown=True
    )


@router.get("", response={200: dict, 401: dict, 402: dict, 422: dict})
def list_designs(
    request,
    q: str = "",
    kind: str = "",
    tag: str = "",
    industry: str = "",
    page: int = 1,
    site: UUID | None = None,
    has_motion: bool = False,
):
    """Search published designs with text, semantic similarity, and filters."""
    return design_page(q, kind, tag, industry, page, site=site, has_motion=has_motion)


@router.get("/{design_id}", response={200: dict, 401: dict, 402: dict, 404: dict, 422: dict})
def get_design(request, response: HttpResponse, design_id: UUID):
    response["Cache-Control"] = "private, no-store"
    return design_detail(design_id, request.auth.user, admin_response=response)


@router.patch(
    "/{design_id}/site",
    auth=superuser_api_auth,
    include_in_schema=False,
    response={200: dict, 401: dict, 404: dict, 422: dict},
)
def link_design_site(request, design_id: UUID, payload: SiteLinkIn):
    """Attach or clear a site without replacing assets, guides, or embeddings."""
    try:
        data = prepare_site(payload.site.model_dump() if payload.site else None)
    except ValueError as exc:
        raise HttpError(422, str(exc)) from None
    with transaction.atomic():
        design = get_object_or_404(Design.objects.select_for_update(), pk=design_id)
        design.site = resolve_site(data)
        design.save(update_fields=["site", "updated_at"])
    return serialize_design(design, admin=True, detail=True, include_design_markdown=True)
