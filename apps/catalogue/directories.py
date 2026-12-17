"""Small public directory previews for agents, without install instructions."""

import json

from django.conf import settings
from django.core.paginator import Paginator

from apps.catalogue.libraries import ranked_libraries
from apps.catalogue.services import clean_search_text
from apps.catalogue.skills import skill_results


def directory_page(items, page, serialize):
    pager = Paginator(items, 8)
    current = pager.get_page(page)
    return {
        "items": [
            {
                "id": str(item.pk),
                "url": settings.SITE_URL.rstrip("/") + item.get_absolute_url(),
                "summary": item.description[:300],
                **serialize(item),
            }
            for item in current
        ],
        "page": current.number,
        "pages": pager.num_pages,
        "total": pager.count,
    }


def library_preview(design):
    library = design.ui_library
    billing = {plan.get("billing") for plan in library.pricing if isinstance(plan, dict)}
    return {
        "name": design.title,
        "frameworks": library.frameworks,
        "billing": sorted(label for label in billing if isinstance(label, str)),
        "pricing_checked_at": library.pricing_checked_at.isoformat()
        if library.pricing_checked_at
        else None,
        "website_url": library.website_url,
        "github_url": library.github_url,
    }


def skill_preview(skill):
    return {
        "name": skill.name,
        "compatible_agents": skill.compatible_agents,
        "license": skill.license,
        "tags": skill.tags,
        "source_url": skill.source_url,
        "github_stars": skill.github_stars,
        "github_stars_checked_at": skill.github_stars_checked_at.isoformat()
        if skill.github_stars_checked_at
        else None,
        "installs": skill.skills_sh_installs,
        "installs_checked_at": skill.skills_sh_installs_checked_at.isoformat()
        if skill.skills_sh_installs_checked_at
        else None,
    }


def label(value):
    # Match the entire quoted JSON string, not React inside React Native.
    return json.dumps(clean_search_text(value).strip(), ensure_ascii=False)


def library_page(q, framework, page):
    items = ranked_libraries(clean_search_text(q).strip()).defer("design_markdown")
    if framework.strip():
        items = items.filter(ui_library__frameworks__icontains=label(framework))
    return directory_page(items, page, library_preview)


def skill_page(q, agent, sort, page):
    items = skill_results(q, sort).defer("installation", "notes")
    if agent.strip():
        items = items.filter(compatible_agents__icontains=label(agent))
    return directory_page(items, page, skill_preview)
