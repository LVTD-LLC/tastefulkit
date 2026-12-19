import pytest
from django.urls import reverse

from apps.catalogue.models import Design

pytestmark = pytest.mark.django_db
GUIDE = "---\nname: Example\ncolors: {primary: '#0044ff'}\n---\n## Overview\nA calm page."


def make_design(user, title, **fields):
    fields = {"capture_status": "ready", **fields}
    return Design.objects.create(
        title=title,
        source_url=f"https://example.com/{title.lower().replace(' ', '-')}",
        description=f"{title} description",
        fingerprint=title,
        submitted_by=user,
        screenshot=f"{title}.png",
        thumbnail=f"{title}-thumb.png",
        **fields,
    )


def test_collection_lists_only_public_references_with_guides(client, user):
    guided = make_design(user, "Guided landing", design_markdown=GUIDE)
    hero = make_design(user, "Guided hero", kind=Design.Kind.HERO, design_markdown=GUIDE)
    unguided = make_design(user, "No guide")
    hidden = make_design(user, "Hidden guide", design_markdown=GUIDE, published=False)
    pending = make_design(user, "Pending guide", design_markdown=GUIDE, capture_status="pending")
    library = make_design(user, "Library guide", kind=Design.Kind.UI_LIBRARY, design_markdown=GUIDE)

    response = client.get(reverse("design_md_examples"))

    assert response.status_code == 200
    listed = list(response.context["page"])
    assert set(listed) == {guided, hero}
    for excluded in (unguided, hidden, pending, library):
        assert excluded not in listed
    html = response.content.decode()
    assert "2 references with a DESIGN.md" in html
    assert reverse("design_markdown", args=[guided.pk]) in html
    assert f"{guided.get_absolute_url()}#design-guide-title" in html
    assert 'rel="canonical"' in html and '/design-md/">' in html
    assert "noindex" not in html
    # The list never inlines the guide text itself.
    assert "A calm page." not in html


def test_collection_pages_after_the_first_are_not_indexed(client, user):
    for number in range(49):
        make_design(user, f"Guide {number}", design_markdown=GUIDE)

    first = client.get(reverse("design_md_examples"))
    second = client.get(reverse("design_md_examples"), {"page": 2})

    assert "noindex" not in first.content.decode()
    assert len(first.context["page"]) == 48
    assert 'content="noindex, follow"' in second.content.decode()
    assert len(second.context["page"]) == 1


def test_collection_is_in_sitemap_and_linked_from_guides(client, user):
    guided = make_design(user, "Guided landing", design_markdown=GUIDE)
    url = reverse("design_md_examples")

    assert url in client.get("/sitemap.xml").content.decode()
    assert url in client.get(guided.get_absolute_url()).content.decode()
    assert url in client.get(reverse("library")).content.decode()


def test_collection_puts_full_landing_pages_first(client, user):
    section = make_design(user, "Newest footer", kind=Design.Kind.FOOTER, design_markdown=GUIDE)
    landing = make_design(user, "Landing", design_markdown=GUIDE)
    reviewed = make_design(user, "Reviewed landing", design_markdown=GUIDE)
    Design.objects.filter(pk=reviewed.pk).update(review_summary="Checked in a browser.")
    Design.objects.filter(pk=section.pk).update(created_at=landing.created_at.replace(year=2030))

    response = client.get(reverse("design_md_examples"))

    assert [design.pk for design in response.context["page"]] == [
        reviewed.pk,
        landing.pk,
        section.pk,
    ]
    assert not any(item["active"] for item in response.context["discovery_types"])
