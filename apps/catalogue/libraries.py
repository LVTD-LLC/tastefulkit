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


@never_cache
def directory(request):
    query = clean_search_text(request.GET.get("q", ""))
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
    return render(
        request,
        "catalogue/ui_library_detail.html",
        {
            "design": design,
            "library": design.ui_library,
            "comparison_guides": roundups_for_library(design.get_absolute_url()),
            "canonical_url": settings.SITE_URL.rstrip("/") + design.get_absolute_url(),
        },
    )
