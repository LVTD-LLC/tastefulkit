import hashlib
import json
from uuid import UUID

from django.core.paginator import Paginator
from django.db.models import Q, Value
from django.shortcuts import get_object_or_404

from apps.catalogue.models import Design, Tag
from apps.catalogue.moderation import repair_version
from apps.catalogue.providers import embed
from apps.catalogue.retrieval import (
    diverse,
    intent_from_terms,
    related_ids,
    requested_states,
    task_matches,
    task_terms,
    with_task_state,
)
from apps.catalogue.vector_store import search_vectors


def visible_designs(*, has_motion=False):
    designs = Design.objects.filter(published=True, capture_status=Design.Status.READY).defer(
        "embedding"
    )
    return designs.exclude(video="") if has_motion else designs


def search_designs(
    query="", kind="", tag="", industry="", *, saved_by=None, site="", has_motion=False
):
    query, kind, tag, industry = [clean_search_text(v) for v in (query, kind, tag, industry)]
    designs = (
        visible_designs(has_motion=has_motion)
        .select_related("site", "ui_library")
        .prefetch_related("tags")
    )
    if site:
        try:
            designs = designs.filter(site_id=UUID(str(site)))
        except ValueError:
            designs = designs.none()
    if kind:
        designs = designs.filter(kind=kind)
    if tag:
        designs = designs.filter(tags__name=tag)
    if industry:
        designs = designs.filter(industry__iexact=industry)
    if saved_by is not None:
        designs = designs.filter(saves__user=saved_by)
    designs = designs.distinct()
    if not query.strip():
        return designs, "recent"
    query = query.strip()[:300]
    designs = designs.defer("design_markdown")
    designs = with_task_state(designs, query, filter_mismatch=True)
    terms = task_terms(query)
    intent = intent_from_terms(terms)
    if intent:
        candidates = designs.filter(kind=intent.kind)
        return intent.ranked(candidates), "text"
    if requested_states(query, "") or terms & {"dark_theme", "light_theme"} or terms == {"minimal"}:
        candidates = designs.exclude(kind=Design.Kind.UI_LIBRARY).annotate(
            match_basis=Value("task_metadata")
        )
        return diverse(task_matches(candidates, query)), "text"
    return hybrid_search(designs, query)


def hybrid_search(designs, query):
    lexical = designs
    for word in query.split()[:12]:
        lexical = lexical.filter(
            Q(title__icontains=word)
            | Q(description__icontains=word)
            | Q(review_summary__icontains=word)
            | Q(tags__name__icontains=word)
            | Q(industry__icontains=word)
        )
    lexical_ids = list(lexical.values_list("id", flat=True).distinct())
    try:
        query_vector = embed(query)
        ranked = search_vectors(designs, query_vector)
    except Exception:
        return lexical.annotate(match_basis=Value("keyword")).distinct(), "text"
    literal = set(lexical_ids)
    ids = lexical_ids + related_ids(ranked, literal)
    by_id = {design.pk: design for design in designs.filter(pk__in=ids)}
    for pk, design in by_id.items():
        design.match_basis = "keyword" if pk in literal else "similarity"
    return [by_id[pk] for pk in ids if pk in by_id], "semantic"


def serialize_design(design, *, admin=False, detail=False, include_design_markdown=False):
    result = {
        "id": str(design.pk),
        "title": design.title,
        "source_url": design.source_url,
        "site": {"id": str(design.site_id), "name": design.site.name, "url": design.site.url}
        if design.site_id
        else None,
        "description": design.description,
        "kind": design.kind,
        "industry": design.industry,
        "tags": [tag.name for tag in design.tags.all()],
        "selector": design.selector,
        "viewport_width": design.viewport_width,
        "capture_status": design.capture_status,
        "screenshot_url": design.screenshot.url if design.screenshot else None,
        "video_url": design.video.url if design.video else None,
        "motion_notes": design.motion_notes,
        "video_width": design.video_width,
        "video_height": design.video_height,
        "video_duration": design.video_duration,
        "thumbnail_url": design.thumbnail.url if design.thumbnail else None,
        "created_at": design.created_at.isoformat(),
        "captured_at": design.captured_at.isoformat() if design.captured_at else None,
    }
    if design.kind == Design.Kind.UI_LIBRARY:
        from apps.catalogue.libraries import library_metadata

        result["library"] = library_metadata(design)
    if detail:
        result["design_markdown"] = (
            (design.design_markdown or None) if include_design_markdown else None
        )
        result["design_markdown_locked"] = (
            bool(design.design_markdown) and not include_design_markdown
        )
    if admin:
        result.update(capture_error=design.capture_error, embedding_error=design.embedding_error)
    return result


