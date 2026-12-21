import pytest
from django.urls import reverse

from apps.catalogue.models import Design

pytestmark = pytest.mark.django_db
GUIDE = "---\nname: Example\ncolors: {primary: '#0044ff'}\n---\n## Overview\nA quiet footer."


def make_design(user, title, **fields):
    fields = {"capture_status": "ready", "kind": Design.Kind.FOOTER, **fields}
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


def test_collection_lists_only_public_footers(client, user):
    directory = make_design(user, "Directory footer", design_markdown=GUIDE)
    compact = make_design(user, "Compact footer")
    auth = make_design(user, "Sign-in", kind=Design.Kind.AUTH_FORM)
    hidden = make_design(user, "Hidden footer", published=False)
    pending = make_design(user, "Pending footer", capture_status="pending")

    response = client.get(reverse("website_footer_examples"))

    assert response.status_code == 200
    listed = list(response.context["page"])
    assert listed == [compact, directory]
    for excluded in (auth, hidden, pending):
        assert excluded not in listed
    html = response.content.decode()
    assert "2 website footers" in html
    assert f"{directory.get_absolute_url()}#design-guide-title" in html
    assert f"{compact.get_absolute_url()}#design-guide-title" not in html
    assert 'rel="canonical"' in html and '/website-footer-examples/">' in html
    assert "noindex" not in html
    assert "A quiet footer." not in html
    assert any(
        item["active"] and item["label"] == "Footer" for item in response.context["discovery_types"]
    )


def test_collection_pages_after_the_first_are_not_indexed(client, user):
    for number in range(49):
        make_design(user, f"Footer {number}")

    first = client.get(reverse("website_footer_examples"))
    second = client.get(reverse("website_footer_examples"), {"page": 2})

    assert "noindex" not in first.content.decode()
    assert len(first.context["page"]) == 48
    assert 'content="noindex, follow"' in second.content.decode()
    assert len(second.context["page"]) == 1


def test_collection_is_in_sitemap_and_linked(client, user):
    footer = make_design(user, "Directory footer")
    auth = make_design(user, "Sign-in", kind=Design.Kind.AUTH_FORM)
    url = reverse("website_footer_examples")

    assert url in client.get("/sitemap.xml").content.decode()
    assert url in client.get(footer.get_absolute_url()).content.decode()
    assert url not in client.get(auth.get_absolute_url()).content.decode()
    assert reverse("login_page_examples") in client.get(auth.get_absolute_url()).content.decode()
    assert url in client.get(reverse("library"), {"kind": "footer"}).content.decode()
    assert url not in client.get(reverse("library"), {"kind": "auth_form"}).content.decode()
    assert url in client.get(reverse("design_md_examples")).content.decode()
