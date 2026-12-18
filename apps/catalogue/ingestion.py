"""The sole creation path: accept a complete, agent-prepared reference."""

import hashlib
import json
import logging
from uuid import uuid4

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.crypto import constant_time_compare
from django.utils.text import slugify

from apps.catalogue.artifacts import read_design_markdown, read_image
from apps.catalogue.models import CaptureReceipt, Design, Tag, UILibrary
from apps.catalogue.moderation import repair_version
from apps.catalogue.motion import read_video
from apps.catalogue.providers import public_url
from apps.catalogue.sites import prepare_site, resolve_site
from apps.catalogue.vector_store import (
    remove_vector,
    restore_vector,
    snapshot_vector,
    upsert_vector,
)

logger = logging.getLogger(__name__)


class CaptureConflict(Exception):
    pass


def capture_defaults(payload, shot, thumb, guide, clip):
    """Fingerprint normalized metadata and each artifact separately for safe replay."""
    metadata = json.dumps(payload.model_dump(mode="json"), sort_keys=True).encode()
    pieces = (metadata, shot, thumb, guide.encode(), clip or b"")
    hashes = [hashlib.sha256(piece).digest() for piece in pieces]
    return {
        **payload.capture.model_dump(),
        "digest": hashlib.sha256(b"".join(hashes)).hexdigest(),
        "screenshot_digest": hashes[1].hex(),
    }


def verify_capture(design, receipt, created):
    if not receipt:
        return
    if created:
        CaptureReceipt.objects.create(design=design, **receipt)
    elif not CaptureReceipt.objects.filter(design=design, digest=receipt["digest"]).exists():
        raise CaptureConflict


class IngestionUnavailable(Exception):
    pass


def _log_failure(event, design_id, exc):
    logger.warning(
        event,
        extra={
            "event.name": event,
            "design_id": str(design_id),
            "error.type": type(exc).__name__,
            "outcome": "failure",
        },
    )


def _cleanup_files(storage, names, design_id):
    for name in names:
        try:
            storage.delete(name)
        except Exception as exc:
            _log_failure("design.asset_cleanup.failed", design_id, exc)


def design_fingerprint(data, library, capture):
    identity_fields = (
        ("source_url", "kind") if library else ("source_url", "kind", "selector", "viewport_width")
    )
    identity = "\n".join(str(data[k]) for k in identity_fields)
    if capture:
        # Legacy identity fields cannot contain NUL. Keep the namespaces disjoint.
        identity = "screen-v1\0" + capture["key"]
    return hashlib.sha256(identity.encode()).hexdigest()


def store_images(design, shot, thumb, stored):
    for field, (content, extension) in (
        (design.screenshot, shot),
        (design.thumbnail, thumb),
    ):
        field.save(f"{design.pk}-{uuid4().hex}.{extension}", ContentFile(content), save=False)
        stored.append(field.name)


def submission_tags(tags):
    return sorted({slugify(tag) for tag in tags if slugify(tag)})


def guard_repair(design, repair, created, replace):
    if repair is None:
        return
    if created or not replace or not (current := repair_version(design)):
        raise CaptureConflict
    if not constant_time_compare(current, repair):
        raise CaptureConflict


