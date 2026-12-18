"""Optimistic moderation. Only new drafts receive a private publication version."""

from django.utils.crypto import constant_time_compare, salted_hmac

from apps.catalogue.models import Design, ProductFlow


def version(record, purpose):
    subject = (
        f"{record._meta.label}:{record.pk}:{record.submitted_by_id}:"
        f"{record.site_id}:{record.updated_at.isoformat()}:{record.published}"
    )
    return salted_hmac(f"catalogue.{purpose}", subject, algorithm="sha256").hexdigest()


def offer_review(response, record):
    response["Cache-Control"] = "private, no-store"
    response["X-Review-Version"] = version(record, "publish")


def can_publish(record, user_id, reviewed):
    return (
        record is not None
        and not record.published
        and record.submitted_by_id == user_id
        and record.site_id is not None
        and constant_time_compare(version(record, "publish"), reviewed)
    )


def repair_version(design):
    if (
        not design.published
        or design.capture_status != Design.Status.READY
        or design.video
        or hasattr(design, "receipt")
        or ProductFlow.objects.filter(steps__contains=[{"design_id": str(design.pk)}]).exists()
    ):
        return None
    return version(design, "repair")
