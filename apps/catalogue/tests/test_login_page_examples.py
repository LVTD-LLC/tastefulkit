import pytest
from django.urls import reverse

from apps.catalogue.models import Design

pytestmark = pytest.mark.django_db
GUIDE = "---\nname: Example\ncolors: {primary: '#0044ff'}\n---\n## Overview\nA calm sign-in."


def make_design(user, title, **fields):
    fields = {"capture_status": "ready", "kind": Design.Kind.AUTH_FORM, **fields}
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


def test_collection_lists_only_public_auth_forms(client, user):
    sign_in = make_design(user, "Email sign-in", design_markdown=GUIDE)
    sign_up = make_design(user, "Trial sign-up")
    landing = make_design(user, "Landing", kind=Design.Kind.LANDING)
    hidden = make_design(user, "Hidden sign-in", published=False)
    pending = make_design(user, "Pending sign-in", capture_status="pending")

    response = client.get(reverse("login_page_examples"))

    assert response.status_code == 200
    listed = list(response.context["page"])
    assert set(listed) == {sign_in, sign_up}
    for excluded in (landing, hidden, pending):
        assert excluded not in listed
    html = response.content.decode()
    assert "2 login and sign-up screens" in html
    assert f"{sign_in.get_absolute_url()}#design-guide-title" in html
    assert f"{sign_up.get_absolute_url()}#design-guide-title" not in html
    assert 'rel="canonical"' in html and '/login-page-examples/">' in html
    assert "noindex" not in html
    assert "A calm sign-in." not in html
    assert any(
        item["active"] and item["label"] == "Auth form"
        for item in response.context["discovery_types"]
    )


def test_collection_pages_after_the_first_are_not_indexed(client, user):
    for number in range(49):
        make_design(user, f"Sign-in {number}")

    first = client.get(reverse("login_page_examples"))
    second = client.get(reverse("login_page_examples"), {"page": 2})

    assert "noindex" not in first.content.decode()
    assert len(first.context["page"]) == 48
    assert 'content="noindex, follow"' in second.content.decode()
    assert len(second.context["page"]) == 1


def test_collection_is_in_sitemap_and_linked(client, user):
    sign_in = make_design(user, "Email sign-in")
    landing = make_design(user, "Landing", kind=Design.Kind.LANDING)
    url = reverse("login_page_examples")

    assert url in client.get("/sitemap.xml").content.decode()
    assert url in client.get(sign_in.get_absolute_url()).content.decode()
    assert url not in client.get(landing.get_absolute_url()).content.decode()
    assert url in client.get(reverse("library"), {"kind": "auth_form"}).content.decode()
    assert url in client.get(reverse("design_md_examples")).content.decode()
