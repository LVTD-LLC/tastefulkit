from uuid import UUID

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from ninja import File, Router, Schema, UploadedFile
from ninja.errors import HttpError

from apps.api.auth import api_key_auth, superuser_api_auth
from apps.catalogue.ingestion import CaptureConflict, IngestionUnavailable, submit_design
from apps.catalogue.models import Design
from apps.catalogue.schemas import DesignIn, ScreenIn, SiteLinkIn
from apps.catalogue.services import design_detail, design_page, serialize_design
from apps.catalogue.sites import prepare_site, resolve_site

router = Router(tags=["designs"], auth=api_key_auth)


capture_router = Router(tags=["screen-captures"], auth=superuser_api_auth)


class ScreenOut(Schema):
    id: UUID
    published: bool


def persist_bundle(request, payload, screenshot, thumbnail, design_md, video):
    try:
        return submit_design(
            payload, request.auth.user, screenshot, thumbnail, design_md, video=video
        )
    except ValueError as exc:
        raise HttpError(422, str(exc)) from None
    except CaptureConflict:
        raise HttpError(409, "Capture key already used for a different bundle.") from None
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
    payload: ScreenIn,
    screenshot: File[UploadedFile],
    thumbnail: File[UploadedFile],
    design_md: File[UploadedFile],
    video: File[UploadedFile] = None,
):
    """Submit an immutable screen state for moderation; never publish on upload."""
    design, created = persist_bundle(request, payload, screenshot, thumbnail, design_md, video)
    return (201 if created else 200), design


@router.post(
    "",
    auth=superuser_api_auth,
    include_in_schema=False,
    response={200: dict, 201: dict, 401: dict, 422: dict, 503: dict},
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
    return design_detail(design_id, request.auth.user)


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
