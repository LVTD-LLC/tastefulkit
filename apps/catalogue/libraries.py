"""Public UI library directory and shared metadata serialization."""

import re

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache

from apps.catalogue.models import Design
from apps.catalogue.navigation import discovery_navigation
from apps.catalogue.services import clean_search_text, visible_designs
from apps.pages.blog import roundups_for_library


def visible_libraries():
    return (
        visible_designs()
        .filter(kind=Design.Kind.UI_LIBRARY, ui_library__isnull=False)
        .select_related("ui_library", "site")
        .prefetch_related("tags")
    )


def library_metadata(design):
    item = getattr(design, "ui_library", None)
    if item is None:
        return None
    return {
        "website_url": item.website_url,
        "github_url": item.github_url,
        "frameworks": item.frameworks,
        "notes": item.notes,
        "pricing": item.pricing,
        "pricing_url": item.pricing_url,
        "pricing_checked_at": item.pricing_checked_at.isoformat()
        if item.pricing_checked_at
        else None,
    }


TITLE_LIMIT = 65
DESCRIPTION_LIMIT = 160
MIN_SUMMARY = 100


def _framework_labels(library):
    labels = [str(label).strip() for label in (library.frameworks or []) if str(label).strip()]
    specific = [label for label in labels if "agnostic" not in label.casefold()]
    if specific:
        return specific
    return ["Framework-agnostic"] if labels else []


def _pricing_phrase(library):
    billing = {plan.get("billing") for plan in library.pricing or [] if isinstance(plan, dict)}
    if not billing:
        return ""
    if billing == {"free"}:
        phrase = "Free"
    elif "free" in billing:
        phrase = "Free and paid plans"
    else:
        phrase = "Paid plans"
    if library.pricing_checked_at:
        phrase += f" (checked {library.pricing_checked_at:%b %Y})"
    return phrase + "."


def _truncate_words(text, limit):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:.-")
    return cut + "…"


def library_search_meta(design, library, has_comparisons=False):
    """Search title and description that say what the detail page offers.

    Only uses catalogue fields that render on the page: name, framework labels,
    confirmed pricing billing types and the pricing check date.
    """
    name = design.title
    labels = _framework_labels(library)
    title = f"{name} — UI library · TastefulKit"
    for count in (2, 1):
        candidate = f"{name} — {' & '.join(labels[:count])} UI library · TastefulKit"
        if labels and len(candidate) <= TITLE_LIMIT:
            title = candidate
            break

    facts = []
    if labels == ["Framework-agnostic"]:
        facts.append("Framework-agnostic.")
    elif labels:
        facts.append(f"For {', '.join(labels[:3])}.")
    pricing = _pricing_phrase(library)
    if pricing:
        facts.append(pricing)
    page_contents = "Landing page screenshot"
    facts.append(f"{page_contents} and comparisons." if has_comparisons else f"{page_contents}.")
    # Keep at least ~100 characters of the library's own description; drop the
    # lowest-priority facts (page contents, then pricing) when space is tight.
    wanted = min(MIN_SUMMARY, len(" ".join((design.description or "").split())) + 1)
    while facts and DESCRIPTION_LIMIT - len(" ".join(facts)) - 1 < wanted:
        facts.pop()
    suffix = " ".join(facts)
    budget = DESCRIPTION_LIMIT - len(suffix) - 1
    summary = _truncate_words(design.description or "", budget)
    if summary and summary[-1] not in ".!?…":
        summary += "."
    description = f"{summary} {suffix}".strip()
    return {
        "title": title,
        "og_title": title.removesuffix(" · TastefulKit"),
        "description": description,
    }


def library_results(query=""):
    items = visible_libraries()
    for word in clean_search_text(query).split()[:12]:
        matches = (
            Q(title__icontains=word)
            | Q(description__icontains=word)
            | Q(ui_library__notes__icontains=word)
            | Q(ui_library__frameworks__icontains=word)
        )
        if word.casefold() == "solidjs":
            # Match the framework label, not descriptions containing the adjective "solid".
            matches |= Q(ui_library__frameworks__icontains='"Solid"')
        items = items.filter(matches)
    return items


