from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.paginator import Paginator
from django.db.models import BooleanField, Case, IntegerField, Q, Value, When
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.catalogue.arena import eligible_designs, ranked_designs, save_counts
from apps.catalogue.discovery import INDEXABLE, absolute, ordered_examples, reference_schema
from apps.catalogue.flows import related_flows
from apps.catalogue.models import Design, SavedDesign, Tag, TasteProfile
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
    top = designs[:6]
    recent = (
        eligible_designs()
        .filter(kind=Design.Kind.LANDING, viewport_width__gte=1024)
        .order_by("-created_at", "id")[:5]
    )
    return render(
        request,
        "pages/landing-page.html",
        {
            "designs": top,
            "recent": list(recent),
            "schema": ordered_examples(
                "Top-ranked landing pages",
                absolute("/"),
                ((d.title, d.get_absolute_url()) for d in top),
            )
            if top
            else None,
        },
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
    # The homepage has no selected tab, so open the detected type directly.
    if request.GET.get("kind") == "auto":
        kind = target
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


DESIGN_MD_PAGE_SIZE = 48


def design_md_examples_queryset():
    """Public references with a DESIGN.md guide.

    Reviewed full landing pages come first, then other landing pages, then
    page sections and screens; newest first within each group.
    """
    full_page = Q(kind=Design.Kind.LANDING)
    return (
        visible_designs()
        .exclude(kind=Design.Kind.UI_LIBRARY)
        .exclude(design_markdown="")
        .defer("design_markdown")
        .select_related("site")
        .prefetch_related("tags")
        .annotate(
            guide_group=Case(
                When(full_page & ~Q(review_summary=""), then=Value(0)),
                When(full_page, then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            )
        )
        .order_by("guide_group", "-created_at", "-id")
    )


@never_cache
def design_md_examples(request):
    navigation = discovery_navigation(Design.Kind.LANDING, "explore")
    # This collection spans every page type, so no single type tab is current.
    for item in navigation["discovery_types"]:
        item["active"] = False
    return render(
        request,
        "catalogue/design_md_examples.html",
        {
            "page": Paginator(design_md_examples_queryset(), DESIGN_MD_PAGE_SIZE).get_page(
                request.GET.get("page")
            ),
            **navigation,
            "canonical_url": settings.SITE_URL.rstrip("/") + "/design-md/",
        },
    )


LOGIN_EXAMPLES_PAGE_SIZE = 48
SECTION_EXAMPLES_PAGE_SIZE = LOGIN_EXAMPLES_PAGE_SIZE


def section_examples_queryset(kind):
    """Public references of one section kind, newest first, flagged when a guide exists."""
    return (
        visible_designs()
        .filter(kind=kind)
        .annotate(
            has_guide=Case(
                When(design_markdown="", then=Value(False)),
                default=Value(True),
                output_field=BooleanField(),
            )
        )
        .defer("design_markdown")
        .select_related("site")
        .prefetch_related("tags")
        .order_by("-created_at", "-id")
    )


def login_page_examples_queryset():
    """Public sign-in, sign-up and account-entry screens, newest first."""
    return section_examples_queryset(Design.Kind.AUTH_FORM)


def render_section_examples(request, kind, template, path):
    return render(
        request,
        template,
        {
            "page": Paginator(section_examples_queryset(kind), SECTION_EXAMPLES_PAGE_SIZE).get_page(
                request.GET.get("page")
            ),
            **discovery_navigation(kind, "explore"),
            "canonical_url": settings.SITE_URL.rstrip("/") + path,
        },
    )


@never_cache
def login_page_examples(request):
    return render_section_examples(
        request,
        Design.Kind.AUTH_FORM,
        "catalogue/login_page_examples.html",
        "/login-page-examples/",
    )


@never_cache
def website_footer_examples(request):
    return render_section_examples(
        request,
        Design.Kind.FOOTER,
        "catalogue/website_footer_examples.html",
        "/website-footer-examples/",
    )


def save_controls(user, design):
    if not user.is_authenticated:
        return {}
    save = SavedDesign.objects.filter(user=user, design=design).first()
    if not save:
        return {}
    profile = TasteProfile.objects.filter(user=user).first()
    return {
        "is_saved": True,
        "save_id": save.pk,
        "taste_generation": profile.generation if profile else 0,
        "using_save": save_counts(save, design, profile),
    }


@never_cache
def detail(request, pk):
    if visible_designs().filter(pk=pk, kind=Design.Kind.UI_LIBRARY).exists():
        return redirect("ui_library_detail", pk=pk, permanent=True)
    if request.user.is_authenticated and not request.user.is_active:
        return redirect("account_login")
    design = get_object_or_404(
        visible_designs()
        .annotate(indexable=INDEXABLE)
        .select_related("site")
        .prefetch_related("tags"),
        pk=pk,
    )
    return render(
        request,
        "catalogue/detail.html",
        {
            "design": design,
            "related_flows": related_flows(design),
            "schema": reference_schema(design) if design.indexable else None,
            "related_designs": related_designs(design)[:6],
            **save_controls(request.user, design),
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


@login_required
@never_cache
@require_POST
def save_taste(request, pk):
    save = get_object_or_404(
        SavedDesign.objects.select_related("design").defer(
            "design__embedding", "design__design_markdown"
        ),
        pk=pk,
        user=request.user,
        design__in=eligible_designs(),
    )
    action = request.POST.get("action")
    if action not in {"pause", "include"}:
        return HttpResponse("Choose a taste setting.", status=400)
    profile = TasteProfile.objects.filter(user=request.user).first()
    generation = profile.generation if profile else 0
    if request.POST.get("generation") != str(generation) or request.POST.get(
        "bundle_version"
    ) != str(save.design.bundle_version or ""):
        return HttpResponse(
            "This design or your taste changed. Reload the design and try again.", status=409
        )
    # A concurrent reset or replacement makes this snapshot ineligible at replay.
    SavedDesign.objects.filter(pk=save.pk, user=request.user, design_id=save.design_id).update(
        taste_paused=action == "pause",
        taste_generation=generation,
        bundle_version=save.design.bundle_version,
    )
    return redirect(save.design)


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
