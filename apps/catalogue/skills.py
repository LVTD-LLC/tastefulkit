"""Read-only public design-skill directory. Submitted instructions are inert text."""

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache

from apps.catalogue.models import AISkill
from apps.catalogue.navigation import discovery_navigation
from apps.catalogue.services import clean_search_text

SKILL_SORTS = {"name": "Name", "stars": "Most GitHub stars", "installs": "Most skills.sh installs"}
RELATED_SKILL_LIMIT = 6


def skill_results(query="", sort="name"):
    items = AISkill.objects.filter(published=True)
    for word in clean_search_text(query).split()[:12]:
        items = items.filter(
            Q(name__icontains=word)
            | Q(description__icontains=word)
            | Q(notes__icontains=word)
            | Q(compatible_agents__icontains=word)
            | Q(tags__icontains=word)
        )
    field = {"stars": "github_stars", "installs": "skills_sh_installs"}.get(sort)
    if field:
        return items.order_by(F(field).desc(nulls_last=True), "name", "id")
    return items.order_by("name", "id")


def _tag_keys(tags):
    clean = (tag.strip() for tag in tags or [] if isinstance(tag, str))
    return {tag.casefold(): tag for tag in clean if tag}


def related_skills(skill, limit=RELATED_SKILL_LIMIT):
    """Published skills sharing tags: most shared tags, then installs, stars and name."""
    own = _tag_keys(skill.tags)
    if not own:
        return []
    scored = []
    for other in AISkill.objects.filter(published=True).exclude(pk=skill.pk):
        shared = [own[key] for key in sorted(own.keys() & _tag_keys(other.tags).keys())]
        if not shared:
            continue
        installs, stars = other.skills_sh_installs, other.github_stars
        rank = (
            -len(shared),
            installs is None,
            -(installs or 0),
            stars is None,
            -(stars or 0),
            other.name.casefold(),
            str(other.pk),
        )
        scored.append((rank, {"skill": other, "shared_tags": shared}))
    scored.sort(key=lambda entry: entry[0])
    return [item for _, item in scored[:limit]]


def serialize_skill(skill):
    fields = (
        "name",
        "source_url",
        "website_url",
        "repository_url",
        "description",
        "notes",
        "installation",
        "compatible_agents",
        "tags",
        "license",
        "github_stars",
        "github_stars_checked_at",
        "skills_sh_url",
        "skills_sh_installs",
        "skills_sh_installs_checked_at",
    )
    return {
        "id": str(skill.pk),
        "url": skill.get_absolute_url(),
        **{field: getattr(skill, field) for field in fields},
        "checked_at": skill.checked_at.isoformat() if skill.checked_at else None,
    }


@never_cache
def directory(request):
    query = clean_search_text(request.GET.get("q", ""))
    sort = request.GET.get("sort", "name")
    if sort not in SKILL_SORTS:
        sort = "name"
    return render(
        request,
        "catalogue/ai_skills.html",
        {
            "page": Paginator(skill_results(query, sort), 24).get_page(request.GET.get("page")),
            "q": query,
            "sort": sort,
            "sort_options": SKILL_SORTS.items(),
            **discovery_navigation("ai_skill", "explore"),
            "canonical_url": settings.SITE_URL.rstrip("/") + "/ai-skills/",
        },
    )


@never_cache
def detail(request, pk):
    skill = get_object_or_404(skill_results(), pk=pk)
    return render(
        request,
        "catalogue/ai_skill_detail.html",
        {
            "skill": skill,
            "related_skills": related_skills(skill),
            "canonical_url": settings.SITE_URL.rstrip("/") + skill.get_absolute_url(),
        },
    )