COMPARISON_SEPARATOR = re.compile(r"\s+(?:vs\.?|versus)\s+", re.IGNORECASE)


def name_key(value):
    """Compare library names without case, spaces or punctuation: shadcn vue == shadcn-vue."""
    return re.sub(r"[\W_]+", "", value.casefold())


def comparison_sides(query):
    """Split 'Reka UI vs shadcn' into named sides; ordinary searches return no sides."""
    sides = [side.strip() for side in COMPARISON_SEPARATOR.split(query)]
    if len(sides) < 2 or len(sides) > 4 or not all(name_key(side) for side in sides):
        return []
    return sides


def name_rank(items, query, sides):
    """Rank exact library names first, then (for comparisons) names starting with a side."""
    keys = [name_key(side) for side in sides] or [name_key(query)]
    whens = []
    for pk, title in items.values_list("pk", "title"):
        title_key = name_key(title)
        rank = next((i for i, key in enumerate(keys) if key and title_key == key), None)
        if rank is None and sides:
            rank = next(
                (len(keys) + i for i, key in enumerate(keys) if title_key.startswith(key)),
                None,
            )
        if rank is not None:
            whens.append(When(pk=pk, then=Value(rank)))
    if not whens:
        return None
    return Case(*whens, default=Value(2 * len(keys)), output_field=IntegerField())


def ranked_libraries(query):
    sides = comparison_sides(query)
    if sides:
        # A comparison names several libraries; show each side instead of
        # requiring one library to mention every word, including "vs".
        matches = Q()
        for side in sides:
            matches |= Q(pk__in=library_results(side).values("pk"))
        items = visible_libraries().filter(matches)
    else:
        items = library_results(query)
    if query:
        ordering = []
        rank = name_rank(items, query, sides)
        if rank is not None:
            items = items.alias(name_rank=rank)
            ordering.append("name_rank")
        # A framework-first category query is not the same as a library name
        # or a comparison. Prefer explicit labels without filtering text matches.
        category = re.fullmatch(
            r"(react|vue|svelte)\s+ui(?:\s+(?:widgets?|components?|tables?|libraries|kits?))?",
            query,
            re.IGNORECASE,
        )
        if category:
            framework = category[1].lower()
            label = rf'"{framework}(?:\s+\d+(?:\.\d+)*)?"'
            items = items.alias(framework_match=Q(ui_library__frameworks__iregex=label))
            ordering.append("-framework_match")
        items = items.order_by(*ordering, *Design._meta.ordering)
    return items


@never_cache
def directory(request):
    query = clean_search_text(request.GET.get("q", ""))
    items = ranked_libraries(query)
    alternative = ""
    words = query.split()
    if "headless" in query.casefold().split() and any(
        word.casefold() not in {"headless", "ui"} for word in words
    ):
        candidate = " ".join(
            "unstyled" if word.casefold() == "headless" else word for word in words
        )
        if library_results(candidate).exists():
            alternative = candidate
    page = Paginator(items, 24).get_page(request.GET.get("page"))
    return render(
        request,
        "catalogue/ui_libraries.html",
        {
            "page": page,
            "q": query,
            "alternative": alternative,
            **discovery_navigation(Design.Kind.UI_LIBRARY, "explore"),
            "canonical_url": settings.SITE_URL.rstrip("/") + "/ui-libraries/",
        },
    )


@never_cache
def detail(request, pk):
    design = get_object_or_404(visible_libraries(), pk=pk)
    comparison_guides = roundups_for_library(design.get_absolute_url())
    return render(
        request,
        "catalogue/ui_library_detail.html",
        {
            "design": design,
            "library": design.ui_library,
            "comparison_guides": comparison_guides,
            "search_meta": library_search_meta(
                design, design.ui_library, has_comparisons=bool(comparison_guides)
            ),
            "canonical_url": settings.SITE_URL.rstrip("/") + design.get_absolute_url(),
        },
    )