def clean_search_text(value):
    return value.replace("\x00", "").encode("utf-8", "replace").decode()[:300]


def shortlist_item(design):
    """Reuse prefetched evidence without changing admin submission responses."""
    item = serialize_design(design)
    if basis := getattr(design, "match_basis", None):
        item["match_basis"] = basis
    if design.kind != Design.Kind.UI_LIBRARY:
        item["reference_version"] = reference_version(design)
    return item


def design_page(query="", kind="", tag="", industry="", page=1, *, site="", has_motion=False):
    """Shared REST/MCP search, visibility, pagination and screenshot serialization."""
    designs, mode = search_designs(query, kind, tag, industry, site=site, has_motion=has_motion)
    pager = Paginator(designs, 24)
    current = pager.get_page(page)
    return {
        "items": [shortlist_item(design) for design in current],
        "page": current.number,
        "pages": pager.num_pages,
        "total": pager.count,
        "search_mode": mode,
    }


def reference_version(design):
    """Bind the citation to a capture and its local task evidence, not signed URLs."""
    fields = [
        str(design.pk),
        design.screenshot.name,
        design.viewport_width,
        design.kind,
        design.title,
        design.industry,
        sorted(tag.name for tag in design.tags.all()),
    ]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def guide_version(design_id, markdown):
    """Editorial updates need not replace the screenshot or its evidence."""
    if not markdown:
        return None
    return hashlib.sha256(f"{design_id}:{markdown}".encode()).hexdigest()


def design_detail(design_id, user, *, expected_version=None, admin_response=None):
    admin = user.is_active and user.is_superuser
    designs = (
        Design.objects.select_related("site", "ui_library").defer("embedding")
        if admin
        else visible_designs()
    )
    design = get_object_or_404(
        designs.select_related("site", "ui_library").prefetch_related("tags"), pk=design_id
    )
    if admin and admin_response is not None and (repair := repair_version(design)):
        admin_response["X-Repair-Version"] = repair
    version = reference_version(design)
    if expected_version is not None and version != expected_version:
        raise ValueError("Reference changed. Refresh your shortlist before inspecting it.")
    result = serialize_design(
        design,
        admin=admin,
        detail=True,
        include_design_markdown=user.is_authenticated and user.is_active,
    )

    result["reference_version"] = version
    result["guide_version"] = guide_version(design.pk, result["design_markdown"])
    result["related_designs"] = [shortlist_item(item) for item in related_designs(design)[:6]]
    return result


def related_designs(design):
    if not design.site_id:
        return visible_designs().none()
    return (
        visible_designs()
        .select_related("site", "ui_library")
        .filter(site_id=design.site_id)
        .exclude(pk=design.pk)
        .prefetch_related("tags")
    )


def visible_kinds():
    kinds = set(visible_designs().order_by().values_list("kind", flat=True).distinct())
    return [(value, label) for value, label in Design.Kind.choices if value in kinds]


def design_filters(page=1):
    """Discover filter values from visible designs only, in bounded pages."""
    visible = visible_designs()
    tags = Tag.objects.filter(designs__in=visible).order_by("name").distinct()
    industries = (
        visible.exclude(industry="")
        .order_by("industry")
        .values_list("industry", flat=True)
        .distinct()
    )
    tag_page = Paginator(tags.values_list("name", flat=True), 100).get_page(page)
    industry_page = Paginator(industries, 100).get_page(page)
    return {
        "kinds": [{"value": value, "label": label} for value, label in visible_kinds()],
        "tags": list(tag_page),
        "industries": list(industry_page),
        "tags_page": tag_page.number,
        "tags_pages": tag_page.paginator.num_pages,
        "industries_page": industry_page.number,
        "industries_pages": industry_page.paginator.num_pages,
    }