def submit_design(
    payload, user, screenshot, thumbnail, design_md, *, library=False, video=None, repair=None
):
    if not user.is_active or not user.is_superuser:
        raise PermissionError("Only active administrators can submit designs.")
    data = payload.model_dump()
    capture = data.pop("capture", None)
    library_data = _prepare_library(payload, data, library)
    site_supplied = "site" in payload.model_fields_set
    site_data = prepare_site(data.pop("site"))
    replace = data.pop("replace_existing")
    vector = data.pop("embedding")
    tags = submission_tags(data.pop("tags"))
    data["source_url"] = public_url(data["source_url"])
    fingerprint = design_fingerprint(data, library, capture)
    data["design_markdown"] = read_design_markdown(design_md)
    shot = read_image(
        screenshot, viewport_width=None if data["selector"] else data["viewport_width"]
    )
    thumb = read_image(thumbnail, thumbnail=True)
    clip, metadata = prepare_motion(data, video, library)
    data.update(metadata)
    receipt = (
        capture_defaults(payload, shot[0], thumb[0], data["design_markdown"], clip)
        if capture
        else None
    )
    stored = []
    design_id = None
    previous = None
    index_updated = False
    storage = Design._meta.get_field("screenshot").storage
    try:
        with transaction.atomic():
            design, created = Design.objects.get_or_create(
                fingerprint=fingerprint, defaults={**data, "submitted_by": user, "published": False}
            )
            # Serializes duplicate/replacement requests for the same reference.
            design = Design.objects.select_for_update().get(pk=design.pk)
            design_id = design.pk
            guard_repair(design, repair, created, replace)
            verify_capture(design, receipt, created)
            if not created and not replace:
                return design, False
            if created or site_supplied:
                data["site"] = resolve_site(site_data)
            old_files = [
                field.name for field in (design.screenshot, design.thumbnail, design.video) if field
            ]
            previous = snapshot_vector(design.pk) if not created else None
            for key, value in data.items():
                setattr(design, key, value)
            store_images(design, shot, thumb, stored)
            _save_motion(design, clip, stored)
            design.capture_status = Design.Status.READY
            design.capture_error = design.embedding_error = ""
            design.processing_at = None
            if created:
                design.published = not capture
            else:
                # NULL identifies the original or pre-tracking bundle. Never trust captured_at.
                design.bundle_version = uuid4()
            design.review_summary = ""
            design.save()
            _save_library(design, library_data)
            design.tags.set([Tag.objects.get_or_create(name=tag)[0] for tag in tags])
            try:
                # Indexing supplied data is synchronous persistence, not enrichment.
                upsert_vector(design.pk, vector)
                index_updated = True
            except Exception:
                _restore_index(design.pk, previous)
                raise
            transaction.on_commit(lambda: _cleanup_files(storage, old_files, design.pk))
        return design, created
    except CaptureConflict:
        raise
    except Exception as exc:
        if index_updated:
            _restore_index(design_id, previous)
        _cleanup_files(storage, stored, design_id)
        _log_failure("design.ingestion.failed", design_id, exc)
        raise IngestionUnavailable from exc


def _restore_index(pk, previous):
    try:
        if previous is None:
            remove_vector(pk)
        else:
            restore_vector(previous)
    except Exception as exc:
        _log_failure("design.index_restore.failed", pk, exc)


def _prepare_library(payload, data, library):
    library_data = data.pop("library", None)
    if (data["kind"] == Design.Kind.UI_LIBRARY) != library or (library and library_data is None):
        raise ValueError("Submit UI libraries through /api/v1/ui-libraries with library metadata.")
    if library:
        library_data = payload.library.model_dump()
        library_data["pricing"] = [plan.model_dump(mode="json") for plan in payload.library.pricing]
        for field in ("website_url", "github_url", "pricing_url"):
            if library_data[field]:
                library_data[field] = public_url(library_data[field])
    return library_data


def _save_library(design, data):
    if data is not None:
        UILibrary.objects.update_or_create(design=design, defaults=data)


def prepare_motion(data, video, library):
    if bool(video) != bool(data["motion_notes"].strip()):
        raise ValueError("Video and non-empty motion_notes must be supplied together.")
    if library and video:
        raise ValueError("Motion previews are supported for design references only.")
    if video:
        return read_video(video)
    return None, {"video_width": None, "video_height": None, "video_duration": None}


def _save_motion(design, clip, stored):
    if clip:
        design.video.save(f"{design.pk}-{uuid4().hex}.mp4", ContentFile(clip), save=False)
        stored.append(design.video.name)
    else:
        design.video = ""
