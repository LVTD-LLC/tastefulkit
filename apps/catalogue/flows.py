"""Resolve complete flow manifests against current visibility before any serialization."""

from itertools import batched

from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404
from django.urls import reverse

from apps.catalogue.arena import eligible_designs
from apps.catalogue.context import preview
from apps.catalogue.models import Design, ProductFlow
from apps.catalogue.retrieval import FILLER, VIEWPORTS, diverse, labels, matches_viewport, tokens


def published_flows(platform="", flow_id=None, *, containing=None):
    flows = ProductFlow.objects.filter(published=True, site__isnull=False).select_related("site")
    if containing:
        flows = flows.filter(
            site_id=containing.site_id, steps__contains=[{"design_id": str(containing.pk)}]
        )
    if platform:
        flows = flows.filter(platform=platform)
    if flow_id:
        flows = flows.filter(pk=flow_id)
    for batch in batched(flows.iterator(chunk_size=32), 32, strict=False):
        ids = {step["design_id"] for flow in batch for step in flow.steps}
        captures = eligible_designs().filter(pk__in=ids).prefetch_related("tags")
        designs = {str(d.pk): d for d in captures}
        for flow in batch:
            if all(current(flow, step, designs.get(step["design_id"])) for step in flow.steps):
                yield flow, designs


def current(flow, step, design):
    return (
        design is not None
        and design.site_id == flow.site_id
        and design.screenshot.name == step["capture"]
        and (design.viewport_width >= 768) == (flow.platform == "desktop_web")
    )


def summary(flow):
    return {
        "id": str(flow.pk),
        "url": settings.SITE_URL.rstrip("/") + reverse("product_flow", args=[flow.pk]),
        "title": flow.title,
        "site": flow.site.name,
        "platform": flow.platform,
        "objective": flow.objective,
        "step_count": len(flow.steps),
    }


def screen(index, step, design):
    return {
        "position": index,
        **{k: step[k] for k in ("pattern", "state", "action", "alternative")},
        "design": preview(design),
        "has_motion": bool(design.video),
    }


def flow_detail(flow_id):
    for flow, designs in published_flows(flow_id=flow_id):
        return {
            **summary(flow),
            "steps": [screen(i, s, designs[s["design_id"]]) for i, s in enumerate(flow.steps, 1)],
        }
    raise Http404


def matches(query, platform, state, screens):
    terms = tokens(query) - FILLER
    for flow, designs in published_flows(platform):
        common = tokens(f"{flow.site.name} {flow.title} {flow.objective}")
        for i, step in enumerate(flow.steps, 1):
            if state and step["state"] != state:
                continue
            design = designs[step["design_id"]]
            text = f"{step['pattern']} {step['state']} {step['action']} {design.title}"
            evidence = common | tokens(text) | tokens(f"{step['state']} state")
            if matches_viewport(terms, design) and terms - VIEWPORTS <= evidence:
                yield flow, i, step, design
                if not screens:
                    break


def standalone(query, platform, state, included):
    """Independently moderated screens, never inferred steps or draft manifest fields."""
    candidates = (
        eligible_designs()
        .filter(receipt__isnull=False, site__isnull=False)
        .select_related("site", "receipt")
        .only(
            "id",
            "title",
            "kind",
            "thumbnail",
            "viewport_width",
            "video",
            "site__name",
            "receipt__state",
            "receipt__platform",
        )
        .prefetch_related("tags")
    )
    if platform:
        candidates = candidates.filter(receipt__platform=platform)
    if state:
        candidates = candidates.filter(receipt__state=state)
    terms = tokens(query) - FILLER
    for design in candidates.iterator(chunk_size=64):
        if design.pk in included:
            continue
        receipt = design.receipt
        if (design.viewport_width >= 768) != (receipt.platform == "desktop_web"):
            continue
        metadata = tokens(f"{design.site.name} {design.kind} {receipt.state}")
        evidence = metadata | labels(design) | tokens(f"{receipt.state} state")
        if matches_viewport(terms, design) and terms - VIEWPORTS <= evidence:
            yield design


def standalone_summary(design):
    return {
        "source": "standalone",
        "id": None,
        "url": settings.SITE_URL.rstrip("/") + design.get_absolute_url(),
        "site": design.site.name,
        "platform": design.receipt.platform,
        "match": {
            "position": None,
            "state": design.receipt.state,
            "design": preview(design),
            "has_motion": bool(design.video),
        },
    }


def search_flows(query, platform, state, page, *, screens=False):
    results = list(matches(query, platform, state, screens))
    if screens:
        included = {design.pk for _, _, _, design in results}
        results.extend(standalone(query, platform, state, included))
    pager = Paginator(results, 8)
    current_page = pager.get_page(page)
    items = []
    for result in current_page:
        if isinstance(result, Design):
            items.append(standalone_summary(result))
        else:
            flow, i, step, design = result
            items.append({"source": "flow", **summary(flow), "match": screen(i, step, design)})
    return {
        "items": items,
        "total": pager.count,
        "page": current_page.number,
        "pages": pager.num_pages,
    }


def related_flows(design):
    if not design.site_id:
        return []
    links = []
    for flow, _ in published_flows(containing=design):
        for i, step in enumerate(flow.steps, 1):
            if step["design_id"] == str(design.pk):
                links.append((flow, i))
                break
        if len(links) == 4:
            break
    return links


SECTIONS = {
    k.value: k.label
    for k in (
        Design.Kind.HERO,
        Design.Kind.CTA,
        Design.Kind.NAVIGATION,
        Design.Kind.FOOTER,
        Design.Kind.AUTH_FORM,
    )
}


def search_sections(query, kind, page):
    """Match only prepared section captures; no inferred crops or external inference."""
    terms = tokens(query) - FILLER - {"sections", "section"}
    candidates = (
        eligible_designs()
        .filter(kind__in=SECTIONS)
        .only(
            "id",
            "title",
            "kind",
            "industry",
            "site__name",
            "source_url",
            "viewport_width",
            "thumbnail",
        )
        .select_related("site")
        .prefetch_related("tags")
    )
    if kind:
        candidates = candidates.filter(kind=kind)

    def matches_section(d):
        metadata = f"{d.kind} {SECTIONS[d.kind]} {d.industry} {d.site.name if d.site else ''}"
        return matches_viewport(terms, d) and terms - VIEWPORTS <= labels(d) | tokens(metadata)

    pager = Paginator(diverse(d for d in candidates if matches_section(d)), 12)
    current_page = pager.get_page(page)
    return {
        "items": [{**preview(d), "section": SECTIONS[d.kind]} for d in current_page],
        "total": pager.count,
        "page": current_page.number,
        "pages": pager.num_pages,
    }
