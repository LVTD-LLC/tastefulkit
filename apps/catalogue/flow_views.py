"""Public browsing over the same validated manifests and section previews as MCP."""

from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from apps.catalogue.discovery import journey_schema
from apps.catalogue.flows import SECTIONS, flow_detail, search_flows, search_sections
from apps.catalogue.navigation import discovery_navigation
from apps.catalogue.services import clean_search_text

PLATFORMS = {
    "desktop_web": "Desktop web",
    "mobile_web": "Mobile web",
    "ios": "iOS",
    "android": "Android",
}
STATES = ("default", "empty", "loading", "error", "success", "confirmation", "disabled")
MODES = {"flows": "Flows", "screens": "Screens", "sections": "Page sections"}


@never_cache
@require_safe
def directory(request):
    params = request.GET
    mode = params.get("view", "flows")
    if mode not in MODES:
        mode = "flows"
    q = clean_search_text(params.get("q", "")).strip()
    page = params.get("page")
    filters = {"q": q, "view": mode}
    if mode == "sections":
        kind = params.get("kind")
        filters["kind"] = kind if kind in SECTIONS else ""
        results = search_sections(q, filters["kind"], page)
    else:
        platform, state = params.get("platform"), params.get("state")
        filters.update(
            platform=platform if platform in PLATFORMS else "",
            state=state if state in STATES else "",
        )
        results = search_flows(
            q, filters["platform"], filters["state"], page, screens=mode == "screens"
        )
        for item in results["items"]:
            item["platform_label"] = PLATFORMS[item["platform"]]
    return render(
        request,
        "catalogue/flows.html",
        {
            **discovery_navigation("flows", "explore"),
            **filters,
            "results": results,
            "modes": MODES,
            "platforms": PLATFORMS,
            "states": STATES,
            "sections": SECTIONS,
            "pagination": urlencode(filters),
            "filtered": any(v for k, v in filters.items() if k != "view"),
            "canonical_url": settings.SITE_URL.rstrip("/") + reverse("product_flows"),
        },
    )


@never_cache
@require_safe
def detail(request, pk):
    flow = flow_detail(pk)
    return render(
        request,
        "catalogue/flow_detail.html",
        {"flow": flow, "schema": journey_schema(flow), "platform": PLATFORMS[flow["platform"]]},
    )
