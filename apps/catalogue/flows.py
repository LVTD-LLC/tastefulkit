"""Resolve complete flow manifests against current visibility before any serialization."""

from itertools import batched

from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404
from django.urls import reverse
from django.utils.crypto import salted_hmac

from apps.catalogue.arena import eligible_designs
from apps.catalogue.context import preview
from apps.catalogue.models import Design, ProductFlow
from apps.catalogue.retrieval import (
    SECTION_KINDS,
    VARIANTS,
    VIEWPORTS,
    WORKFLOWS,
    diverse,
    exclusions,
    intent_from_terms,
    labels,
    matches_viewport,
    requested_states,
    supports_auth_task,
    task_terms,
    testimonial_capture,
    tokens,
    with_task_state,
)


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
        "flow_version": salted_hmac(
            "catalogue.flow-version", f"{flow.pk}:{flow.revision}", algorithm="sha256"
        ).hexdigest(),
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


def screen_terms(terms):
    """Normalize variants only inside complete tasks, never isolated names like Map."""
    normalized = {VARIANTS.get(word, word) for word in terms}
    markers = task_markers(normalized)
    return markers | {word for word in terms if VARIANTS.get(word, word) not in markers}


def task_markers(normalized):
    # A blocked action identifies the workflow for variant matching, but
    # never supplies positive evidence for that action.
    expanded = normalized | exclusions({word for word in normalized if word.startswith("not_")})
    return normalized & set().union(
        *(group for groups in WORKFLOWS.values() for group in groups if group <= expanded)
    )


def screen_evidence(terms, query):
    # A tag or step action must not restore a state explicitly negated in another field.
    excluded = exclusions(terms)
    direct = {word for word in terms if VARIANTS.get(word, word) not in excluded}
    shared = query & {VARIANTS.get(word, word) for word in direct}
    return direct | task_markers(shared)


def local_evidence(captured, kind, state, keywords, step=None):
    """Match one screen without borrowing journey objectives or alternatives."""
    local = captured | tokens(kind) | tokens(state) | tokens(f"{state} state")
    if step:
        local |= tokens(step["pattern"]) | tokens(step["action"])
    return screen_evidence(local, keywords)


def matches(query, platform, state, screens, *, flow_id=None):
    terms = screen_terms(task_terms(query))
    keywords = terms - VIEWPORTS
    required = requested_states(query if screens else "", state)
    for flow, designs in published_flows(platform, flow_id=flow_id):
        site = tokens(flow.site.name)
        journey = screen_evidence(tokens(flow.title) | tokens(flow.objective), keywords)
        best, best_score = None, -1
        for i, step in enumerate(flow.steps, 1):
            if required and required != {step["state"]}:
                continue
            design = designs[step["design_id"]]
            if not matches_viewport(terms, design):
                continue
            captured = labels(design)
            evidence = site | local_evidence(captured, design.kind, step["state"], keywords, step)
            if screens:
                # A journey objective is not proof every step shows that task.
                if keywords <= evidence and supports_auth_task(keywords, design, captured):
                    yield flow, i, step, design
            elif keywords <= evidence | journey:
                score = len(keywords & evidence)
                if score > best_score:
                    best, best_score = (flow, i, step, design), score
        if best:
            yield best


def standalone(query, platform, state, included, *, design_id=None):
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
            "industry",
            "site__name",
            "screenshot",
            "receipt__state",
            "receipt__platform",
        )
        .prefetch_related("tags")
    )
    if design_id:
        candidates = candidates.filter(pk=design_id)
    if platform:
        candidates = candidates.filter(receipt__platform=platform)
    required = requested_states(query, state)
    if len(required) > 1:
        return
    if required:
        candidates = candidates.filter(receipt__state=required.pop())
    terms = screen_terms(task_terms(query))
    for design in candidates.iterator(chunk_size=64):
        if design.pk in included:
            continue
        receipt = design.receipt
        if (design.viewport_width >= 768) != (receipt.platform == "desktop_web"):
            continue
        captured = labels(design)
        if not supports_auth_task(terms, design, captured):
            continue
        evidence = tokens(design.site.name) | local_evidence(
            captured, design.kind, receipt.state, terms
        )
        if matches_viewport(terms, design) and terms - VIEWPORTS <= evidence:
            yield design


def screen_citation(task, design, screen):
    """Check the exact source, never fall back from a withdrawn flow to a capture."""
    # Empty filters can browse screens, but cannot substantiate a task claim.
    if not (task_terms(task) - VIEWPORTS):
        return None
    if screen.flow_id is None:
        candidates = standalone(task, "", screen.state, set(), design_id=design.pk)
        if any(c.screenshot.name == design.screenshot.name for c in candidates):
            return settings.SITE_URL.rstrip("/") + design.get_absolute_url(), None
        return None

    steps = matches(task, "", screen.state, screens=True, flow_id=screen.flow_id)
    for flow, position, _, capture in steps:
        if (
            position == screen.position
            and capture.pk == design.pk
            and capture.screenshot.name == design.screenshot.name
        ):
            source = summary(flow)
            return f"{source['url']}#step-{position}", source["flow_version"]
    return None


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


SECTIONS = {k.value: k.label for k in SECTION_KINDS}
SECTIONS["testimonial"] = "Testimonials"


def section_label(design):
    return SECTIONS["testimonial" if design.kind == Design.Kind.OTHER else design.kind]


def search_sections(query, kind, page):
    """Match only prepared section captures; no inferred crops or external inference."""
    terms = task_terms(query) - {"sections", "section"}
    intent = intent_from_terms(terms - {"auth"})
    candidates = (
        eligible_designs()
        .filter(kind__in=(*SECTION_KINDS, Design.Kind.OTHER))
        .only(
            "id",
            "title",
            "kind",
            "industry",
            "site__name",
            "selector",
            "source_url",
            "screenshot",
            "viewport_width",
            "thumbnail",
        )
        .select_related("site")
        .prefetch_related("tags")
    )
    if kind:
        candidates = candidates.filter(kind=Design.Kind.OTHER if kind == "testimonial" else kind)

    if "auth" in terms:
        candidates = candidates.filter(kind=Design.Kind.AUTH_FORM)

    # A footer tagged "navigation" is not a navbar. Keep the explicit kind
    # filter as an intersection, never silently switch it to the inferred kind.
    if intent and intent.kind in (*SECTION_KINDS, Design.Kind.OTHER):
        candidates = candidates.filter(kind=intent.kind)
    else:
        intent = None

    def matches_section(d):
        site = d.site.name if d.site else ""
        if intent:
            return bool(intent.strength(d, site_name=site))
        fields = labels(d)
        if d.kind == Design.Kind.OTHER and not testimonial_capture(d, fields):
            return False
        metadata = f"{d.kind} {section_label(d)} {d.industry} {site}"
        return matches_viewport(terms, d) and terms - VIEWPORTS <= fields | tokens(metadata)

    candidates = with_task_state(candidates, query, filter_mismatch=True)
    pager = Paginator(diverse(d for d in candidates if matches_section(d)), 12)
    current_page = pager.get_page(page)
    return {
        "items": [{**preview(d), "section": section_label(d)} for d in current_page],
        "total": pager.count,
        "page": current_page.number,
        "pages": pager.num_pages,
    }
