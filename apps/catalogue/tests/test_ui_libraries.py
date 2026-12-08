import json
from html.parser import HTMLParser
from unittest.mock import patch

import frontmatter
import pytest

from apps.catalogue.models import Design
from apps.catalogue.tests.test_ingestion import bundle
from apps.pages import blog

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_key(user):
    user.is_superuser = True
    user.is_staff = True
    user.save()
    return user.profile.rotate_api_key()


def submission(client, key, **changes):
    metadata = changes.pop(
        "library",
        {
            "github_url": "https://github.com/example/ui",
            "frameworks": ["React"],
            "notes": "Useful for accessible product interfaces.",
            "pricing_checked_at": "2026-09-29",
            "pricing": [
                {"name": "Personal", "billing": "one_time", "amount": "49.00", "currency": "USD"}
            ],
        },
    )
    files = bundle(kind="ui_library", library=metadata, **changes)
    if "name" in changes:
        payload = json.loads(files["payload"])
        payload.pop("title")
        files["payload"] = json.dumps(payload)
    with patch("apps.catalogue.ingestion.public_url", side_effect=lambda url: url):
        return client.post("/api/v1/ui-libraries", files, HTTP_X_API_KEY=key)


def test_library_submission_public_pages_and_api(client, admin_key, qdrant_store):
    response = submission(client, admin_key)
    assert response.status_code == 201, response.content
    item = response.json()
    assert item["library"]["frameworks"] == ["React"]
    design = Design.objects.get()
    assert design.get_absolute_url() == f"/ui-libraries/{design.pk}/"
    for url in ["/ui-libraries/", design.get_absolute_url()]:
        page = client.get(url)
        assert page.status_code == 200
        assert b"Warm editorial reference" in page.content
    detail = client.get(design.get_absolute_url()).content.decode()
    assert "49.00" in detail and "one-time" in detail and "React" in detail
    assert "noindex" not in detail
    assert design.get_absolute_url() in client.get("/sitemap.xml").content.decode()
    assert client.get("/api/v1/ui-libraries").status_code == 401
    assert client.get("/api/v1/ui-libraries", HTTP_X_API_KEY=admin_key).json()["total"] == 1
    assert (
        client.get(f"/api/v1/ui-libraries/{design.pk}", HTTP_X_API_KEY=admin_key).json()["library"]
        == item["library"]
    )
    assert "post" not in client.get("/api/openapi.json").json()["paths"]["/api/v1/ui-libraries"]
    design.published = False
    design.save()
    assert client.get(design.get_absolute_url()).status_code == 404
    assert design.get_absolute_url() not in client.get("/sitemap.xml").content.decode()


def test_library_detail_links_only_its_published_comparisons(
    client, admin_key, qdrant_store, tmp_path, monkeypatch
):
    monkeypatch.setattr(blog, "BLOG_CONTENT_ROOT", tmp_path)
    assert submission(client, admin_key).status_code == 201
    design = Design.objects.get()
    url = design.get_absolute_url()
    assert "comparison-guides-title" not in client.get(url).content.decode()

    for slug, draft in (("published-comparison", False), ("draft-comparison", True)):
        (tmp_path / f"{slug}.md").write_text(
            frontmatter.dumps(
                frontmatter.Post(
                    f"Compare [this library]({url}) with alternatives.",
                    title="Library & alternatives",
                    description="Choose a library for your project.",
                    author="TastefulKit",
                    date="2026-09-18",
                    draft=draft,
                    roundup_items=[{"name": design.title, "path": url}],
                )
            )
        )
    html = client.get(url).content.decode()
    assert "Compare Warm editorial reference with alternatives" in html
    assert 'href="/blog/published-comparison/"' in html
    assert "Library &amp; alternatives" in html
    assert "draft-comparison" not in html
    assert client.get("/blog/published-comparison/").status_code == 200


def test_directory_ranks_exact_library_name_before_newer_related_match(
    client, admin_key, qdrant_store
):
    for title, url in [
        ("Reka UI", "https://example.org/"),
        ("Reka UI Themes", "https://example.net/"),
    ]:
        assert submission(client, admin_key, title=title, source_url=url).status_code == 201

    def titles(query):
        page = client.get("/ui-libraries/", {"q": query}).context["page"]
        return [design.title for design in page]

    assert titles("reka ui") == ["Reka UI", "Reka UI Themes"]
    assert titles("reka") == titles("") == ["Reka UI Themes", "Reka UI"]


