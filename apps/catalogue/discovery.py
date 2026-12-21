"""Public search eligibility and stable, asset-free structured data."""

from django.conf import settings
from django.db.models import F, Q
from django.urls import reverse

from apps.catalogue.models import Design

# Keep reviewed legacy pages. Require a complete capture and written context
# for automatic inclusion, and leave the separate UI library index alone.
INDEXABLE = (
    ~Q(kind=Design.Kind.UI_LIBRARY)
    & ~Q(screenshot="")
    & (
        ~Q(review_summary="")
        | (
            ~Q(thumbnail="")
            & ~Q(design_markdown="")
            & ~Q(description="")
            & ~Q(description=F("title"))
        )
    )
)


def absolute(path):
    return settings.SITE_URL.rstrip("/") + path


def reference_schema(design):
    return {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "name": design.title,
        "url": absolute(design.get_absolute_url()),
        "description": design.review_summary or design.description,
        "genre": design.get_kind_display(),
        "dateModified": design.updated_at.isoformat(),
        "keywords": [tag.name for tag in design.tags.all()],
    }


def ordered_examples(name, url, examples):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "url": url,
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": title, "url": absolute(path)}
            for i, (title, path) in enumerate(examples, 1)
        ],
    }


def journey_schema(flow):
    return ordered_examples(
        flow["title"],
        flow["url"],
        (
            (step["pattern"], reverse("design_detail", args=[step["design"]["id"]]))
            for step in flow["steps"]
        ),
    )
