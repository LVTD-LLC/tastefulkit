from uuid import UUID

import pytest

from apps.catalogue.models import Design, DesignRating, SavedDesign

pytestmark = pytest.mark.django_db


def create_design(user, number, **overrides):
    return Design.objects.create(
        submitted_by=user,
        id=UUID(int=number),
        fingerprint=str(number),
        title=f"Landing example {number}",
        source_url=f"https://example.com/{number}",
        **{
            "capture_status": Design.Status.READY,
            "screenshot": "screenshot.png",
            "thumbnail": "thumbnail.png",
            **overrides,
        },
    )


def test_homepage_matches_first_six_global_results_for_guests_and_members(client, user):
    designs = [create_design(user, number) for number in range(1, 9)]
    # Not creation order: include a tie and an unrated reference's default Elo.
    for design, score in zip(designs, [1200, 1400, 1300, 1200, 1100, 900, 800, 700], strict=True):
        DesignRating.objects.create(design_id=design.pk, score=score)
    unrated = create_design(user, 9)
    for number, overrides in enumerate(
        [
            {"published": False},
            {"capture_status": Design.Status.PENDING},
            {"capture_status": Design.Status.FAILED},
            {"screenshot": ""},
            {"thumbnail": ""},
            {"kind": Design.Kind.PRICING},
        ],
        10,
    ):
        excluded = create_design(user, number, **overrides)
        DesignRating.objects.create(design_id=excluded.pk, score=2000)
    SavedDesign.objects.create(user=user, design=designs[-1])
    expected = [designs[index] for index in [1, 2, 0, 3, 4]] + [unrated]

    for signed_in in [False, True]:
        if signed_in:
            client.force_login(user)
        response = client.get("/?mode=personal")
        assert response.status_code == 200
        assert response.context["designs"] == expected
        ranking = client.get("/rankings/")
        assert response.context["designs"] == list(ranking.context["page"])[:6]
        html = response.content.decode()
        assert html.count('class="design-card"') == 6
        assert [html.index(f">{design.title} <") for design in expected] == sorted(
            html.index(f">{design.title} <") for design in expected
        )
        assert 'href="/rankings/"' in html
        assert "no-store" in response["Cache-Control"]
        detail = client.get(expected[0].get_absolute_url())
        assert detail.status_code == 200
        guide = client.get(expected[0].get_absolute_url() + "DESIGN.md")
        assert b"screenshot.png" in detail.content
        assert guide.status_code == 404  # This reference has no guide.


@pytest.mark.parametrize("count", [0, 2])
def test_homepage_handles_a_small_or_empty_ranking(client, user, count):
    for number in range(1, count + 1):
        create_design(user, number)
    response = client.get("/")
    assert response.status_code == 200
    assert len(response.context["designs"]) == count
    assert response.content.count(b'class="design-card"') == count
    assert (b"We're collecting the first landing pages." in response.content) == (count == 0)


@pytest.mark.parametrize("signed_in", [False, True])
def test_how_to_use_prompt_is_owner_only_and_preserves_key(client, user, signed_in):
    key = user.profile.ensure_api_key()
    if signed_in:
        client.force_login(user)
    response = client.get("/how-to-use/")
    html = response.content.decode()
    assert response.status_code == 200
    assert "Copy AI Tooling Installation Prompt" in html
    assert (key in html) == signed_in
    assert ('id="agent-install-prompt"' in html) == signed_in
    assert "YOUR_API_KEY" not in html
    assert "From reference to finished page." not in html
    assert "no-store" in response["Cache-Control"]
    if not signed_in:
        assert "disabled" in html
        assert "Sign in to use this prompt." in html
    assert user.profile.ensure_api_key() == key


def test_how_to_use_never_exposes_another_users_key(client, user):
    from django.contrib.auth.models import User

    other = User.objects.create_user(username="other-prompt-owner")
    other_key = other.profile.ensure_api_key()
    client.force_login(user)
    assert other_key.encode() not in client.get("/how-to-use/").content


@pytest.mark.parametrize("signed_in", [False, True])
def test_homepage_has_no_installation_prompt(client, user, signed_in):
    if signed_in:
        client.force_login(user)
    html = client.get("/").content
    assert b"Copy AI Tooling Installation Prompt" not in html
    assert user.profile.ensure_api_key().encode() not in html


def test_how_to_use_is_public_and_in_sitemap(client):
    response = client.get("/how-to-use/")
    assert response.status_code == 200
    for text in [b"Explore", b"Arena", b"Using TastefulKit with AI", b"For you", b"Global ranking"]:
        assert text in response.content
    assert b"/how-to-use/" in client.get("/sitemap.xml").content


@pytest.mark.parametrize("signed_in", [False, True])
def test_standing_prompt_is_public_and_does_not_copy_the_installation_key(client, user, signed_in):
    from bs4 import BeautifulSoup

    key = user.profile.ensure_api_key()
    if signed_in:
        client.force_login(user)
    page = client.get("/how-to-use/")
    assert "no-store" in page["Cache-Control"]
    dom = BeautifulSoup(page.content, "html.parser")
    button = dom.select_one('[data-copy-source="#agent-standing-prompt"]')
    assert button and not button.has_attr("disabled")
    sources = dom.select(button["data-copy-source"])
    assert len(sources) == 1
    text = sources[0].get_text()
    markdown = client.get("/how-to-use/", HTTP_ACCEPT="text/markdown")
    assert markdown["Content-Type"].startswith("text/markdown")
    for body in (text, markdown.content.decode()):
        assert key not in body
        for term in (
            "get_design_context",
            "get_design_tokens",
            "review_design_decisions",
            "reference_version",
            "guide_version",
            "brief_version",
            "reference_inspection",
        ):
            assert term in body
    assert (dom.select_one("#agent-install-prompt") is not None) == signed_in


@pytest.mark.parametrize(
    "path",
    [
        "/docs/getting-started/account/",
        "/docs/api-reference/introduction/",
        "/docs/api-reference/mcp/",
    ],
)
@pytest.mark.parametrize("accept", ["text/html", "text/markdown"])
def test_agent_setup_links_to_key_free_instructions(client, path, accept):
    response = client.get(path, HTTP_ACCEPT=accept)
    assert response.status_code == 200
    assert response["Content-Type"].startswith(accept)
    assert b"/how-to-use/#standing-instructions" in response.content
