from django import template
from django.urls import reverse
from django.utils.html import json_script
from django.utils.safestring import mark_safe

from apps.pages import social

register = template.Library()


@register.inclusion_tag("components/page_metadata.html")
def page_metadata(key):
    return social.page_metadata(key)


@register.inclusion_tag("components/page_metadata.html")
def docs_metadata(category, page):
    return social.docs_metadata(category, page)


@register.inclusion_tag("components/page_metadata.html")
def design_metadata(pk, title, review_summary=""):
    return social.metadata(
        f"{title} | TastefulKit",
        review_summary
        or f"Explore {title}, a public landing page design reference on TastefulKit.",
        reverse("design_detail", args=[pk]),
        reverse("design_social_image", args=[pk]),
        alt=f"{title} landing page preview, curated by TastefulKit",
        robots="index, follow" if review_summary else "noindex",
    )


@register.simple_tag
def structured_data(data):
    # Use Django's script-safe JSON encoding, changing only the MIME type.
    return mark_safe(
        json_script(data).replace('type="application/json"', 'type="application/ld+json"', 1)
    )


@register.inclusion_tag("components/page_metadata.html")
def reference_metadata(design):
    landing = design.kind == "landing_page"
    return social.metadata(
        f"{design.title} | TastefulKit",
        (design.review_summary or design.description or f"Explore {design.title} on TastefulKit.")[
            :160
        ],
        design.get_absolute_url(),
        reverse("design_social_image", args=[design.pk])
        if landing
        else social.static("brand/social-preview.png"),
        alt=f"{design.title} landing page preview, curated by TastefulKit"
        if landing
        else "TastefulKit design references",
        robots="index, follow" if design.indexable else "noindex",
    )