def test_directory_prioritizes_only_the_first_visible_thumbnail(client, admin_key, qdrant_store):
    class ThumbnailParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.images = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "img" and attrs.get("alt", "").endswith(" landing page"):
                self.images.append(attrs)

    assert submission(client, admin_key, title="Alpha library").status_code == 201
    assert (
        submission(
            client, admin_key, title="Beta library", source_url="https://example.org/"
        ).status_code
        == 201
    )
    for url, count in [("/ui-libraries/", 2), ("/ui-libraries/?q=Beta", 1)]:
        response = client.get(url)
        assert response.status_code == 200
        parser = ThumbnailParser()
        parser.feed(response.content.decode())
        assert len(parser.images) == count
        assert parser.images[0]["loading"] == "eager"
        assert parser.images[0]["fetchpriority"] == "high"
        for image in parser.images[1:]:
            assert image["loading"] == "lazy"
            assert "fetchpriority" not in image
        assert all(image["width"] == "640" and image["height"] == "480" for image in parser.images)


def test_submission_auth_idempotency_and_atomic_replace(client, user, admin_key, qdrant_store):
    assert submission(client, "").status_code == 401
    assert submission(client, admin_key).status_code == 201
    design = Design.objects.get()
    assert submission(client, admin_key, title="Ignored retry").status_code == 200
    design.refresh_from_db()
    assert design.title == "Warm editorial reference"
    design.published = False
    design.save()
    changed = {
        "frameworks": ["Vue"],
        "pricing": [
            {"billing": "recurring", "amount": "10", "currency": "USD", "interval": "month"}
        ],
    }
    with patch("apps.catalogue.ingestion.upsert_vector", side_effect=RuntimeError):
        assert (
            submission(client, admin_key, replace_existing=True, library=changed).status_code == 503
        )
    design.refresh_from_db()
    assert design.ui_library.frameworks == ["React"]
    assert submission(client, admin_key, replace_existing=True, library=changed).status_code == 200
    design.refresh_from_db()
    assert not design.published
    assert design.ui_library.frameworks == ["Vue"]
    user.is_superuser = False
    user.save()
    assert submission(client, admin_key).status_code == 401


@pytest.mark.parametrize(
    "metadata",
    [
        {"github_url": "javascript:alert(1)"},
        {"github_url": "https://github.com.evil.test/owner/repo"},
        {"pricing": [{"billing": "recurring", "amount": "10", "currency": "USD"}]},
        {"pricing": [{"billing": "one_time", "amount": "-1", "currency": "USD"}]},
        {"pricing": [{"billing": "free", "amount": "10", "currency": "USD"}]},
        {"frameworks": [""]},
    ],
)
def test_bad_library_metadata_rejected(client, admin_key, metadata):
    assert submission(client, admin_key, library=metadata).status_code == 422
    assert not Design.objects.exists()


def test_library_arena_disabled_including_existing_tokens(client, user, admin_key, qdrant_store):
    from apps.catalogue.arena import ArenaError, choose_pair, pair_token, submit_comparison
    from apps.catalogue.models import ArenaBallot, ArenaGuest

    submission(client, admin_key)
    submission(client, admin_key, source_url="https://example.org/")
    pair = list(Design.objects.filter(kind="ui_library"))
    for voter in [user, ArenaGuest.objects.create()]:
        assert not choose_pair(voter, 0, "ui_library")
        with pytest.raises(ArenaError, match="no longer available"):
            submit_comparison(voter, pair_token(voter, 0, pair), str(pair[0].pk))
    assert not ArenaBallot.objects.exists()
    assert client.get("/arena/?kind=ui_library").url == "/ui-libraries/"
    assert client.get("/rankings/?kind=ui_library").url == "/ui-libraries/"
    assert not client.get("/arena/").context["pair"]


def test_generic_design_endpoint_cannot_create_library(client, admin_key):
    files = bundle(kind="ui_library")
    assert client.post("/api/v1/designs", files, HTTP_X_API_KEY=admin_key).status_code == 422


def test_library_votes_do_not_personalize_landing_pages(client, user, admin_key, qdrant_store):
    from apps.catalogue.arena import ranked_designs
    from apps.catalogue.models import ArenaBallot
    from apps.catalogue.tests.test_ingestion import submit

    submission(client, admin_key)
    submission(client, admin_key, source_url="https://example.org/")
    pair = list(Design.objects.filter(kind="ui_library"))
    a, b = sorted(d.pk for d in pair)
    ArenaBallot.objects.create(user=user, design_a=a, design_b=b, winner=a)
    submit(client, admin_key, bundle())
    designs, summary = ranked_designs(user, "personal", "landing_page")
    assert len(designs) == 1
    assert not summary["has_taste"]


def test_library_name_alias_framework_search_and_escaped_notes(client, admin_key, qdrant_store):
    response = submission(
        client,
        admin_key,
        name="Example UI",
        library={"frameworks": ["Svelte"], "notes": "<script>alert(1)</script>"},
    )
    assert response.status_code == 201
    design = Design.objects.get()
    assert design.title == "Example UI"
    page = client.get(design.get_absolute_url()).content.decode()
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page
    assert client.get("/ui-libraries/?q=svelte").context["page"].paginator.count == 1
    assert client.get("/ui-libraries/?q=react").context["page"].paginator.count == 0


