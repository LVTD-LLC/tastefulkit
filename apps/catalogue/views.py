from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.catalogue.arena import ranked_designs
from apps.catalogue.flows import related_flows
from apps.catalogue.models import Design, SavedDesign, Tag
from apps.catalogue.navigation import DIRECTORY_ROUTES, discovery_navigation, selected_kind
from apps.catalogue.retrieval import intent_for
from apps.catalogue.services import (
    clean_search_text,
    related_designs,
    search_designs,
    visible_designs,
)


@never_cache
def landing(request):
    designs, _ = ranked_designs(request.user, mode="global", kind=Design.Kind.LANDING)
    return render(
        request,
        "pages/landing-page.html",
        {"designs": designs[:6]},
    )


@never_cache
def library(request):
    query = clean_search_text(request.GET.get("q", ""))
    kind = selected_kind(request)
    if kind in DIRECTORY_ROUTES:
        return redirect(DIRECTORY_ROUTES[kind])
    site = request.GET.get("site", "")
    tag = request.GET.get("tag", "")
    industry = request.GET.get("industry", "")
    saved = request.GET.get("saved") == "1"
    has_motion = request.GET.get("has_motion") == "1"
    if saved and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    # A recognized visual intent cannot match a different tab. Search once,
    # retaining the full scope, and offer a link rather than switching tabs.
    intent = intent_for(query)
    target = intent.kind if intent and intent.kind not in DIRECTORY_ROUTES else kind
    designs, mode = search_designs(
        query,
        target,
        tag,
        industry,
        saved_by=request.user if saved else None,
        site=site,
        has_motion=has_motion,
    )
    alternative = None
    if target != kind:
        if designs:
            filters = {
                "q": query,
                "kind": target,
                "site": site,
                "tag": tag,
                "industry": industry,
                "saved": int(saved),
                "has_motion": int(has_motion),
            }
            alternative = {
                "params": urlencode({k: v for k, v in filters.items() if v}),
                "label": Design.Kind(target).label,
                "count": len(designs),
            }
        designs = []
    page = Paginator(designs, 24).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(
        request,
        "catalogue/library.html",
        {
            "page": page,
            "alternative": alternative,
            "q": query,
            "kind": kind,
            "site": site,
            "tag": tag,
            "industry": industry,
            "saved": saved,
            "has_motion": has_motion,
            "search_mode": mode,
            **discovery_navigation(kind, "explore"),
            "tags": Tag.objects.filter(designs__in=visible_designs()).distinct(),
            "industries": visible_designs()
            .exclude(industry="")
            .values_list("industry", flat=True)
            .order_by("industry")
            .distinct(),
            "query_params": params.urlencode(),
        },
    )


@never_cache
def detail(request, pk):
    if visible_designs().filter(pk=pk, kind=Design.Kind.UI_LIBRARY).exists():
        return redirect("ui_library_detail", pk=pk, permanent=True)
    if request.user.is_authenticated and not request.user.is_active:
        return redirect("account_login")
    design = get_object_or_404(
        visible_designs().select_related("site").prefetch_related("tags"), pk=pk
    )
    return render(
        request,
        "catalogue/detail.html",
        {
            "design": design,
            "related_flows": related_flows(design),
            "related_designs": related_designs(design)[:6],
            "is_saved": request.user.is_authenticated
            and SavedDesign.objects.filter(user=request.user, design=design).exists(),
        },
    )


@login_required
@never_cache
@require_POST
def save_design(request, pk):
    design = get_object_or_404(visible_designs(), pk=pk)
    if request.POST.get("action") == "remove":
        SavedDesign.objects.filter(user=request.user, design=design).delete()
    else:
        if request.POST.get("bundle_version", "") != str(design.bundle_version or ""):
            messages.error(request, "This design changed. Review it before saving.")
            return redirect(design)
        SavedDesign.objects.get_or_create(
            user=request.user, design=design, defaults={"bundle_version": design.bundle_version}
        )
    return redirect(design)


@never_cache
def design_markdown(request, pk):
    if request.user.is_authenticated and not request.user.is_active:
        return redirect("account_login")
    design = get_object_or_404(visible_designs().exclude(design_markdown=""), pk=pk)
    response = HttpResponse(design.design_markdown, content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="DESIGN.md"'
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response