def test_solidjs_search_matches_the_solid_framework_label(client, admin_key, qdrant_store):
    submission(client, admin_key, name="Example UI", library={"frameworks": ["Solid"]})
    submission(
        client,
        admin_key,
        name="Solid choice",
        source_url="https://example.org/",
        library={"frameworks": ["Solidarity"]},
    )
    for query in ("SolidJS", "Example solidjs"):
        results = client.get("/ui-libraries/", {"q": query}).context["page"]
        assert [design.title for design in results] == ["Example UI"]
    assert not client.get("/ui-libraries/", {"q": "missing solidjs"}).context["page"].object_list


def test_compound_headless_search_links_to_matching_unstyled_search(
    client, admin_key, qdrant_store
):
    submission(client, admin_key, name="Unstyled UI", library={"frameworks": ["Solid"]})
    directory = "/ui-libraries/"
    page = client.get(directory, {"q": "SolidJS HEADLESS UI"})
    assert page.context["page"].paginator.count == 0
    assert 'href="?q=SolidJS%20unstyled%20UI"' in page.content.decode()
    assert (
        client.get(directory, {"q": page.context["alternative"]}).context["page"].paginator.count
        == 1
    )
    for query in ("Headless UI", "missing headless", "headlessUI"):
        assert not client.get(directory, {"q": query}).context["alternative"]


def test_framework_category_search_orders_labels_before_prose(client, admin_key, qdrant_store):
    for name, source, frameworks in (
        ("Native widgets", "native", ["Svelte 5", "React"]),
        ("Related widgets", "related", ["Vue"]),
        ("Svelte UI widgets", "exact", ["Vue"]),
    ):
        response = submission(
            client,
            admin_key,
            name=name,
            source_url=f"https://{source}.example.org/",
            library={"frameworks": frameworks, "notes": "Compare Svelte UI widgets"},
        )
        assert response.status_code == 201
    page = client.get("/ui-libraries/", {"q": "SVELTE UI widgets"}).context["page"]
    assert [item.title for item in page] == [
        "Svelte UI widgets",
        "Native widgets",
        "Related widgets",
    ]


def test_exact_library_name_search_ignores_spacing_and_punctuation(client, admin_key, qdrant_store):
    for name, source, notes in (
        ("Mention kit", "mention", "A React kit inspired by shadcn, with a Vue port planned."),
        ("shadcn-vue", "port", "Copy-paste components for Vue."),
        ("Other Vue kit", "other", "Alternative to shadcn for Vue teams."),
    ):
        response = submission(
            client,
            admin_key,
            name=name,
            source_url=f"https://{source}.example.org/",
            library={"frameworks": ["React"], "notes": notes},
        )
        assert response.status_code == 201
    for query in ("shadcn vue", "Shadcn-Vue", "SHADCN  vue"):
        page = client.get("/ui-libraries/", {"q": query}).context["page"]
        assert [item.title for item in page][:1] == ["shadcn-vue"], query
    titles = [item.title for item in client.get("/ui-libraries/", {"q": "vue"}).context["page"]]
    assert sorted(titles) == ["Mention kit", "Other Vue kit", "shadcn-vue"]


def test_comparison_search_returns_each_named_library_first(client, admin_key, qdrant_store):
    for name, source, notes in (
        ("Mention kit", "mention", "Compare Reka UI and shadcn before choosing."),
        ("shadcn-vue", "port", "Copy-paste components for Vue."),
        ("Reka UI", "reka", "Unstyled Vue primitives."),
        ("Unrelated kit", "unrelated", "Charts for dashboards."),
    ):
        response = submission(
            client,
            admin_key,
            name=name,
            source_url=f"https://{source}.example.org/",
            library={"frameworks": ["Vue"], "notes": notes},
        )
        assert response.status_code == 201
    for query in ("reka ui vs shadcn", "Reka UI VS. shadcn", "reka ui versus shadcn"):
        titles = [item.title for item in client.get("/ui-libraries/", {"q": query}).context["page"]]
        assert titles == ["Reka UI", "shadcn-vue", "Mention kit"], query
    titles = [
        item.title
        for item in client.get("/ui-libraries/", {"q": "shadcn vue vs reka ui"}).context["page"]
    ]
    assert titles[:2] == ["shadcn-vue", "Reka UI"]
    assert "Unrelated kit" not in titles
    # Words such as "vs" inside a name or without two sides stay ordinary searches.
    for query in ("vs", "reka vs", "vs shadcn"):
        assert client.get("/ui-libraries/", {"q": query}).status_code == 200
