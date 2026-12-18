import asyncio
import socket
import threading
import time
from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

import pytest
import uvicorn
from fastmcp import Client
from starlette.testclient import TestClient

from apps.catalogue.models import Design, Tag
from tastefulkit.asgi import application

pytestmark = pytest.mark.django_db(transaction=True)
HEADERS = {"Accept": "application/json, text/event-stream"}


EXPECTED_TOOLS = {
    "search_designs",
    "list_designs",
    "get_design",
    "get_design_tokens",
    "get_design_preview",
    "compare_design_previews",
    "get_design_filters",
    "get_user_info",
    "get_design_context",
    "review_design_decisions",
    "list_saved_designs",
    "search_ui_libraries",
    "search_ai_skills",
    "search_product_flows",
    "search_product_screens",
    "get_product_flow",
    "search_page_sections",
}


@pytest.fixture
def key(user):
    return user.profile.rotate_api_key()


@pytest.fixture
def design(user):
    design = Design.objects.create(
        title="Warm minimal website",
        source_url="https://example.com/",
        fingerprint="a" * 64,
        description="Warm typography and generous whitespace.",
        industry="Software",
        submitted_by=user,
        capture_status="ready",
        screenshot="shot.jpg",
        thumbnail="thumb.jpg",
    )
    design.tags.add(Tag.objects.create(name="minimal"))
    return design


@pytest.fixture
def http(key):
    with TestClient(application, headers={**HEADERS, "Authorization": f"Bearer {key}"}) as client:
        yield client


def rpc(http, method, params=None):
    response = http.post(
        "/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or {},
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def call(http, name, **arguments):
    return rpc(http, "tools/call", {"name": name, "arguments": arguments})["result"]


def data(http, name, **arguments):
    result = call(http, name, **arguments)
    assert not result.get("isError"), result
    return result["structuredContent"]


def test_initialize_discovery_and_django_routes(http):
    result = rpc(
        http,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "parity-tests", "version": "1"},
        },
    )["result"]
    assert result["serverInfo"]["name"] == "TastefulKit"
    tools = rpc(http, "tools/list")["result"]["tools"]
    assert {tool["name"] for tool in tools} == EXPECTED_TOOLS
    for tool in tools:
        assert not {"user_id", "profile_id", "api_key", "is_superuser"} & set(
            tool["inputSchema"].get("properties", {})
        )
        assert tool["description"]
    assert http.get("/").status_code == 200
    assert http.get("/api/healthcheck").json()["healthy"]
    assert http.get("/api/v1/designs").status_code == 200
    assert http.post("/mcp", follow_redirects=False).headers["location"].endswith("/mcp/")


def test_rest_mcp_list_search_detail_and_user_parity(http, client, key, design):
    headers = {"HTTP_AUTHORIZATION": f"Bearer {key}"}
    assert data(http, "list_designs") == client.get("/api/v1/designs", **headers).json()
    with patch("apps.catalogue.services.embed", side_effect=ValueError("offline")):
        args = {"q": "warm", "tag": "minimal", "industry": "software", "kind": "landing_page"}
        assert (
            data(http, "search_designs", **args)
            == client.get("/api/v1/designs", args, **headers).json()
        )
    detail = data(http, "get_design", design_id=str(design.pk))
    assert detail == client.get(f"/api/v1/designs/{design.pk}", **headers).json()
    assert detail["screenshot_url"] and detail["thumbnail_url"]
    assert "capture_error" not in detail and "embedding" not in detail
    account = data(http, "get_user_info")
    rest_account = client.get("/api/user", **headers).json()
    # Ninja's JSON encoder rounds datetimes to milliseconds; MCP keeps microseconds.
    mcp_joined = datetime.fromisoformat(account.pop("date_joined"))
    rest_joined = datetime.fromisoformat(rest_account.pop("date_joined"))
    assert abs((mcp_joined - rest_joined).total_seconds()) < 0.001
    assert account == rest_account


@pytest.mark.parametrize("state,published", [("ready", False), ("pending", True), ("failed", True)])
def test_hidden_designs_and_filters_do_not_leak(http, design, state, published):
    design.capture_status = state
    design.published = published
    design.save()
    assert data(http, "list_designs")["items"] == []
    assert call(http, "get_design", design_id=str(design.pk))["isError"]
    filters = data(http, "get_design_filters")
    assert filters["tags"] == [] and filters["industries"] == []
    assert call(http, "get_design", design_id=str(uuid4()))["isError"]


def test_filters_and_pagination(http, user, design):
    for i in range(26):
        Design.objects.create(
            title=f"Design {i}",
            source_url="https://example.com/",
            fingerprint=f"{i:064}",
            description="Example reference",
            submitted_by=user,
            capture_status="ready",
        )
    first, second = data(http, "list_designs"), data(http, "list_designs", page=2)
    assert first["total"] == 27 and first["pages"] == 2 and len(first["items"]) == 24
    assert len(second["items"]) == 3
    assert not {d["id"] for d in first["items"]} & {d["id"] for d in second["items"]}
    filters = data(http, "get_design_filters")
    assert filters["tags"] == ["minimal"] and filters["industries"] == ["Software"]
    assert "landing_page" in {kind["value"] for kind in filters["kinds"]}


@pytest.mark.parametrize(
    "name,args",
    [
        ("get_design", {"design_id": "invalid"}),
        ("list_designs", {"page": 0}),
        ("search_designs", {"q": "a" * 301}),
        ("search_designs", {"q": ""}),
        ("submit_design_reference", {"payload": {"title": "bad"}}),
    ],
)
def test_invalid_inputs_are_tool_errors(http, name, args):
    assert call(http, name, **args)["isError"]


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Bearer invalid"}, {"X-API-Key": "invalid"}]
)
def test_missing_invalid_keys_cannot_discover_tools(headers):
    with TestClient(application, headers={**HEADERS, **headers}) as http:
        response = http.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert response.status_code == 401
    assert "Bearer" in response.headers["www-authenticate"]


def test_rotated_and_inactive_keys_are_rejected(http, user):
    assert data(http, "list_designs")["items"] == []
    new_key = user.profile.rotate_api_key()
    assert http.post("/mcp/", json={}).status_code == 401
    http.headers["Authorization"] = f"Bearer {new_key}"
    assert data(http, "list_designs")["items"] == []
    user.is_active = False
    user.save()
    assert http.post("/mcp/", json={}).status_code == 401


def test_host_and_origin_protection(http):
    assert http.post("/mcp/", headers={"Host": "attacker.example"}, json={}).status_code in {
        400,
        421,
    }
    assert (
        http.post("/mcp/", headers={"Origin": "https://attacker.example"}, json={}).status_code
        == 403
    )
    assert http.post("/mcp/", headers={"Origin": "http://testserver"}, json={}).status_code != 403


def test_signed_screenshot_links_are_refreshed(http, design):
    with patch.object(
        design.screenshot.storage,
        "url",
        side_effect=[
            "https://images.example/shot?signature=first",
            "https://images.example/thumb?signature=first",
            "https://images.example/shot?signature=second",
            "https://images.example/thumb?signature=second",
        ],
    ):
        first = data(http, "get_design", design_id=str(design.pk))
        second = data(http, "get_design", design_id=str(design.pk))
    assert first["screenshot_url"] != second["screenshot_url"]


def test_real_mcp_client_over_http(key, design, pair):
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    output = BytesIO()
    Image.new("RGB", (240, 160), "blue").save(output, "PNG")
    design.thumbnail.save("client.png", ContentFile(output.getvalue()))
    other = Design.objects.get(pk=pair[0]["design_id"])
    other.thumbnail.save("client2.png", ContentFile(output.getvalue()))

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(application, log_level="critical"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.01)
            assert server.started
            url = f"http://127.0.0.1:{sock.getsockname()[1]}/mcp/"

            async def check():
                async with Client(url, auth=key) as client:
                    assert {tool.name for tool in await client.list_tools()} == EXPECTED_TOOLS
                    result = await client.call_tool("get_design", {"design_id": str(design.pk)})
                    assert result.data["id"] == str(design.pk)
                    assert result.data["screenshot_url"]
                    inline = await client.call_tool(
                        "get_design_preview", {"design_id": str(design.pk)}
                    )
                    assert inline.content[1].type == "image"
                    assert inline.structured_content["width"] == 240
                    comparison = await client.call_tool(
                        "compare_design_previews", {"references": pair, "task": "pricing"}
                    )
                    assert [b.type for b in comparison.content] == ["text", "image"] * 2
                    assert comparison.structured_content["shared_tags"] == ["minimal"]

            asyncio.run(check())
        finally:
            server.should_exit = True
            thread.join(timeout=5)


def test_semantic_search_matches_rest(http, client, key, design):
    with (
        patch("apps.catalogue.services.embed", return_value=[1.0] + [0.0] * 767),
        patch("apps.catalogue.services.search_vectors", return_value=[(design.pk, 0.9)]),
    ):
        result = data(http, "search_designs", q="cozy")
        rest = client.get("/api/v1/designs", {"q": "cozy"}, HTTP_X_API_KEY=key).json()
    assert result == rest
    assert result["search_mode"] == "semantic"
    assert result["items"][0]["id"] == str(design.pk)


def test_filter_discovery_is_bounded(http, design):
    tags = Tag.objects.bulk_create([Tag(name=f"style-{i:03}") for i in range(101)])
    design.tags.set(tags)
    first = data(http, "get_design_filters")
    second = data(http, "get_design_filters", page=2)
    assert len(first["tags"]) == 100 and first["tags_pages"] == 2
    assert second["tags"] == ["style-100"]


def test_user_identity_comes_from_key_not_tool_arguments(http, django_user_model, grant_membership):
    other = django_user_model.objects.create_user(username="other", email="other@example.com")
    grant_membership(other)
    http.headers["Authorization"] = f"Bearer {other.profile.rotate_api_key()}"
    assert data(http, "get_user_info")["id"] == other.pk


@pytest.mark.parametrize("admin", [False, True])
def test_mcp_is_read_only_even_for_admins(http, user, admin):
    user.is_superuser = admin
    user.save()
    assert call(http, "submit_design_reference", payload={})["isError"]
    assert call(http, "retry_design", design_id=str(uuid4()))["isError"]


def test_mcp_access_is_independent_of_subscription_status(http, user):
    from apps.billing.models import BillingAccount

    assert data(http, "list_designs")["total"] == 0
    BillingAccount.objects.update_or_create(user=user, defaults={"status": "canceled"})
    response = http.post("/mcp/", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert response.status_code == 200


def test_guide_access_is_free_regardless_of_billing_state(http, user, design, grant_membership):
    from datetime import timedelta

    from django.utils import timezone

    from apps.billing.models import BillingAccount

    guide = "# Free guide with a unique marker"
    design.design_markdown = guide
    design.save()

    def check(allowed):
        result = call(http, "get_design", design_id=str(design.pk))
        assert not result.get("isError"), result
        detail = result["structuredContent"]
        assert detail["design_markdown"] == (guide if allowed else None)
        assert detail["design_markdown_locked"] is not allowed
        assert bool(guide in str(result)) == allowed  # Both text and structured tool content.
        assert detail["screenshot_url"].endswith("shot.jpg")
        assert data(http, "list_designs")["total"] == 1

    check(True)
    grant_membership(user)
    check(True)
    BillingAccount.objects.filter(user=user).update(cancel_at_period_end=True)
    check(True)
    BillingAccount.objects.filter(user=user).update(
        paid_until=timezone.now() - timedelta(seconds=1)
    )
    check(True)
    grant_membership(user)
    BillingAccount.objects.filter(user=user).update(status="canceled")
    check(True)


def test_site_filter_and_related_parity(http, client, key, design):
    from apps.catalogue.models import Site

    site = Site.objects.create(name="Example", url="https://example.com/")
    design.site = site
    design.save()
    args = {"site": str(site.pk)}
    assert (
        data(http, "list_designs", **args)
        == client.get("/api/v1/designs", args, HTTP_X_API_KEY=key).json()
    )
    assert data(http, "get_design", design_id=str(design.pk))["site"]["id"] == str(site.pk)
    with patch("apps.catalogue.services.embed", side_effect=ValueError("offline")):
        assert data(http, "search_designs", q="warm", **args)["total"] == 1


def test_motion_rest_mcp_parity_and_filter(http, client, key, design):
    design.video = "designs/videos/clip.mp4"
    design.motion_notes = "Cards slide on hover; no movement with reduced motion."
    design.video_width, design.video_height, design.video_duration = 640, 480, 3.0
    design.save()
    headers = {"HTTP_X_API_KEY": key}
    listed = data(http, "list_designs", has_motion=True)
    assert listed == client.get("/api/v1/designs", {"has_motion": "true"}, **headers).json()
    assert listed["total"] == 1
    detail = data(http, "get_design", design_id=str(design.pk))
    assert detail == client.get(f"/api/v1/designs/{design.pk}", **headers).json()
    assert detail["video_url"].endswith("clip.mp4")
    assert detail["motion_notes"] == design.motion_notes
    with patch("apps.catalogue.services.embed", side_effect=ValueError("offline")):
        assert data(http, "search_designs", q="warm", has_motion=True)["total"] == 1
    design.published = False
    design.save()
    assert data(http, "list_designs", has_motion=True)["total"] == 0
    assert call(http, "get_design", design_id=str(design.pk))["isError"]


def test_private_context_visibility_and_reset(http, user, design, django_user_model):
    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import ArenaBallot, SavedDesign

    other = Design.objects.create(
        title="Dense landing",
        fingerprint="b" * 64,
        submitted_by=user,
        capture_status="ready",
        screenshot="other.jpg",
        thumbnail="other.jpg",
    )
    common = Tag.objects.create(name="common")
    design.tags.add(common)
    other.tags.add(common, Tag.objects.create(name="dense"))
    a, b = sorted([design.pk, other.pk])
    ArenaBallot.objects.create(user=user, design_a=a, design_b=b, winner=design.pk)
    SavedDesign.objects.create(user=user, design=design)
    tool = "get_design_context"
    context = data(http, tool, task="landing", platform="desktop", limit=1)
    assert context["evidence"] == {
        "votes": 1,
        "saves": 1,
        "has_taste": True,
        "distinct_positive_designs": 1,
    }
    assert context["references"][0]["id"] == str(design.pk)
    assert (
        context["references"][0]["reference_version"]
        == data(http, "get_design", design_id=str(design.pk))["reference_version"]
    )
    assert context["references"][0]["wins"] == 1
    reasons = context["references"][0]["ranking_evidence"]
    assert reasons["save_points"] == 8 and reasons["comparison_points"] == 16
    assert reasons["leading_features"][0]["feature"] == "tag:minimal"
    signals = {signal["tag"]: signal for signal in context["tag_signals"]}
    assert signals["minimal"]["wins"] == signals["minimal"]["saves"] == 1
    assert signals["minimal"]["distinct_designs"] == 1
    assert signals["minimal"]["pattern"] == "single_example"
    assert signals["dense"]["losses"] == 1
    assert signals["dense"]["pattern"] == "losses_only"
    assert signals["common"] == {
        "tag": "common",
        "distinct_designs": 1,
        "distinct_positive_designs": 1,
        "positive_example_ids": [str(design.pk)],
        "pattern": "single_example",
        "saves": 1,
        "example_ids": {"saves": str(design.pk)},
    }
    save = SavedDesign.objects.get(user=user, design=design)
    save.taste_paused = True
    save.save()
    paused = data(http, tool, task="landing", platform="desktop", limit=1)
    assert paused["evidence"]["saves"] == 0 and paused["evidence"]["votes"] == 1
    assert paused["references"][0]["ranking_evidence"]["save_points"] == 0
    assert not paused["references"][0]["saved_since_reset"]
    assert data(http, "list_saved_designs")["total"] == 1
    save.taste_paused = False
    save.save()
    assert data(http, tool, task="unrelated")["references"] == []
    assert data(http, tool, task="landing", platform="mobile")["confidence"] == "none"
    assert data(http, tool, task="landing", kind="hero")["tag_signals"] == []
    owner = http.headers["Authorization"]
    stranger = django_user_model.objects.create_user(username="different", email="d@example.org")
    http.headers["Authorization"] = f"Bearer {stranger.profile.rotate_api_key()}"
    cold = data(http, tool, task="minimal")
    assert cold["confidence"] == "none"
    assert cold["references"][0]["ranking_evidence"] is None
    assert data(http, "list_saved_designs")["total"] == 0
    http.headers["Authorization"] = owner
    design.published = False
    design.save()
    assert data(http, tool, task="landing")["confidence"] == "none"
    assert data(http, "list_saved_designs")["total"] == 0
    design.published = True
    design.save()
    reset_taste(user)
    fresh = data(http, tool, task="warm")
    assert fresh["confidence"] == "none"
    assert fresh["tag_signals"] == []
    assert fresh["evidence"]["distinct_positive_designs"] == 0
    assert not fresh["references"][0]["saved_since_reset"]
    assert fresh["references"][0]["ranking_evidence"] is None
    saved = data(http, "list_saved_designs")["items"][0]
    assert saved["id"] == str(design.pk)
    assert saved["reference_version"] == fresh["references"][0]["reference_version"]


@pytest.mark.parametrize(
    "args", [{"task": " "}, {"task": "x", "limit": 7}, {"task": "x", "platform": "ios"}]
)
def test_context_validation(http, args):
    assert call(http, "get_design_context", **args)["isError"]


def test_screen_intent_mcp_rest_and_context_agree(http, client, key, design):
    design.kind = Design.Kind.AUTH_FORM
    design.title = "Member login"
    design.save()
    result = data(http, "search_designs", q="sign in")
    rest = client.get("/api/v1/designs", {"q": "sign in"}, HTTP_X_API_KEY=key).json()
    assert result == rest
    assert result["total"] == 1 and result["search_mode"] == "text"
    assert (
        result["items"][0]["id"]
        == data(http, "get_design_context", task="sign-in")["references"][0]["id"]
    )
    assert data(http, "search_designs", q="sign up")["total"] == 0


def test_directory_tools_separate_published_metadata_from_instructions(http, user, design):
    from apps.catalogue.models import AISkill, UILibrary

    design.kind = Design.Kind.UI_LIBRARY
    design.title = "Minimal UI"
    design.save()
    UILibrary.objects.create(
        design=design, frameworks=["React Native"], pricing=[{"billing": "free"}]
    )
    skill = AISkill.objects.create(
        name="Minimal critique",
        source_url="https://example.com/critique",
        submitted_by=user,
        installation="private-installer-sentinel",
        compatible_agents=["Codex"],
        skills_sh_installs=123,
    )
    libraries = "search_ui_libraries"
    skills = "search_ai_skills"
    assert data(http, libraries, framework="React")["total"] == 0
    result = data(http, libraries, q="minimal", framework="react native")
    assert result["total"] == 1
    assert result["items"][0]["billing"] == ["free"]
    assert result["items"][0]["id"] == str(design.pk)
    assert data(http, skills, agent="code")["total"] == 0
    result = data(http, skills, q="minimal", agent="codex", sort="installs")
    assert result["total"] == 1
    assert result["items"][0]["installs"] == 123
    assert "private-installer-sentinel" not in str(result)
    assert call(http, skills, sort="arbitrary")["isError"]
    user.is_superuser = True
    user.save()
    skill.published = False
    skill.save()
    design.published = False
    design.save()
    assert data(http, libraries)["total"] == data(http, skills)["total"] == 0


def test_flow_submission_and_read_boundary(http, user, design, client, key):
    from apps.catalogue.models import ProductFlow, Site

    site = Site.objects.create(name="Demo", url="https://example.com/")
    design.site = site
    design.save()
    end = Design.objects.create(
        title="Invite sent",
        kind="dashboard",
        site=site,
        submitted_by=user,
        source_url="https://example.com/sent",
        fingerprint="f" * 64,
        capture_status="ready",
        screenshot="sent.jpg",
        thumbnail="sent-small.jpg",
    )
    path = "/api/v1/flows"
    payload = {
        "key": "demo-invite",
        "title": "Invite a teammate",
        "objective": "Grow a team and show a receipt",
        "platform": "desktop_web",
        "rights_basis": "owned",
        "steps": [
            {
                "design_id": str(design.pk),
                "pattern": "Team invite",
                "state": "empty",
                "action": "Open invitation success state",
            },
            {
                "design_id": str(end.pk),
                "pattern": "Receipt",
                "state": "success",
                "action": "Return to dashboard",
                "alternative": "Invite another person",
            },
        ],
    }

    def submit(**changes):
        return client.post(
            path, {**payload, **changes}, content_type="application/json", HTTP_X_API_KEY=key
        )

    assert "/v1/flows" not in str(client.get("/api/openapi.json").json()["paths"])
    user.is_staff = True
    user.save()
    assert submit().status_code == 401
    user.is_superuser = True
    user.save()
    for changes in (
        {"title": "  "},
        {"title": "bad\x00input"},
        {"platform": "mobile_web"},
        {"steps": payload["steps"][:1]},
        {"steps": [payload["steps"][0]] * 2},
        {"published": True},
    ):
        assert submit(**changes).status_code == 422
    end.site = None
    end.save()
    assert submit().status_code == 422
    end.site = site
    end.save()
    created = submit()
    assert created.status_code == 201, created.content
    receipt = created.json()
    assert receipt["revision"] == 1 and not receipt["published"]
    assert submit().status_code == 200
    assert submit(title="New").status_code == 409
    find = "search_product_flows"
    read = "get_product_flow"
    flow_id = receipt["id"]
    path_detail = f"/flows/{flow_id}/"
    assert client.get(path_detail).status_code == 404
    assert b"No reviewed flows yet" in client.get("/flows/").content
    assert data(http, find)["total"] == 0
    assert call(http, read, flow_id=flow_id)["isError"]
    client.force_login(user)
    moderation = f"/admin/catalogue/productflow/{flow_id}/change/"
    assert client.get(moderation).status_code == 200
    assert client.post(moderation, {"published": "on", "reviewed_revision": "1"}).status_code == 302
    assert submit().json() == {**receipt, "published": True}
    assert data(http, find, q="desktop team invite")["total"] == 1
    assert data(http, find, q="mobile team invite")["total"] == 0
    assert data(http, find, q="team invite", state="empty")["total"] == 1
    assert data(http, find, platform="ios")["total"] == 0
    screens = "search_product_screens"
    assert data(http, screens)["total"] == 2
    assert data(http, screens, q="success state")["total"] == 1
    assert data(http, screens, q="success state", state="empty")["total"] == 0
    assert data(http, screens, q="team invite success state")["total"] == 0
    assert data(http, screens, q="grow")["total"] == 0
    assert data(http, find, q="grow")["total"] == 1
    assert data(http, find, q="receipt")["items"][0]["match"]["position"] == 2
    assert data(http, find, q="receipt", state="empty")["items"][0]["match"]["position"] == 1
    assert data(http, screens, q="team invite")["total"] == 1
    assert data(http, screens, q="team invite", state="success")["total"] == 0
    assert data(http, screens, q="Demo minimal")["items"][0]["match"]["position"] == 1
    assert data(http, screens, q="dashboard")["items"][0]["match"]["position"] == 2
    assert (
        data(http, "search_product_screens", state="success")["items"][0]["match"]["position"] == 2
    )
    result = data(http, read, flow_id=flow_id)
    assert (
        result["steps"][0]["design"]["reference_version"]
        == data(http, "get_design", design_id=str(design.pk))["reference_version"]
    )
    assert [s["design"]["id"] for s in result["steps"]] == [str(design.pk), str(end.pk)]
    assert result["steps"][1]["alternative"] == "Invite another person"

    def cite(task="team invite", **changes):
        screen = dict(flow_id=flow_id, position=1, state="empty") | changes
        return screen_review(http, design, task, screen)

    version = result["flow_version"]
    assert data(http, find)["items"][0]["flow_version"] == version
    assert data(http, screens)["items"][0]["flow_version"] == version
    assert cite()["unversioned_flow_steps"] == [1]
    pinned = cite(flow_version=version)
    assert pinned["unversioned_flow_steps"] == []
    assert pinned["needs_citation_review"] == []
    assert cite()["decisions"][0]["screen_url"].endswith(path_detail + "#step-1")
    assert cite()["needs_citation_review"] == []
    assert data(http, screens, q="invite teammate")["total"] == 1
    assert cite("invite teammate")["needs_citation_review"] == []
    for wrapped in (
        "Show me team invite examples",
        "Can you show me 3 examples of team invite screens?",
    ):
        assert data(http, find, q=wrapped)["total"] == 1
        assert data(http, screens, q=wrapped)["total"] == 1
        assert cite(wrapped)["needs_citation_review"] == []
    assert cite("desktop screen")["needs_citation_review"] == [1]
    assert cite("team invite success state")["needs_citation_review"] == [1]
    assert cite("grow")["needs_citation_review"] == [1]
    assert cite(state="success")["needs_citation_review"] == [1]
    assert cite(position=2)["needs_citation_review"] == [1]
    assert cite("mobile team invite")["needs_citation_review"] == [1]
    assert "capture" not in str(result) and "rights_basis" not in result
    client.logout()
    assert result["url"].endswith(path_detail)
    detail = client.get(path_detail)
    assert detail.status_code == 200 and "no-store" in detail["Cache-Control"]
    assert detail.content.index(b"Open invitation") < detail.content.index(b"Invite another person")
    assert b"rights_basis" not in detail.content
    assert b"Invite another person" in client.get(path_detail, HTTP_ACCEPT="text/markdown").content
    anchor = f"{path_detail}#step-2".encode()
    assert anchor in client.get(f"/designs/{end.pk}/").content
    listing = client.get("/flows/?view=screens&state=success&platform=desktop_web")
    assert anchor in listing.content and b"Open invitation" not in listing.content
    assert b"No matches" in client.get("/flows/?platform=ios").content
    assert b"Invite a teammate" in client.get("/flows/?q=team+invite").content
    assert client.post("/flows/").status_code == 405
    client.force_login(user)
    for changes in (
        {"published": False},
        {"screenshot": "new.jpg"},
        {"site": None},
        {"capture_status": "failed"},
    ):
        Design.objects.filter(pk=end.pk).update(**changes)
        row = cite()["decisions"][0]
        assert row["citation"] == "screen_not_supported" and "screen_url" not in row
        assert data(http, find)["total"] == 0
        assert data(http, "search_product_screens")["total"] == 0
        assert call(http, read, flow_id=flow_id)["isError"]
        assert client.get(path_detail).status_code == 404
        assert b"Invite a teammate" not in client.get("/flows/").content
        assert path_detail.encode() not in client.get(f"/designs/{design.pk}/").content
        end.save()
    changed = submit(title="New", expected_revision=1)
    assert changed.status_code == 200
    assert changed.json() == {**receipt, "revision": 2}
    assert submit(title="New", expected_revision=1).json() == changed.json()
    assert submit(title="Stale", expected_revision=1).status_code == 409
    assert client.post(moderation, {"published": "on", "reviewed_revision": "1"}).status_code == 200
    assert ProductFlow.objects.count() == 1
    assert data(http, find)["total"] == 0
    assert cite(flow_version=version)["decisions"][0]["citation"] == "screen_not_supported"
    assert client.post(moderation, {"published": "on", "reviewed_revision": "2"}).status_code == 302
    stale = cite(flow_version=version)
    assert stale["needs_citation_review"] == [1]
    assert stale["decisions"][0]["citation"] == "flow_changed"
    assert "screen_url" not in stale["decisions"][0]
    updated = data(http, read, flow_id=flow_id)["flow_version"]
    assert version != updated
    assert cite(flow_version=updated)["needs_citation_review"] == []


def test_page_section_search(http, design, client):
    tool = "search_page_sections"
    assert data(http, tool)["total"] == 0
    design.kind = Design.Kind.HERO
    design.save()
    assert data(http, tool, q="desktop hero")["total"] == 1
    assert data(http, tool, q="mobile hero")["total"] == 0
    result = data(http, tool, q="minimal hero section", kind="hero")
    assert result["total"] == 1
    assert result["items"][0]["id"] == str(design.pk)
    assert (
        result["items"][0]["reference_version"]
        == data(http, "get_design", design_id=str(design.pk))["reference_version"]
    )
    assert result["items"][0]["thumbnail_url"].endswith("thumb.jpg")
    assert data(http, tool, kind="footer")["total"] == 0
    assert call(http, tool, kind="landing_page")["isError"]
    assert data(http, tool, q="billing settings")["total"] == 0
    url = "/flows/?view=sections&kind=hero&q=minimal"
    assert design.title.encode() in client.get(url).content
    md = client.get(url, HTTP_ACCEPT="text/markdown")
    assert md["Content-Type"].startswith("text/markdown") and design.title.encode() in md.content
    design.published = False
    design.save()
    assert data(http, tool)["total"] == 0
    assert design.title.encode() not in client.get(url).content


def test_private_project_briefs(http, user, design, client, django_user_model, settings):
    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import ProjectBrief, SavedDesign

    settings.POSTHOG_API_KEY = "analytics-disabled-on-private-editor"
    settings.SENTRY_BROWSER_DSN = "https://public@example.org/1"
    other = django_user_model.objects.create_user(username="other", email="other@example.org")
    mine = SavedDesign.objects.create(user=user, design=design)
    theirs = SavedDesign.objects.create(user=other, design=design)
    root = "/briefs/"
    assert client.get(root).status_code == 302
    client.force_login(user)
    page = client.get(root, HTTP_ACCEPT="text/markdown")
    assert page.status_code == 200 and page["Content-Type"].startswith("text/html")
    assert "no-store" in page["Cache-Control"]
    assert "thumb.jpg" in page.text
    assert "analytics-disabled-on-private-editor" not in page.text
    assert "sentry-config" not in page.text
    assert root in client.get("/rankings/?mode=personal").text
    fields = {
        "project": "atlas",
        "prefer": "Dense tables <test>",
        "avoid": "Auto motion",
        "pins": [mine.pk],
        "version": "0",
    }
    for changes in (
        {"pins": [theirs.pk]},
        {"project": "invalid slug"},
        {"prefer": "", "avoid": "", "pins": []},
    ):
        assert client.post(root, {**fields, **changes}).status_code == 200
        assert not ProjectBrief.objects.exists()
    created = client.post(root, fields)
    assert created.status_code == 302
    path = created.url
    assert "Dense tables &lt;test&gt;" in client.get(path).text
    assert client.post(root, fields).status_code == 200
    assert ProjectBrief.objects.count() == 1
    tool = "get_design_context"

    def read(**kw):
        return data(http, tool, task="pricing", project="atlas", **kw)

    missing = read()
    assert not missing["available"] and "Dense tables" not in str(missing)
    assert data(http, tool, task="pricing", project="other") == missing
    assert call(http, tool, task="pricing", project="Atlas!")["isError"]
    assert call(http, tool, task="pricing", project="")["isError"]
    shared = {**fields, "version": "1", "share_mcp": "on"}
    assert client.post(path, shared).status_code == 302
    context = read()
    assert context["prefer"] == fields["prefer"] and context["avoid"] == fields["avoid"]
    assert context["references"][0]["id"] == str(design.pk)
    assert (
        context["references"][0]["reference_version"]
        == data(http, "get_design", design_id=str(design.pk))["reference_version"]
    )
    assert "taste_check" not in context
    assert "evidence" not in context and "tag_signals" not in context
    assert "ranking_evidence" not in context["references"][0]
    assert read(platform="mobile")["references"] == []
    assert read(kind="dashboard")["references"] == []
    assert "Dense tables" not in str(data(http, tool, task="pricing"))
    assert data(http, tool, task="pricing", project="other") == missing
    design.published = False
    design.save()
    assert read()["references"] == []
    design.published = True
    design.save()
    client.force_login(other)
    assert client.get(path).status_code == 404
    assert client.post(path, shared).status_code == 404
    assert "atlas" not in client.get(root).text
    old = http.headers["Authorization"]
    http.headers["Authorization"] = f"Bearer {other.profile.rotate_api_key()}"
    assert read() == missing
    http.headers["Authorization"] = old
    mine.delete()
    assert read()["references"] == []
    reset_taste(user)
    assert read() == missing
    client.force_login(user)
    assert "Dense tables" in client.get(path).text
    stale = client.post(path, {**shared, "version": "2"})
    assert stale.status_code == 200 and "Reload before editing" in stale.text
    assert read() == missing
    delete = {"action": "delete", "version": "3"}
    assert client.post(path, delete).status_code == 200
    assert client.post(path, {**delete, "confirm": "yes"}).status_code == 302
    assert not ProjectBrief.objects.exists()


def test_pin_regions(http, user, design, client, django_user_model, settings):
    from apps.catalogue.briefs import image_hash
    from apps.catalogue.models import PinNote, ProjectBrief, SavedDesign

    settings.POSTHOG_API_KEY = "disabled-here"
    pin = SavedDesign.objects.create(user=user, design=design)
    brief = ProjectBrief.objects.create(owner=user, project="atlas", share_mcp=True)
    second = ProjectBrief.objects.create(owner=user, project="other", share_mcp=True)
    brief.pins.add(pin)
    second.pins.add(pin)
    path = f"/briefs/{brief.pk}/pins/{pin.pk}/"
    client.force_login(user)
    page = client.get(path, HTTP_ACCEPT="text/markdown")
    assert page.status_code == 200 and "no-store" in page["Cache-Control"]
    assert page.text.count('name="region"') == 10 and "disabled-here" not in page.text
    assert path in client.get(f"/briefs/{brief.pk}/").text
    fields = {
        "version": 1,
        "asset": image_hash(design),
        "observation": "Borrow <spacing>",
        "region": "top-left",
    }

    def read(project="atlas"):
        return data(http, "get_design_context", task="pricing", project=project)["references"][0]

    for invalid in [
        {"feedback": "keep:invalid"},
        {"region": "bogus"},
        {"asset": "old"},
        {"observation": "x" * 401},
    ]:
        assert client.post(path, {**fields, **invalid}).status_code == 200
        assert not PinNote.objects.exists()
    assert client.post(path, fields).status_code == 302
    assert "annotation" not in read()
    assert "Borrow &lt;spacing&gt;" in client.get(path).text
    shared = {**fields, "share_mcp": "on"}
    assert client.post(path, shared).status_code == 200
    assert client.post(path, {**shared, "version": 2}).status_code == 302
    assert read()["annotation"] == {"region": "top-left", "observation": fields["observation"]}
    assert "annotation" not in read("other")
    assert "Borrow" not in str(data(http, "get_design_context", task="pricing"))
    client.force_login(django_user_model.objects.create_user(username="other"))
    assert client.get(path).status_code == client.post(path, shared).status_code == 404
    client.force_login(user)
    design.screenshot = "new.jpg"
    design.save()
    assert "annotation" not in read()
    assert "screenshot changed" in client.get(path).text
    assert client.post(path, {**shared, "version": 3}).status_code == 200
    updated = {**shared, "asset": image_hash(design)}
    assert client.post(path, {**updated, "version": 3, "action": "delete"}).status_code == 302
    assert not PinNote.objects.exists()
    assert client.post(path, {**updated, "version": 4}).status_code == 302
    unpin = {"project": "atlas", "version": 5, "prefer": "airy"}
    assert client.post(f"/briefs/{brief.pk}/", unpin).status_code == 302
    assert not PinNote.objects.exists()
    assert client.get(path).status_code == 404
    second_path = f"/briefs/{second.pk}/pins/{pin.pk}/"
    assert client.post(second_path, updated).status_code == 302
    pin.delete()
    assert not PinNote.objects.exists()


def test_private_screenshots(http, user, client, django_user_model, settings, monkeypatch):
    from io import BytesIO

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    from apps.catalogue import captures
    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import PrivateCapture, ProjectBrief

    brief = ProjectBrief.objects.create(
        owner=user, project="atlas", prefer="tables", share_mcp=True
    )
    other = ProjectBrief.objects.create(owner=user, project="other", share_mcp=True)
    settings.POSTHOG_API_KEY = "analytics-disabled-here"
    settings.SENTRY_BROWSER_DSN = "https://public@example.org/1"
    path = f"/briefs/{brief.pk}/captures/"
    assert client.get(path).status_code == 302
    client.force_login(user)

    def upload():
        buf = BytesIO()
        meta = Image.Exif()
        meta[270] = "remove-location"
        Image.new("RGBA", (1800, 900), (255, 0, 0, 0)).save(buf, "PNG", exif=meta)
        return SimpleUploadedFile("sensitive-name.png", buf.getvalue())

    fields = {"version": 1, "permission": "on", "observation": "Read <spacing>", "share_mcp": "on"}
    assert (
        client.post(path, {**fields, "screenshot": upload(), "permission": ""}).status_code == 200
    )
    assert not PrivateCapture.objects.exists()
    assert client.post(path, {**fields, "screenshot": upload()}).status_code == 302
    capture = PrivateCapture.objects.get()
    assert not capture.share_mcp
    edit = f"{path}{capture.pk}/"
    url = edit + "image/"
    for page in [path, edit]:
        resp = client.get(page, HTTP_ACCEPT="text/markdown")
        assert "no-store" in resp["Cache-Control"]
        assert "analytics-disabled-here" not in resp.text and "sentry-config" not in resp.text
        assert "Read &lt;spacing&gt;" in resp.text and url in resp.text
        assert "sensitive-name" not in resp.text
    resp = client.get(url, HTTP_ACCEPT="text/markdown")
    assert resp["Content-Type"] == "image/jpeg"
    assert resp["Cross-Origin-Resource-Policy"] == "same-origin"
    assert "no-store" in resp["Cache-Control"]
    assert b"remove-location" not in resp.content
    with Image.open(BytesIO(resp.content)) as img:
        assert img.size == (1600, 800) and not img.getexif()
        assert img.getpixel((0, 0)) == (255, 255, 255)
    assert capture.palette == ["#ffffff"]
    assert client.get(url.replace(str(brief.pk), str(other.pk))).status_code == 404
    assert client.post(path, {**fields, "screenshot": upload()}).status_code == 200
    monkeypatch.setattr(captures, "MAX_PER_USER", 1)
    assert (
        "limit reached" in client.post(path, {**fields, "version": 2, "screenshot": upload()}).text
    )
    assert PrivateCapture.objects.count() == 1

    def read(project="atlas", **kwargs):
        return data(http, "get_design_context", task="pricing", project=project, **kwargs)

    assert not read()["capture_notes"]
    note = {**fields, "version": 2, "region": "middle-left", "feedback": "keep:density"}
    assert client.post(edit, note).status_code == 302
    version = read()["capture_notes"][0]["note_version"]
    assert len(version) == 64
    assert read()["capture_notes"] == [
        {
            "note_version": version,
            "region": "middle-left",
            "observation": fields["observation"],
            "palette": ["#ffffff"],
            "feedback": "keep:density",
        }
    ]
    assert not read("other")["capture_notes"]
    assert not read(platform="desktop")["capture_notes"]
    assert not read(kind="landing")["capture_notes"]
    assert "spacing" not in str(data(http, "get_design_context", task="pricing"))
    client.force_login(django_user_model.objects.create_user(username="other"))
    for page in [path, edit, url]:
        assert client.get(page).status_code == 404
    assert client.post(edit, {"action": "delete", "version": 3}).status_code == 404
    client.force_login(user)
    reset_taste(user)
    assert not read()["available"]
    assert client.post(edit, {"action": "delete", "version": 3}).status_code == 200
    assert client.post(edit, {"action": "delete", "version": 4}).status_code == 302
    assert not PrivateCapture.objects.exists() and client.get(url).status_code == 404
    assert client.post(path, {**fields, "version": 5, "screenshot": upload()}).status_code == 302
    brief.delete()
    assert not PrivateCapture.objects.exists()


def test_decision_review(http, user, design, django_user_model):
    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import ProjectBrief, SavedDesign

    tool = "review_design_decisions"
    entry = {
        "design_id": str(design.pk),
        "basis": "task",
        "choice": "Quiet hero",
        "reason": "Prioritize the CTA",
    }

    def check(task="warm landing", decisions=None, **kw):
        return data(http, tool, task=task, decisions=decisions or [entry], **kw)

    assert check("mobile landing")["needs_citation_review"] == [1]
    assert check("desktop landing")["needs_citation_review"] == []
    result = check()
    row = result["decisions"][0]
    assert row["citation"] == "metadata_match"
    assert row["reference"]["url"].endswith(design.get_absolute_url())
    assert result["missing_preview_checks"] == [1]
    assert result["needs_citation_review"] == []
    assert not SavedDesign.objects.exists()
    assert check(platform="mobile")["decisions"][0]["citation"] == "unavailable_or_out_of_scope"
    style = {**entry, "basis": "style", "preview_check": "At 390px the CTA wraps"}
    pin = {**entry, "basis": "project_pin"}
    mismatch = check("billing settings", [entry, style, pin])
    assert mismatch["needs_citation_review"] == [1, 3]
    assert mismatch["missing_preview_checks"] == [1, 3]
    assert "thumbnail" not in str(mismatch)
    for invalid in [
        [],
        [entry] * 7,
        [{**entry, "choice": " "}],
        [{**entry, "basis": "inferred"}],
        [{**entry, "user_id": 1}],
    ]:
        assert call(http, tool, task="warm", decisions=invalid)["isError"]

    brief = ProjectBrief.objects.create(
        owner=user, project="atlas", prefer="private text", share_mcp=True
    )
    save = SavedDesign.objects.create(user=user, design=design)
    brief.pins.add(save)
    context = data(http, "get_design_context", task="pricing", project="atlas")
    project = {"project": "atlas", "brief_version": context["brief_version"]}
    result = check(decisions=[pin], **project)
    assert result["decisions"][0]["citation"] == "current_project_pin"
    assert "private text" not in str(result) and "atlas" not in str(result)
    missing = check(project="atlas")
    assert not missing["available"] and not missing["decisions"]
    old = http.headers["Authorization"]
    other = django_user_model.objects.create_user(username="other")
    http.headers["Authorization"] = f"Bearer {other.profile.rotate_api_key()}"
    assert check(**project) == missing
    http.headers["Authorization"] = old
    save.delete()
    assert check(decisions=[pin], **project)["needs_citation_review"] == [1]
    design.published = False
    design.save()
    assert "reference" not in check()["decisions"][0]
    reset_taste(user)
    assert check(**project) == missing
    brief.refresh_from_db()
    brief.share_mcp = True
    brief.save()
    assert check(**project) == missing


def screen_review(http, design, task, screen):
    entry = dict(
        design_id=str(design.pk), basis="screen", screen=screen, choice="CTA", reason="Emphasis"
    )
    return data(http, "review_design_decisions", task=task, decisions=[entry])


def test_invalid_screen_claims(http, design):
    entry = dict(design_id=str(design.pk), basis="screen", choice="CTA", reason="Emphasis")
    for changes in [
        {},
        dict(basis="task", screen=dict(state="empty")),
        dict(screen=dict(state="empty", flow_id=str(design.pk))),
        dict(screen=dict(state="empty", position=1)),
        dict(screen=dict(state="empty", flow_version="a" * 64)),
        dict(screen=dict(state="empty", flow_id=str(design.pk), position=1, flow_version="bad")),
        dict(screen=dict(state="")),
    ]:
        assert call(http, "review_design_decisions", task="invite", decisions=[entry | changes])[
            "isError"
        ]


def test_standalone_screen_visibility(http, client, design):
    from apps.catalogue.models import CaptureReceipt, Site

    tool = "search_product_screens"
    design.site = Site.objects.create(name="Example", url="https://example.com/")
    design.kind = "dashboard"
    design.save()
    assert data(http, tool)["total"] == 0
    CaptureReceipt.objects.create(
        design=design,
        key="internal-01",
        state="empty",
        platform="desktop_web",
        rights_basis="owned",
        digest="private",
        screenshot_digest="private",
    )
    result = data(
        http, tool, q="Example minimal empty state dashboard", state="empty", platform="desktop_web"
    )
    assert result["total"] == 1
    item = result["items"][0]
    assert data(http, tool, q="desktop dashboard")["total"] == 1
    assert data(http, tool, q="mobile dashboard")["total"] == 0
    assert item["source"] == "standalone" and item["id"] is None

    def cite(task="empty dashboard", state="empty"):
        return screen_review(http, design, task, dict(state=state))

    assert cite()["decisions"][0]["screen_url"] == item["url"]
    assert not cite()["needs_citation_review"]
    assert cite(state="error")["needs_citation_review"] == [1]
    for generic in ("!!!", "design a screen", "desktop"):
        assert cite(generic)["needs_citation_review"] == [1]
    assert cite("billing settings")["needs_citation_review"] == [1]
    assert "private" not in str(cite()["decisions"])
    assert item["match"]["design"]["id"] == str(design.pk)
    assert item["match"]["position"] is None and "action" not in item["match"]
    assert item["url"].endswith(design.get_absolute_url())
    assert data(http, "search_product_flows")["total"] == 0
    for kw in [{"platform": "ios"}, {"state": "success"}, {"q": "billing settings"}]:
        assert data(http, tool, **kw)["total"] == 0
    path = "/flows/?view=screens&state=empty"
    html = client.get(path).text
    md = client.get(path, HTTP_ACCEPT="text/markdown").text
    for text in [str(item), html, md]:
        assert design.title in text and design.get_absolute_url() in text
        assert "internal-01" not in text and "rights_basis" not in text
    assert "Standalone" in html
    design.title = "Retry after error state"
    design.save()
    assert data(http, tool, q="error state")["total"] == 0
    assert data(http, tool, q="empty state")["total"] == 1
    assert cite("error state")["needs_citation_review"] == [1]
    design.title = "Workspace switcher"
    design.save()
    assert data(http, tool, q="switch between workspaces")["total"] == 1
    assert cite("switch workspace")["needs_citation_review"] == []
    assert cite("switch team")["needs_citation_review"] == [1]
    for invalid in [
        {"published": False},
        {"site": None},
        {"viewport_width": 360},
        {"capture_status": "failed"},
        {"thumbnail": ""},
    ]:
        Design.objects.filter(pk=design.pk).update(**invalid)
        assert not data(http, tool)["items"]
        assert cite()["needs_citation_review"] == [1]
        assert design.title not in client.get(path).text
        design.save()


def test_project_feedback(http, user, client, design):
    from apps.catalogue.briefs import image_hash
    from apps.catalogue.models import ProjectBrief, SavedDesign

    pin = SavedDesign.objects.create(user=user, design=design)
    brief = ProjectBrief.objects.create(owner=user, project="atlas", share_mcp=True)
    brief.pins.add(pin)
    brief.captures.create(
        preview=b"private", observation="Keep row gaps", feedback="keep:spacing", share_mcp=True
    )
    brief.captures.create(preview=b"private", observation="Private", feedback="change:color")
    path = f"/briefs/{brief.pk}/pins/{pin.pk}/"
    client.force_login(user)
    assert "Change · spacing" in client.get(path).text
    fields = {
        "version": 1,
        "asset": image_hash(design),
        "region": "top-left",
        "feedback": "change:spacing",
        "observation": "Reduce padding",
    }
    assert client.post(path, fields).status_code == 302

    def context(**kwargs):
        return data(http, "get_design_context", task="pricing", project="atlas", **kwargs)

    def receipt(**kwargs):
        return data(
            http,
            "review_design_decisions",
            task="pricing",
            decisions=[
                {
                    "design_id": str(design.pk),
                    "choice": "Inset header",
                    "basis": "style",
                    "reason": "Hierarchy",
                }
            ],
            **kwargs,
        )

    private = context()
    assert private["feedback_by_trait"] == {
        "spacing": {"keep": [{"capture_note": 1}], "change": [], "ask_owner": False}
    }
    project = {"project": "atlas", "brief_version": private["brief_version"]}
    assert not receipt(**project)["revisit_with_owner"]
    assert client.post(path, {**fields, "version": 2, "share_mcp": "on"}).status_code == 302
    assert receipt(**project)["available"] is False
    shared = context()
    assert shared["feedback_by_trait"] == {
        "spacing": {"keep": [{"capture_note": 1}], "change": [{"reference": 1}], "ask_owner": True}
    }
    assert not context(platform="mobile")["feedback_by_trait"]
    project["brief_version"] = shared["brief_version"]
    result = receipt(**project)
    assert result["revisit_with_owner"] == [1]
    assert result["decisions"][0]["owner_feedback"] == {
        "feedback": "change:spacing",
        "region": "top-left",
    }
    assert "Reduce padding" not in str(result)
    assert not receipt()["revisit_with_owner"]
    design.screenshot = "changed.jpg"
    design.save()
    assert not receipt(**project)["revisit_with_owner"]
    assert context()["feedback_by_trait"] == private["feedback_by_trait"]


def test_project_pin_task_priority_before_limit(http, user, design):
    from apps.catalogue.models import ProjectBrief, SavedDesign

    brief = ProjectBrief.objects.create(owner=user, project="demo", share_mcp=True)
    design.kind = "dashboard"
    design.title = "Download invoice"
    design.save()
    brief.pins.add(SavedDesign.objects.create(user=user, design=design))
    decoy = Design.objects.create(
        title="Billing history",
        description="Download invoice",
        kind="dashboard",
        submitted_by=user,
        fingerprint="b" * 64,
        source_url="https://example.org/",
        capture_status="ready",
        screenshot="two.jpg",
        thumbnail="small.jpg",
    )
    brief.pins.add(SavedDesign.objects.create(user=user, design=decoy))
    for index in range(3):
        brief.captures.create(
            preview=b"private",
            observation=f"Download invoice {index}",
            feedback="change:spacing",
            share_mcp=index < 2,
        )

    def read(limit, **scope):
        return data(
            http,
            "get_design_context",
            task="download invoice",
            project="demo",
            limit=limit,
            **scope,
        )

    first = read(1)
    assert first["references"][0]["id"] == str(design.pk)
    assert first["more_references"] and first["more_capture_notes"]
    assert len(first["capture_notes"]) == 1
    assert first["feedback_by_trait"]["spacing"]["change"] == [{"capture_note": 1}]
    full = read(2)
    assert not full["more_references"] and not full["more_capture_notes"]
    assert [r["task_metadata_match"] for r in full["references"]] == [True, False]
    assert len(full["capture_notes"]) == 2 and "Download invoice 2" not in str(full)
    mobile = read(1, platform="mobile")
    assert not mobile["more_references"] and not mobile["more_capture_notes"]
    assert not mobile["references"] and not mobile["capture_notes"]
    design.published = False
    design.save()
    remaining = read(1)
    assert not remaining["more_references"]
    assert not remaining["references"][0]["task_metadata_match"]


def test_preview_coverage(http, design):
    tool = "review_design_decisions"
    entry = dict(design_id=str(design.pk), basis="style", choice="CTA", reason="Emphasis")
    small = dict(width=390, state="error")
    large = dict(width=1280, state="error")
    focus = dict(width=390, state="focus")
    issue = dict(**small, outcome="issue", observation="Error overlaps CTA")
    ok = dict(**small, outcome="ok", observation="Header fits")
    choices = [
        dict(**entry, previews=[ok, issue, dict(ok, state="focus")]),
        dict(**entry, preview_check="390 error"),
        entry,
    ]
    args = dict(task="landing", decisions=choices, preview_targets=[small, large, focus, small])
    result = data(http, tool, **args)
    assert result["unchecked_targets"] == [
        dict(decision=1, **large),
        *(dict(decision=i, **target) for i in (2, 3) for target in (small, large, focus)),
    ]
    assert result["missing_preview_checks"] == [3]
    assert result["reported_issues"] == [dict(decision=1, preview=2)]
    assert result["decisions"][0]["previews"][1] == issue
    no_targets = data(http, tool, task="landing", decisions=choices)
    assert not no_targets["unchecked_targets"]
    assert no_targets["reported_issues"] == result["reported_issues"]
    assert "unchecked_targets" not in data(http, tool, project="absent", **args)
    for targets in ([], [small] * 9, [dict(small, width=0)], [dict(small, state=" ")]):
        assert call(http, tool, **dict(args, preview_targets=targets))["isError"]
    for previews in (
        [ok] * 9,
        [dict(ok, observation=" ")],
        [dict(ok, outcome="maybe")],
        [dict(ok, url="private")],
    ):
        assert call(http, tool, task="landing", decisions=[dict(**entry, previews=previews)])[
            "isError"
        ]


def test_reference_inspection_is_per_choice_and_version(http, design):
    tool = "review_design_decisions"
    entry = dict(design_id=str(design.pk), basis="style", choice="FAQ", reason="Spacing")
    full = dict(entry, reference_inspection="full_screenshot")
    version = data(http, "get_design", design_id=str(design.pk))["reference_version"]
    current = dict(full, reference_version=version)
    choices = [
        dict(entry, reference_version=version, reference_inspection="thumbnail"),
        current,
        full,
        dict(entry, reference_inspection="metadata", reference_version=version),
        dict(entry, reference_version=version, preview_check="Tested mobile"),
    ]

    def review():
        return data(http, tool, task="pricing", decisions=choices)

    receipt = review()
    assert receipt["needs_reference_inspection"] == [1, 3, 4, 5]
    assert receipt["decisions"][1]["reference_inspection"] == "full_screenshot"
    assert receipt["unversioned_citations"] == [3]
    assert not receipt["needs_citation_review"]
    assert "needs_reference_inspection" not in data(
        http, tool, task="pricing", decisions=choices, project="absent"
    )
    invalid = dict(entry, reference_inspection="https://invalid.example/")
    assert call(http, tool, task="pricing", decisions=[invalid])["isError"]
    design.screenshot = "new/screenshot.jpg"
    design.save(update_fields=["screenshot"])
    assert review()["needs_reference_inspection"] == [1, 2, 3, 4, 5]
    design.published = False
    design.save(update_fields=["published"])
    assert not review()["needs_reference_inspection"]


def test_citation_detects_replaced_reference(http, design):
    tool = "review_design_decisions"
    entry = dict(design_id=str(design.pk), basis="style", choice="CTA", reason="Emphasis")

    def current():
        return data(http, "get_design", design_id=str(design.pk))["reference_version"]

    def review():
        return data(http, tool, task="landing", decisions=[entry])

    assert review()["unversioned_citations"] == [1]
    entry["reference_version"] = "invalid"
    assert call(http, tool, task="landing", decisions=[entry])["isError"]
    entry["reference_version"] = current()
    assert not review()["unversioned_citations"]
    assert not review()["needs_citation_review"]
    design.screenshot = "new/screenshot.jpg"
    design.save(update_fields=["screenshot"])
    stale = review()
    assert stale["decisions"][0]["citation"] == "reference_changed"
    assert stale["needs_citation_review"] == [1]
    assert "new/screenshot" not in str(stale)
    assert current() not in str(stale)
    entry["reference_version"] = current()
    assert not review()["needs_citation_review"]
    design.tags.clear()
    assert review()["needs_citation_review"] == [1]
    design.published = False
    design.save(update_fields=["published"])
    assert review()["decisions"][0]["citation"] == "unavailable_or_out_of_scope"


def test_review_and_clear_project_sharing(http, user, client, design, django_user_model, settings):
    from apps.catalogue.briefs import image_hash
    from apps.catalogue.models import ProjectBrief, SavedDesign

    settings.POSTHOG_API_KEY = "analytics-disabled-here"
    settings.SENTRY_BROWSER_DSN = "https://public@example.org/1"
    brief = ProjectBrief.objects.create(owner=user, project="atlas", prefer="Quiet <tables>")
    pin = SavedDesign.objects.create(user=user, design=design)
    brief.pins.add(pin)
    note = brief.pinnote_set.create(
        pin=pin,
        observation="Wider gaps",
        region="top-left",
        share_mcp=True,
        image_hash=image_hash(design),
        feedback="change:spacing",
    )
    capture = brief.captures.create(
        preview=b"private-image",
        observation="Keep row gaps",
        palette=["#abbccd"],
        feedback="keep:spacing",
        share_mcp=True,
    )
    brief.captures.create(preview=b"private", observation="Unselected", palette=["#001122"])
    other = ProjectBrief.objects.create(owner=user, project="other", share_mcp=True)
    other.captures.create(preview=b"private", observation="Other brief", share_mcp=True)
    root = f"/briefs/{brief.pk}/"
    path = root + "sharing/"
    assert client.get(path).status_code == 302
    client.force_login(django_user_model.objects.create_user(username="elsewhere"))
    action = {"version": 1, "action": "clear"}
    assert client.get(path).status_code == client.post(path, action).status_code == 404
    client.force_login(user)
    assert path in client.get(root).text
    response = client.get(path, HTTP_ACCEPT="text/markdown")
    assert (
        response["Content-Type"].startswith("text/html") and "no-store" in response["Cache-Control"]
    )
    assert "analytics-disabled-here" not in response.text and "sentry-config" not in response.text
    for value in (
        "MCP is off",
        "Quiet &lt;tables&gt;",
        "Wider gaps",
        "Keep row gaps",
        "#abbccd",
        "Both keep and change",
    ):
        assert value in response.text
    for value in ("private-image", "Unselected", "#001122", "Other brief", "/image/"):
        assert value not in response.text

    def context():
        return data(http, "get_design_context", task="pricing", project="atlas")

    assert not context()["available"]
    brief.share_mcp = True
    brief.revision += 1
    brief.save()
    assert context()["feedback_by_trait"]["spacing"]["ask_owner"]
    assert client.post(path, action).url == path
    assert "MCP is on" in client.get(path).text
    design.screenshot = "new.jpg"
    design.save()
    changed = client.get(path).text
    assert "Screenshot replaced" in changed and "Wider gaps" not in changed
    assert "Both keep and change" not in changed
    assert client.post(path, {**action, "version": 2}).url == path
    assert not context()["available"]
    for row in (brief, note, capture):
        row.refresh_from_db()
        assert not row.share_mcp
    assert brief.revision == 3 and brief.pins.get() == pin
    assert note.observation == "Wider gaps" and capture.preview == b"private-image"
    assert other.captures.get().share_mcp
    other.refresh_from_db()
    assert other.share_mcp


def test_inline_thumbnail(http, design):
    from base64 import b64decode
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    output = BytesIO()
    meta = Image.Exif()
    meta[270] = "remove-location"
    image = Image.new("RGBA", (1440, 720), (255, 0, 0, 0))
    image.paste("black", (720, 0, 1440, 720))
    image.save(output, "PNG", exif=meta)
    design.thumbnail.save("inline.png", ContentFile(output.getvalue()))
    version = data(http, "get_design", design_id=str(design.pk))["reference_version"]
    result = call(http, "get_design_preview", design_id=str(design.pk), reference_version=version)
    assert result["structuredContent"] == {
        "design_id": str(design.pk),
        "reference_version": version,
        "source": "thumbnail",
        "width": 768,
        "height": 384,
        "approximate_palette": [
            {"hex": "#ffffff", "percent": 50.0},
            {"hex": "#000000", "percent": 50.0},
        ],
    }
    text, block = result["content"]
    assert "#ffffff 50%" in text["text"] and "#000000 50%" in text["text"]
    assert "#ff0000" not in str(result)  # transparent source pixels
    assert "Thumbnail only" in text["text"] and "inline.png" not in str(result)
    assert block["type"] == "image" and block["mimeType"] == "image/jpeg"
    decoded = b64decode(block["data"], validate=True)
    assert len(decoded) <= 512 * 1024
    with Image.open(BytesIO(decoded)) as preview:
        assert preview.format == "JPEG" and preview.size == (768, 384)
        assert not preview.getexif()
        assert preview.getpixel((20, 20)) == (255, 255, 255)
        assert preview.getpixel((700, 20)) == (0, 0, 0)


def test_preview_checks_version_before_and_after_read(http, design):
    args = {"design_id": str(design.pk)}
    version = data(http, "get_design", **args)["reference_version"]
    tool = "get_design_preview"

    def change_metadata(field):
        design.tags.add(Tag.objects.create(name="unexpected"))
        return (10, 10), "discarded-image", [{"hex": "#abcdef", "percent": 100}]

    with patch("apps.hosted_mcp.previews.encode_thumbnail", side_effect=change_metadata) as encode:
        for stale in ("invalid", "0" * 64):
            assert call(http, tool, reference_version=stale, **args)["isError"]
        encode.assert_not_called()
        result = call(http, tool, reference_version=version, **args)
        encode.assert_called_once()
        assert (
            result["isError"]
            and "discarded-image" not in str(result)
            and "#abcdef" not in str(result)
        )
        assert call(http, tool, reference_version=version, **args)["isError"]
        encode.assert_called_once()


def test_preview_never_serves_hidden_or_private_images(http, design, user):
    from apps.catalogue.models import ProjectBrief

    brief = ProjectBrief.objects.create(owner=user, project="atlas", share_mcp=True)
    capture = brief.captures.create(observation="Private", preview=b"private", share_mcp=True)
    user.is_superuser = True
    user.save()
    with patch("apps.hosted_mcp.previews.encode_thumbnail") as encode:
        for value in (capture.pk, uuid4()):
            assert call(http, "get_design_preview", design_id=str(value))["isError"]
        design.published = False
        design.save()
        assert call(http, "get_design_preview", design_id=str(design.pk))["isError"]
        design.published = True
        design.capture_status = "pending"
        design.save()
        assert call(http, "get_design_preview", design_id=str(design.pk))["isError"]
        encode.assert_not_called()


def test_preview_rechecks_moderation_and_sanitizes_errors(http, design):
    from django.core.files.base import ContentFile

    def withdraw(field):
        Design.objects.filter(pk=design.pk).update(published=False)
        return (10, 10), "private", [{"hex": "#abcdef", "percent": 100}]

    design.thumbnail.save("untrusted.png", ContentFile(b"bad"))
    result = call(http, "get_design_preview", design_id=str(design.pk))
    assert result["isError"] and "untrusted" not in str(result)
    with patch("apps.hosted_mcp.previews.encode_thumbnail", side_effect=withdraw):
        result = call(http, "get_design_preview", design_id=str(design.pk))
    assert result["isError"] and "private" not in str(result) and "#abcdef" not in str(result)


def test_context_counts_distinct_positive_references_in_scope(http, user):
    from apps.catalogue.models import ArenaBallot, SavedDesign
    from apps.catalogue.tests.test_retrieval import reference

    favorite = reference(user, "hero", "Dark hero")
    trait = Tag.objects.create(name="dark")
    contrast = Tag.objects.create(name="bright")
    favorite.tags.add(trait)
    for i in range(5):
        rival = reference(user, "hero", f"Bright hero {i}")
        rival.tags.add(contrast)
        a, b = sorted([favorite.pk, rival.pk])
        ArenaBallot.objects.create(user=user, design_a=a, design_b=b, winner=favorite.pk)

    def context():
        return data(http, "get_design_context", task="hero", kind="hero")

    SavedDesign.objects.create(user=user, design=favorite)
    SavedDesign.objects.create(user=user, design=reference(user, "footer", "Dark footer"))
    narrow = context()
    assert narrow["confidence"] == "limited"
    assert narrow["evidence"]["distinct_positive_designs"] == 1
    positive, losses = narrow["tag_signals"]
    assert positive["positive_example_ids"] == [str(favorite.pk)]
    assert losses["distinct_designs"] == 5
    assert losses["distinct_positive_designs"] == 0
    assert losses["positive_example_ids"] == []

    for i in range(2):
        second = reference(user, "hero", f"Dark hero {i}")
        second.tags.add(trait)
        SavedDesign.objects.create(user=user, design=second)
    broad = context()
    assert broad["confidence"] == "tentative"
    assert broad["evidence"]["distinct_positive_designs"] == 3
    signal = broad["tag_signals"][0]
    assert signal["distinct_positive_designs"] == 3
    assert len(set(signal["positive_example_ids"])) == 2
    second.published = False
    second.save()
    assert context()["confidence"] == "limited"
    assert str(second.pk) not in context()["tag_signals"][0]["positive_example_ids"]


def test_pin_review_handoff(http, user, client, design, django_user_model):
    from urllib.parse import urlsplit

    from django.urls import reverse

    from apps.catalogue.briefs import brief_version, image_hash
    from apps.catalogue.models import ProjectBrief, SavedDesign

    brief = ProjectBrief.objects.create(owner=user, project="demo", share_mcp=True)
    pin = SavedDesign.objects.create(user=user, design=design)
    brief.pins.add(pin)
    note = brief.pinnote_set.create(
        pin=pin,
        observation="Private prose",
        feedback="change:spacing",
        region="top-left",
        image_hash=image_hash(design),
    )
    current = {
        "design_id": str(design.pk),
        "choice": "Use gutters",
        "reason": "Whitespace",
        "basis": "project_pin",
        "reference_inspection": "full_screenshot",
        "reference_version": data(http, "get_design", design_id=str(design.pk))[
            "reference_version"
        ],
    }
    scope = dict(project="demo", brief_version=brief_version(brief))

    def review(*entries, **kwargs):
        return data(
            http, "review_design_decisions", task="pricing", decisions=list(entries), **kwargs
        )

    assert not review(current)["owner_review"]
    result = review(
        current,
        dict(current, basis="style"),
        dict(current, choice="Inset title"),
        dict(current, reference_version=None),
        dict(current, reference_inspection="thumbnail"),
        dict(current, reference_version="0" * 64),
        **scope,
    )
    assert "Private prose" not in str(result) and "spacing" not in str(result)
    (group,) = result["owner_review"]
    assert group["decisions"] == [1, 3]
    assert group["missing_preview_checks"] == [1, 3]
    assert not group["preview_follow_up"]

    error = dict(width=390, state="error")
    focus = dict(width=390, state="focus")
    issue = dict(error, outcome="issue", observation="Covered button")
    ok = dict(issue, outcome="ok")
    compared = review(
        dict(current, previews=[ok, issue, issue]),
        dict(current, basis="style", previews=[issue]),
        dict(current, previous_previews=[ok], previews=[dict(ok, **focus)]),
        dict(current, reference_inspection="thumbnail", previews=[issue]),
        preview_targets=[error, focus],
        **scope,
    )
    (handoff,) = compared["owner_review"]
    assert handoff["missing_preview_checks"] == []
    assert handoff["preview_follow_up"] == [
        dict(decision=1, **error, action="issue"),
        dict(decision=3, **error, action="recheck"),
        dict(decision=1, **focus, action="check"),
    ]
    assert len(compared["reported_issues"]) == 4
    assert "Covered button" not in str(handoff)
    assert "keep or change" in group["question"]
    url = urlsplit(group["owner_note_url"])
    assert not url.query and not url.fragment
    assert url.path == reverse("pin_note", args=[brief.pk, pin.pk])
    assert client.get(url.path).status_code == 302
    client.force_login(django_user_model.objects.create_user(username="other"))
    assert client.get(url.path).status_code == 404
    client.force_login(user)
    assert "Private prose" in client.get(url.path).text
    assert (
        client.post(
            url.path,
            dict(
                version=1,
                asset=image_hash(design),
                region="top-left",
                observation=note.observation,
                feedback="change:spacing",
                share_mcp="on",
            ),
        ).status_code
        == 302
    )
    assert not review(current, **scope)["available"]
    brief.refresh_from_db()
    scope["brief_version"] = brief_version(brief)
    shared = review(current, **scope)
    assert "Private prose" not in str(shared)
    question = shared["owner_review"][0]["question"]
    assert "spacing" in question and "top-left" in question
    note.refresh_from_db()
    note.feedback = "keep:layout"
    note.region = "whole"
    note.save()
    assert "preserve" in review(current, **scope)["owner_review"][0]["question"]
    design.screenshot = "new.png"
    design.save()
    assert not review(current, **scope)["owner_review"]
    pin.delete()
    assert client.get(url.path).status_code == 404


def test_recovery_entry_is_a_separate_search(http, design):
    from apps.catalogue.models import CaptureReceipt, Site

    design.site = Site.objects.create(name="Example", url="https://example.com/")
    design.kind = "auth_form"
    design.title = "Login with forgot password link"
    design.save()
    CaptureReceipt.objects.create(
        design=design,
        key="internal-01",
        state="default",
        platform="desktop_web",
        rights_basis="owned",
        digest="private",
        screenshot_digest="private",
    )
    for tool in ("search_designs", "search_page_sections"):
        miss = data(http, tool, q="desktop forgot password")
        assert miss["total"] == 0 and not miss["items"]
        entry = data(http, tool, q=miss["adjacent_search"]["q"])
        assert "adjacent_search" not in entry
        assert [x["id"] for x in entry["items"]] == [str(design.pk)]
    assert data(http, "search_product_screens", q="recover password")["total"] == 0
    for task, flagged in (("password recovery", [1]), ("sign in with password recovery", [])):
        result = screen_review(http, design, task, dict(state="default"))
        assert result["needs_citation_review"] == flagged


def test_compare_preview_iterations(http, design):
    entry = dict(design_id=str(design.pk), basis="style", choice="CTA", reason="Emphasis")
    ok = dict(width=390, state="error", outcome="ok", observation="Button visible")
    issue = dict(ok, outcome="issue", observation="Button overlaps error")
    prior = [ok, issue, ok, dict(ok, state="focus"), dict(ok, width=1280)]
    decisions = [
        dict(
            entry,
            previous_previews=prior,
            previews=[
                ok,
                dict(issue, state="focus"),
                dict(ok, state="focus"),
                dict(ok, width=1279),
            ],
        ),
        dict(entry, previous_previews=[issue]),
        dict(entry, previews=[dict(ok, width=1280)]),
    ]
    args = dict(
        task="landing", decisions=decisions, preview_targets=[dict(width=390, state="error")]
    )
    result = data(http, "review_design_decisions", **args)
    assert result["preview_changes"] == [
        dict(decision=1, width=390, state="error", previous="issue", current="ok"),
        dict(decision=1, width=390, state="focus", previous="ok", current="issue"),
        dict(decision=1, width=1280, state="error", previous="ok", current="not_rechecked"),
        dict(decision=2, width=390, state="error", previous="issue", current="not_rechecked"),
    ]
    assert result["missing_preview_checks"] == [2]
    assert result["reported_issues"] == [dict(decision=1, preview=2)]
    assert [item["decision"] for item in result["unchecked_targets"]] == [2, 3]
    assert "preview_changes" not in data(http, "review_design_decisions", project="absent", **args)
    for invalid in ([], [ok] * 9, [dict(ok, url="private")]):
        decisions[0]["previous_previews"] = invalid
        assert call(http, "review_design_decisions", **args)["isError"]


def test_capture_state_pin_and_task_review(http, user, design):
    from apps.catalogue.models import CaptureReceipt, ProjectBrief, SavedDesign, Site

    brief = ProjectBrief.objects.create(owner=user, project="demo", share_mcp=True)
    design.kind = "dashboard"
    design.title = "Default state dashboard"
    design.site = Site.objects.create(name="Example", url="https://example.org/")
    design.save()
    CaptureReceipt.objects.create(
        design=design,
        key="internal-capture-key",
        state="empty",
        platform="desktop_web" if design.viewport_width >= 768 else "mobile_web",
        rights_basis="owned",
        digest="a" * 64,
        screenshot_digest="b" * 64,
    )
    brief.pins.add(SavedDesign.objects.create(user=user, design=design))
    decision = dict(design_id=str(design.pk), choice="Layout", reason="Inspect state")
    for task, supported in [("default state dashboard", False), ("empty state dashboard", True)]:
        context = data(http, "get_design_context", task=task, project="demo")
        (pin,) = context["references"]
        assert pin["task_metadata_match"] is supported
        review = data(
            http,
            "review_design_decisions",
            task=task,
            project="demo",
            brief_version=context["brief_version"],
            decisions=[dict(decision, basis="task"), dict(decision, basis="project_pin")],
        )
        assert review["needs_citation_review"] == ([] if supported else [1])
        assert review["decisions"][1]["citation"] == "current_project_pin"
        assert "internal-capture-key" not in str((context, review))


def test_password_recovery_is_not_a_login_method(http, design):
    from apps.catalogue.models import CaptureReceipt, Site

    design.site = Site.objects.create(name="Password", url="https://example.com/")
    design.kind = "auth_form"
    design.title = "Login with password recovery"
    design.save()
    CaptureReceipt.objects.create(
        design=design,
        key="entry-01",
        state="default",
        platform="desktop_web",
        rights_basis="owned",
        digest="private",
        screenshot_digest="private",
    )
    task = "Sign in with password"
    for title, expected in (("Login with password recovery", 0), ("Password login", 1)):
        design.title = title
        design.save()
        for tool in ("search_product_screens", "search_designs", "search_page_sections"):
            assert data(http, tool, q=task)["total"] == expected
        review = screen_review(http, design, task, {"state": "default"})
        assert review["needs_citation_review"] == ([] if expected else [1])


def test_preview_colors_measure_only_the_returned_jpeg(http, design):
    from base64 import b64decode
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    output = BytesIO()
    Image.new("RGB", (192, 96), "red").save(output, "PNG")
    design.thumbnail.save("solid.png", ContentFile(output.getvalue()))
    result = call(http, "get_design_preview", design_id=str(design.pk))
    with Image.open(BytesIO(b64decode(result["content"][1]["data"]))) as jpeg:
        color = "#" + bytes(jpeg.getpixel((0, 0))).hex()
    assert result["structuredContent"]["approximate_palette"] == [{"hex": color, "percent": 100}]
    assert color in result["content"][0]["text"]


def test_thumbnail_palette_bounds_and_orders_distinct_shades():
    from io import BytesIO

    from PIL import Image

    from apps.hosted_mcp.previews import thumbnail_palette

    image = Image.new("RGB", (128, 64), "white")
    for index, color in enumerate(("red", "green", "blue", "black", "yellow", "purple")):
        image.paste(color, (16 * index, 0, 16 * (index + 1), 64))
    output = BytesIO()
    image.save(output, "JPEG", quality=82)
    colors = thumbnail_palette(output.getvalue())
    assert len(colors) == len({row["hex"] for row in colors}) == 5
    shares = [row["percent"] for row in colors]
    assert shares == sorted(shares, reverse=True)
    assert shares == pytest.approx([25, 12.5, 12.5, 12.5, 12.5], abs=2)


def test_shortlist_versions_guard_full_detail(http, design, user):
    from apps.catalogue.models import Site
    from apps.catalogue.tests.test_retrieval import reference

    design.site = Site.objects.create(name="Example", url="https://example.com/")
    design.kind = "auth_form"
    design.title = "Member login"
    design.save()
    other = reference(user, "pricing_page", "Plans")
    other.site = design.site
    other.save()

    item = data(http, "search_designs", q="sign in")["items"][0]
    version = item["reference_version"]
    listed = data(http, "list_designs", kind="auth_form")["items"][0]
    assert listed["reference_version"] == version
    args = {"design_id": item["id"], "reference_version": version}
    detail = data(http, "get_design", **args)
    assert detail["reference_version"] == version
    related = detail["related_designs"][0]
    assert related["id"] == str(other.pk)
    assert (
        related["reference_version"]
        == data(http, "get_design", design_id=str(other.pk))["reference_version"]
    )

    design.title = "Changed sign in"
    design.save()
    with patch.object(design.screenshot.storage, "url") as sign:
        for stale in (version, "bad"):
            rejected = call(http, "get_design", design_id=item["id"], reference_version=stale)
            assert rejected["isError"] and "Changed sign in" not in str(rejected)
        sign.assert_not_called()
    fresh = data(http, "search_designs", q="sign in")["items"][0]
    assert fresh["reference_version"] != version
    assert (
        data(http, "get_design", design_id=item["id"])["reference_version"]
        == fresh["reference_version"]
    )


def test_period_hint_only_on_whole_page_miss(http, design):
    design.kind = "pricing_page"
    design.title = "Plans with billing switch"
    design.save()
    query = "monthly vs yearly pricing"
    assert "adjacent_search" not in data(http, "search_page_sections", q=query)
    miss = data(http, "search_designs", q=query)
    assert miss["total"] == 0 and not miss["items"]
    entry = data(http, "search_designs", q=miss["adjacent_search"]["q"])
    assert [x["id"] for x in entry["items"]] == [str(design.pk)]


def test_search_basis_separates_description_from_task_evidence(http, client, key, design, user):
    from apps.catalogue.tests.test_retrieval import reference

    design.kind = Design.Kind.PRICING
    design.title = "Plans"
    design.description = "Minimal pricing"
    design.tags.clear()
    design.save()
    direct = reference(user, "pricing_page", "Minimal plans")
    q = "minimal pricing"
    result = data(http, "search_designs", q=q)
    assert result == client.get("/api/v1/designs", {"q": q}, HTTP_X_API_KEY=key).json()
    assert [(x["id"], x["match_basis"]) for x in result["items"]] == [
        (str(direct.pk), "task_metadata"),
        (str(design.pk), "description"),
    ]
    assert [x["id"] for x in data(http, "get_design_context", task=q)["references"]] == [
        str(direct.pk)
    ]
    assert all("match_basis" not in x for x in data(http, "list_designs")["items"])
    detail = data(http, "get_design", design_id=str(direct.pk))
    assert "match_basis" not in detail
    assert all("match_basis" not in x for x in detail["related_designs"])


def test_search_basis_separates_keyword_hits_and_neighbors(http, design, user):
    from apps.catalogue.tests.test_retrieval import reference

    similar = reference(user, "landing_page", "Soft gradients")
    with (
        patch("apps.catalogue.services.embed", return_value=[1.0] + [0.0] * 767),
        patch(
            "apps.catalogue.services.search_vectors",
            return_value=[(similar.pk, 0.9), (design.pk, 0.88)],
        ),
    ):
        result = data(http, "search_designs", q="warm")
    assert result["search_mode"] == "semantic"
    assert [(x["id"], x["match_basis"]) for x in result["items"]] == [
        (str(design.pk), "keyword"),
        (str(similar.pk), "similarity"),
    ]
    with patch("apps.catalogue.services.embed", side_effect=RuntimeError):
        fallback = data(http, "search_designs", q="warm")
    assert fallback["search_mode"] == "text"
    assert [x["match_basis"] for x in fallback["items"]] == ["keyword"]


def test_screenshot_slice_shows_only_requested_rows(http, design):
    from base64 import b64decode
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    image = Image.new("RGBA", (1000, 1700), "blue")
    image.paste((255, 0, 0, 0), (0, 1000, 500, 1700))
    image.paste("black", (500, 1000, 1000, 1700))
    meta = Image.Exif()
    meta[270] = "remove-location"
    output = BytesIO()
    image.save(output, "PNG", exif=meta)
    design.screenshot.save("sensitive.png", ContentFile(output.getvalue()))
    args = dict(design_id=str(design.pk))
    version = data(http, "get_design", **args)["reference_version"]
    tool = "get_design_preview"
    with patch("apps.hosted_mcp.previews.encode_slice") as encode:
        assert call(http, tool, screenshot_slice=1, **args)["isError"]
        assert call(http, tool, screenshot_slice=1, reference_version="0" * 64, **args)["isError"]
        encode.assert_not_called()
    args["reference_version"] = version
    for invalid in (0, 3, 65):
        assert call(http, tool, screenshot_slice=invalid, **args)["isError"]
    first = data(http, tool, screenshot_slice=1, **args)
    assert first["approximate_palette"] == [{"hex": "#0000fe", "percent": 100}]
    result = call(http, tool, screenshot_slice=2, **args)
    info = result["structuredContent"]
    assert info["source"] == "screenshot_slice" and info["reference_version"] == version
    assert info["screenshot_slice"] == info["slice_count"] == 2
    assert (info["top"], info["bottom"], info["screenshot_height"]) == (1000, 1700, 1700)
    text, block = result["content"]
    assert "2/2" in text["text"] and "sensitive.png" not in str(result)
    with Image.open(BytesIO(b64decode(block["data"]))) as decoded:
        assert not decoded.getexif() and decoded.size == (768, 538)
        assert decoded.getpixel((20, 20)) == (255, 255, 255)
        assert decoded.getpixel((700, 20)) == (0, 0, 0)
    entry = dict(
        **args,
        basis="style",
        choice="FAQ",
        reason="Spacing",
        reference_inspection="screenshot_slice",
    )
    receipt = data(http, "review_design_decisions", task="pricing", decisions=[entry])
    assert receipt["needs_reference_inspection"] == [1]


def test_slice_rejects_unavailable_or_changed_capture(http, design):
    from django.core.files.base import ContentFile

    design.screenshot.save("secret.png", ContentFile(b"bad"))
    args = dict(design_id=str(design.pk))
    args.update(
        reference_version=data(http, "get_design", **args)["reference_version"], screenshot_slice=1
    )
    result = call(http, "get_design_preview", **args)
    assert result["isError"] and "secret.png" not in str(result)

    def withdraw(field, index):
        Design.objects.filter(pk=design.pk).update(published=False)
        return ((10, 10), "discarded-image", []), {}

    with patch("apps.hosted_mcp.previews.encode_slice", side_effect=withdraw) as encode:
        for _ in range(2):
            result = call(http, "get_design_preview", **args)
            assert result["isError"] and "discarded-image" not in str(result)
        encode.assert_called_once()


def test_screenshot_slice_limits_before_crop_and_releases_slot():
    from io import BytesIO
    from unittest.mock import Mock

    from PIL import Image

    from apps.hosted_mcp.previews import SLICE_BYTE_LIMIT, SLICE_SLOT, encode_slice

    field = Mock()
    field.open.side_effect = lambda _: BytesIO(b"x" * (SLICE_BYTE_LIMIT + 1))
    with pytest.raises(ValueError):
        encode_slice(field, 1)
    with SLICE_SLOT, pytest.raises(ValueError):
        encode_slice(field, 1)
    field.open.assert_called_once()
    for dimensions in ((4000, 3001), (4097, 1), (1, 50000)):
        output = BytesIO()
        Image.new("L", dimensions).save(output, "PNG")
        field.open.side_effect = None
        field.open.return_value = BytesIO(output.getvalue())
        with patch.object(Image.Image, "crop") as crop, pytest.raises(ValueError):
            encode_slice(field, 1)
        crop.assert_not_called()
    assert SLICE_SLOT.acquire(blocking=False)
    SLICE_SLOT.release()


@pytest.fixture
def pair(design, user):
    from apps.catalogue.services import reference_version

    other = Design.objects.create(
        title="Pricing",
        kind="pricing_page",
        source_url="https://example.org",
        fingerprint="b" * 64,
        submitted_by=user,
        viewport_width=390,
        capture_status="ready",
        screenshot="other.jpg",
        thumbnail="other-thumb.jpg",
    )
    other.tags.add(design.tags.get(), Tag.objects.create(name="dark"))
    return [
        {"design_id": str(d.pk), "reference_version": reference_version(d)} for d in (other, design)
    ]


def test_compare_versioned_previews(http, pair):
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    for item, color in zip(pair, ("black", "white"), strict=True):
        output = BytesIO()
        Image.new("RGB", (20, 10), color).save(output, "PNG")
        row = Design.objects.get(pk=item["design_id"])
        row.thumbnail.save("private-path.png", ContentFile(output.getvalue()))
    result = call(http, "compare_design_previews", references=pair, task="minimal landing page")
    assert [b["type"] for b in result["content"]] == ["text", "image", "text", "image"]
    assert "private-path" not in str(result)
    comparison = result["structuredContent"]
    assert comparison["shared_tags"] == ["minimal"]
    assert not comparison["same_kind"] and not comparison["same_viewport_group"]
    a, b = comparison["references"]
    for index, row in enumerate((a, b)):
        assert pair[index].items() <= row.items()
        assert row["source"] == "thumbnail"
        assert row["design_id"] in result["content"][index * 2]["text"]
    assert not a["task_metadata_match"] and b["task_metadata_match"]
    assert a["only_here_tags"] == ["dark"] and b["only_here_tags"] == []
    assert a["approximate_palette"][0]["hex"] == "#000000"
    assert b["approximate_palette"][0]["hex"] == "#ffffff"


def test_invalid_pair_never_reads_storage(http, pair, user, design):
    user.is_superuser = True
    user.save()
    with patch("apps.hosted_mcp.previews.encode_thumbnail") as encode:
        first, second = pair
        for items in (
            [first],
            [first, first],
            pair + [first],
            [first, {**second, "reference_version": "0" * 64}],
            [first, {**second, "design_id": str(uuid4())}],
            [first, {**second, "url": "https://example.com"}],
        ):
            assert call(http, "compare_design_previews", references=items, task="pricing")[
                "isError"
            ]
        design.published = False
        design.save()
        assert call(http, "compare_design_previews", references=pair, task="pricing")["isError"]
        encode.assert_not_called()


def test_pair_discards_both_images_on_change(http, pair):
    def replace_first(field):
        if field.name == "thumb.jpg":
            Design.objects.filter(pk=pair[0]["design_id"]).update(thumbnail="changed.png")
        return (10, 10), "discarded-image", [{"hex": "#abcdef", "percent": 100}]

    with patch("apps.hosted_mcp.previews.encode_thumbnail", side_effect=replace_first) as encode:
        result = call(http, "compare_design_previews", references=pair, task="pricing")
        assert encode.call_count == 2
        assert (
            result["isError"]
            and "discarded-image" not in str(result)
            and "#abcdef" not in str(result)
        )


def test_comparison_storage_error_does_not_leak_first_image(http, pair):
    first = (10, 10), "discarded-image", [{"hex": "#abcdef", "percent": 100}]
    with patch(
        "apps.hosted_mcp.previews.encode_thumbnail", side_effect=[first, OSError("private-path")]
    ):
        result = call(http, "compare_design_previews", references=pair, task="pricing")
        assert result["isError"]
        assert not any(
            token in str(result) for token in ("discarded-image", "private-path", "#abcdef")
        )


def test_preview_plan_groups_exact_targets_across_choices(http, design):
    entry = dict(design_id=str(design.pk), basis="style", choice="CTA", reason="Emphasis")
    narrow = dict(width=390, state="error")
    wide = dict(width=1440, state="error")
    focus = dict(width=390, state="focus")
    ok = dict(**narrow, outcome="ok", observation="Visible")
    issue = dict(ok, outcome="issue", observation="Overlap")
    decisions = [
        dict(entry, previews=[dict(issue, **wide), dict(issue, **wide), ok]),
        dict(entry, previous_previews=[ok], previews=[issue, ok]),
        dict(entry, previous_previews=[ok, issue]),
        dict(entry, previous_previews=[ok], previews=[dict(ok, width=391)]),
        dict(entry, preview_check="Checked manually"),
    ]
    args = dict(task="landing", decisions=decisions, preview_targets=[focus, narrow, narrow])
    tool = "review_design_decisions"
    result = data(http, tool, **args)
    assert result["preview_plan"] == [
        dict(**narrow, possible_regression=[2], recheck_prior_issue=[3], recheck=[4], check=[5]),
        dict(**wide, issue=[1]),
        dict(**focus, check=[1, 2, 3, 4, 5]),
    ]
    assert "preview_plan" not in data(http, tool, project="absent", **args)
    assert data(http, tool, task="landing", decisions=[entry])["preview_plan"] == []
    clean = dict(entry, previous_previews=[issue], previews=[ok])
    assert data(http, tool, task="landing", decisions=[clean])["preview_plan"] == []


def test_screenshot_regions_follow_public_pin_coordinates(http, design):
    from base64 import b64decode
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    from apps.catalogue.briefs import REGIONS

    image = Image.new("RGB", (302, 605))
    boxes = []
    for index in range(9):
        row, col = divmod(index, 3)
        box = (col * 302 // 3, row * 605 // 3, (col + 1) * 302 // 3, (row + 1) * 605 // 3)
        shade = 25 * index
        image.paste((shade,) * 3, box)
        boxes.append(box)
    output = BytesIO()
    image.save(output, "PNG")
    design.screenshot.save("grid.png", ContentFile(output.getvalue()))
    args = {"design_id": str(design.pk)}
    version = data(http, "get_design", **args)["reference_version"]
    tool = "get_design_preview"
    with patch("apps.hosted_mcp.previews.encode_slice") as encode:
        assert call(http, tool, screenshot_region="top-left", **args)["isError"]
        args["reference_version"] = version
        for invalid in ("whole", "top", "center-left", "../capture"):
            assert call(http, tool, screenshot_region=invalid, **args)["isError"]
        assert call(http, tool, screenshot_region="top-left", screenshot_slice=1, **args)["isError"]
        stale = {**args, "reference_version": "0" * 64}
        assert call(http, tool, screenshot_region="top-left", **stale)["isError"]
        encode.assert_not_called()
    for i, (key, _) in enumerate(REGIONS[1:]):
        result = call(http, tool, screenshot_region=key, **args)
        info = result["structuredContent"]
        assert info["source"] == "screenshot_region" and info["screenshot_region"] == key
        assert info["reference_version"] == version
        assert "slice_count" not in info and "grid.png" not in str(result)
        assert tuple(info[k] for k in ("left", "top", "right", "bottom")) == boxes[i]
        text, block = result["content"]
        assert key in text["text"]
        with Image.open(BytesIO(b64decode(block["data"]))) as decoded:
            assert decoded.size == image.crop(boxes[i]).size
            assert decoded.getcolors() == [(decoded.width * decoded.height, (25 * i,) * 3)]
    choice = dict(
        **args,
        basis="style",
        choice="Nav",
        reason="Spacing",
        reference_inspection="screenshot_region",
    )
    receipt = data(http, "review_design_decisions", task="pricing", decisions=[choice])
    assert receipt["needs_reference_inspection"] == [1]


def test_shared_capture_note_receipts_never_claim_public_evidence(
    http, design, user, django_user_model
):
    from apps.catalogue.briefs import project_context
    from apps.catalogue.models import PrivateCapture, ProjectBrief

    brief = ProjectBrief.objects.create(owner=user, project="atlas", share_mcp=True)
    other = ProjectBrief.objects.create(owner=user, project="other", share_mcp=True)
    note = PrivateCapture.objects.create(
        brief=brief,
        preview=b"private-image",
        region="bottom-center",
        observation="private-observation",
        feedback="change:spacing",
        share_mcp=True,
    )
    tool = "review_design_decisions"

    def context(key="atlas"):
        result = data(http, "get_design_context", task="pricing", project=key)
        return {"project": key, "brief_version": result["brief_version"]}, result["capture_notes"]

    project, notes = context()
    assert len(notes) == 1
    handle = notes[0]["note_version"]
    assert handle and str(note.pk) not in str(notes)
    assert context()[1][0]["note_version"] == handle
    assert context(other.project)[1] == []
    entry = dict(basis="capture_note", note_version=handle, choice="Space", reason="Rhythm")
    args = dict(task="pricing", decisions=[entry])
    assert call(http, tool, **args)["isError"]
    assert call(http, tool, **args, **project, platform="mobile")["isError"]
    for extra in (
        {"reference_inspection": "full_screenshot"},
        {"design_id": str(design.pk)},
        {"basis": "task"},
        {"note_version": "1"},
    ):
        assert call(http, tool, **project, task="pricing", decisions=[entry | extra])["isError"]
    result = data(http, tool, **args, **project, preview_targets=[dict(width=375, state="empty")])
    assert not result["needs_citation_review"]
    assert not result["unversioned_citations"] and not result["needs_reference_inspection"]
    assert result["revisit_with_owner"] == [1]
    assert result["preview_plan"] == [{"width": 375, "state": "empty", "check": [1]}]
    assert not result["owner_review"]
    row = result["decisions"][0]
    assert row["citation"] == "current_capture_note"
    assert row["owner_feedback"] == {"feedback": "change:spacing", "region": "bottom-center"}
    assert "reference" not in row
    for private in (str(note.pk), "private-image", "private-observation", "/captures/"):
        assert private not in str(result)

    style = dict(basis="style", design_id=str(design.pk), choice="Layout", reason="Rhythm")
    mixed = data(http, tool, **project, task="pricing", decisions=[entry, style])
    assert mixed["needs_reference_inspection"] == mixed["unversioned_citations"] == [2]
    assert not mixed["needs_citation_review"]

    def rejected(scope):
        receipt = data(http, tool, **args, **scope)
        assert receipt["needs_citation_review"] == [1]
        assert receipt["decisions"][0]["citation"] == "capture_note_unavailable"
        assert not receipt["revisit_with_owner"] and "owner_feedback" not in receipt["decisions"][0]

    rejected(context(other.project)[0])
    stranger = django_user_model.objects.create_user(username="isolated")
    foreign = ProjectBrief.objects.create(owner=stranger, project="atlas", share_mcp=True)
    PrivateCapture.objects.create(
        brief=foreign,
        preview=b"foreign-image",
        region=note.region,
        observation=note.observation,
        feedback=note.feedback,
        share_mcp=True,
    )
    outside = project_context(stranger, "atlas", "pricing", "", "any", 6)
    foreign_handle = outside["capture_notes"][0]["note_version"]
    assert foreign_handle != handle
    assert not data(http, tool, **args, project="atlas", brief_version=outside["brief_version"])[
        "available"
    ]
    crossed = data(
        http, tool, **project, task="pricing", decisions=[entry | {"note_version": foreign_handle}]
    )
    assert crossed["needs_citation_review"] == [1] and not crossed["revisit_with_owner"]
    note.observation = "Edited"
    note.save()
    rejected(project)
    note.share_mcp = False
    note.save()
    assert not context()[1]
    rejected(project)
    brief.revision += 1
    brief.save()
    assert not data(http, tool, **args, **project)["available"]


def test_saved_search_is_local_and_distinguishes_collection_from_taste(
    http, user, design, django_user_model
):
    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import SavedDesign

    tool = "list_saved_designs"
    saved = SavedDesign.objects.create(user=user, design=design)
    stranger = django_user_model.objects.create_user(username="elsewhere")
    task = "continue with Google"

    def add(owner, title):
        row = Design.objects.create(
            title=title,
            kind="auth_form",
            fingerprint=uuid4().hex,
            source_url="https://example.net/",
            submitted_by=owner,
            capture_status="ready",
            screenshot="shot.jpg",
            thumbnail="thumb.jpg",
            description="Google registration",
        )
        return SavedDesign.objects.create(user=owner, design=row)

    add(stranger, "Google signup")
    login = add(user, "Google sign-in")
    for _ in range(13):
        add(user, "Email login")
    with patch("apps.catalogue.services.embed") as embed:
        assert data(http, tool)["pages"] == 2
        assert data(http, tool, task=task, kind="landing_page")["total"] == 0
        assert data(http, tool, task=task, platform="mobile")["total"] == 0
        assert data(http, tool, task="Google signup")["total"] == 0
        hits = data(http, tool, task=task)
        assert hits["total"] == 1
        assert hits["items"][0]["id"] == str(login.design_id)
        assert hits["items"][0]["counts_toward_taste"] is True
        login.taste_paused = True
        login.save()
        assert not data(http, tool, task=task)["items"][0]["counts_toward_taste"]
        design.bundle_version = uuid4()
        design.save()
        assert not data(http, tool, task="warm")["items"][0]["counts_toward_taste"]
        design.published = False
        design.save()
        assert not data(http, tool, task="warm")["total"]
        reset_taste(user)
        page = data(http, tool, task="email sign in", page=2)
        assert page["total"] == 13 and len(page["items"]) == 1
        assert not page["items"][0]["counts_toward_taste"]
        assert call(http, tool, task="   ")["isError"]
        assert call(http, tool, task="x" * 301)["isError"]
        embed.assert_not_called()
    assert SavedDesign.objects.filter(pk=saved.pk).exists()


def test_guide_citations_distinguish_editorial_changes_from_screenshot_drift(
    http, design, client, key
):
    tool = "review_design_decisions"
    pk = str(design.pk)

    def read():
        return data(http, "get_design", design_id=pk)

    assert read()["guide_version"] is None
    design.design_markdown = "## Typography\nUse 16px."
    design.save()
    detail = read()
    assert detail["guide_version"] and len(detail["guide_version"]) == 64
    assert client.get(f"/api/v1/designs/{pk}", HTTP_X_API_KEY=key).json() == detail
    assert "guide_version" not in data(http, "list_designs")["items"][0]
    choice = dict(
        design_id=pk,
        choice="Body size",
        basis="style",
        reason="Readability",
        guide_version=detail["guide_version"],
    )
    assert call(http, tool, task="landing", decisions=[choice])["isError"]
    choice.update(
        reference_version=detail["reference_version"], reference_inspection="full_screenshot"
    )

    def review():
        return data(http, tool, task="landing", decisions=[choice])

    assert not review()["needs_citation_review"]
    design.design_markdown = "## Typography\nRevised guidance"
    design.save()
    changed = read()
    assert changed["reference_version"] == detail["reference_version"]
    assert changed["guide_version"] != detail["guide_version"]
    stale = review()
    assert stale["decisions"][0]["citation"] == "guide_changed"
    assert stale["needs_citation_review"] == [1] and not stale["needs_reference_inspection"]
    assert changed["guide_version"] not in str(stale) and "Revised guidance" not in str(stale)
    choice["guide_version"] = changed["guide_version"]
    assert not review()["needs_citation_review"]
    design.design_markdown = ""
    design.save()
    assert review()["decisions"][0]["citation"] == "guide_changed"
    del choice["guide_version"]
    assert not review()["needs_citation_review"]


def test_design_tokens_are_bounded_versioned_guide_evidence(http, design):
    design.design_markdown = (
        """---
name: Sample
colors:
  surface: '#AbC456'
  ink: rgb(0, 9, 255)
  invalid: rgb(256,0,0)
  alias: '{colors.ink}'
typography:
  heading:
    fontFamily: '"Example Sans", sans-serif'
    fontSize: 24px
    fontWeight: 600
    letterSpacing: -0.5px
    lineHeight: 32px
    custom: PRIVATE_MARKER
  unsafe:
    fontFamily: url(PRIVATE_MARKER)
    fontSize: 24px
    fontWeight: 400
---
## Notes
"""
        + "PRIVATE_MARKER " * 8
    )
    design.save()
    args = {"design_id": str(design.pk)}
    detail = data(http, "get_design", **args)
    args.update({k: detail[k] for k in ("reference_version", "guide_version")})
    tokens = data(http, "get_design_tokens", **args)
    assert tokens["colors"] == {"surface": "#abc456", "ink": "#0009ff"}
    assert tokens["typography"] == {
        "heading": {
            "fontFamily": '"Example Sans", sans-serif',
            "fontSize": "24px",
            "fontWeight": 600,
            "letterSpacing": "-0.5px",
            "lineHeight": "32px",
        }
    }
    assert tokens["omitted"] == {"colors": 2, "typography": 1}
    assert "PRIVATE_MARKER" not in str(tokens)
    assert all(tokens[k] == v for k, v in args.items())
    assert call(http, "get_design_tokens", **dict(args, reference_version="0" * 64))["isError"]
    design.design_markdown += "edit"
    design.save()
    assert call(http, "get_design_tokens", **args)["isError"]
    del args["guide_version"]
    assert data(http, "get_design_tokens", **args)["guide_version"] != tokens["guide_version"]
    design.published = False
    design.save()
    assert call(http, "get_design_tokens", **args)["isError"]


@pytest.mark.parametrize(
    "guide", ["", "legacy", "---\nname: !!timestamp invalid\n---\n", "---\nx: &x [*x]\n---\n"]
)
def test_missing_or_unreadable_tokens_abstain(http, design, guide):
    design.design_markdown = guide
    design.save()
    tokens = data(http, "get_design_tokens", design_id=str(design.pk))
    assert tokens["status"] == ("unavailable" if guide else "missing")
    assert not tokens["colors"] and not tokens["typography"]


def test_receipt_contrast_checks_preserve_reports_and_retest_each_pair(http, design):
    tool = "review_design_decisions"
    entry = dict(design_id=str(design.pk), basis="style", choice="CTA", reason="Emphasis")
    narrow = dict(width=390, state="focus")
    ok = dict(**narrow, outcome="ok", observation="Label visible")
    pair = dict(element="Save", usage="text", foreground="#707972", background="#ffffff")
    low = dict(ok, contrast=pair)
    high = dict(ok, contrast=dict(pair, foreground="#000000"))
    large = dict(ok, contrast=dict(pair, usage="large_text"))
    different = dict(ok, contrast=dict(pair, foreground="#000000", element="Cancel"))
    decisions = [
        dict(entry, previews=[low, high], previous_previews=[high]),
        dict(entry, previews=[large, different], previous_previews=[low]),
        dict(entry, previews=[high], previous_previews=[low]),
        dict(entry, previews=[dict(high, outcome="issue")]),
    ]
    args = dict(task="landing", decisions=decisions)
    result = data(http, tool, **args)
    assert result["reported_issues"] == [dict(decision=4, preview=1)]
    assert result["decisions"][0]["previews"] == [low, high]
    assert result["preview_plan"] == [
        dict(**narrow, possible_regression=[1], issue=[4], recheck_prior_issue=[2])
    ]
    assert [c["current"] for c in result["preview_changes"]] == ["issue", "not_rechecked", "ok"]
    checks = result["contrast_checks"]
    assert len(checks) == 9
    current = [c for c in checks if c["source"] == "previews"]
    assert current[0] == dict(
        decision=1,
        preview=1,
        source="previews",
        ratio=4.4998,
        minimum=4.5,
        meets_minimum=False,
        try_foreground={"foreground": "#6f7871", "ratio": 4.5643},
    )
    assert current[1]["ratio"] == 21 and current[1]["meets_minimum"]
    assert current[2]["minimum"] == 3 and current[2]["meets_minimum"]
    assert "contrast_checks" not in data(http, tool, **args, project="absent")
    for bad in (
        {"foreground": "#fff"},
        {"background": "#00000000"},
        {"usage": "logo"},
        {"element": " "},
        {"minimum": 1},
        {"foreground": "red"},
    ):
        preview = dict(ok, contrast={**pair, **bad})
        assert call(http, tool, task="landing", decisions=[dict(entry, previews=[preview])])[
            "isError"
        ]


def test_context_suggests_only_scoped_versioned_comparisons(http, user, django_user_model):
    from io import BytesIO

    from django.core.files.base import ContentFile
    from PIL import Image

    from apps.catalogue.arena import reset_taste
    from apps.catalogue.models import SavedDesign
    from apps.catalogue.tests.test_retrieval import reference

    def context(**kwargs):
        return data(http, "get_design_context", task="hero", **kwargs)

    left = reference(user, "hero", "Dark hero")
    right = reference(user, "hero", "Another dark hero", source="second.example")
    trait = Tag.objects.create(name="dark")
    for item in (left, right):
        item.tags.add(trait)
        output = BytesIO()
        Image.new("RGB", (20, 10), "black").save(output, "PNG")
        item.thumbnail.save("hero.png", ContentFile(output.getvalue()))
    assert context(limit=1)["taste_check"] is None
    assert context()["taste_check"]["basis"] == "no_activity"
    assert context(platform="mobile")["taste_check"] is None
    assert "taste_check" not in context(project="unavailable")
    SavedDesign.objects.create(user=user, design=left)
    assert context()["taste_check"] is None
    save = SavedDesign.objects.create(user=user, design=right)
    result = context()
    check = result["taste_check"]
    assert check["basis"] == "positive_examples"
    assert check["tag"] == "dark"
    assert check["references"] == [
        {"design_id": item["id"], "reference_version": item["reference_version"]}
        for item in result["references"]
    ]
    comparison = call(http, "compare_design_previews", task="hero", references=check["references"])
    assert all(row["task_metadata_match"] for row in comparison["structuredContent"]["references"])
    owner = http.headers["Authorization"]
    stranger = django_user_model.objects.create_user(username="other-taste")
    http.headers["Authorization"] = f"Bearer {stranger.profile.rotate_api_key()}"
    assert context()["taste_check"]["basis"] == "no_activity"
    http.headers["Authorization"] = owner
    save.taste_paused = True
    save.save()
    assert context()["taste_check"] is None
    reset_taste(user)
    assert context()["taste_check"]["basis"] == "no_activity"
    right.viewport_width = 390
    right.save()
    assert context()["taste_check"] is None
    right.viewport_width = left.viewport_width
    right.published = False
    right.save()
    assert context()["taste_check"] is None


def test_mixed_taste_check_never_pairs_a_loss_only_example(http, user):
    from apps.catalogue.models import ArenaBallot, SavedDesign
    from apps.catalogue.tests.test_retrieval import reference

    first, second, losing, other = [
        reference(user, "hero", name) for name in ("One", "Two", "Three", "Four")
    ]
    trait = Tag.objects.create(name="warm")
    for item in (first, second, losing):
        item.tags.add(trait)
    a, b = sorted([losing.pk, other.pk])
    ArenaBallot.objects.create(user=user, design_a=a, design_b=b, winner=other.pk)
    SavedDesign.objects.create(user=user, design=first)
    assert data(http, "get_design_context", task="hero", limit=6)["taste_check"] is None
    SavedDesign.objects.create(user=user, design=second)
    check = data(http, "get_design_context", task="hero", limit=6)["taste_check"]
    assert check["pattern"] == "mixed"
    assert {row["design_id"] for row in check["references"]} == {str(first.pk), str(second.pk)}
    assert data(http, "get_design_context", task="pricing", limit=6)["taste_check"] is None


def test_testimonial_section_filter_and_citations(http, design, client):
    design.kind = Design.Kind.OTHER
    design.selector = "#reviews"
    design.save()
    design.tags.add(Tag.objects.create(name="testimonials"))
    query = "Find testimonial sections"
    sections = "search_page_sections"
    hits = data(http, sections, q=query)
    assert hits["total"] == 1
    item = hits["items"][0]
    assert item["kind"] == "other" and item["section"] == "Testimonials"
    assert data(http, sections, q="minimal", kind="testimonial") == hits
    assert data(http, sections, q="hero", kind="testimonial")["total"] == 0
    assert data(http, sections, q=query, kind="footer")["total"] == 0
    results = data(http, "search_designs", q=query)
    assert results["total"] == 1 and results["search_mode"] == "text"
    assert results["items"][0]["match_basis"] == "task_metadata"
    context = data(http, "get_design_context", task=query)
    assert [r["id"] for r in context["references"]] == [item["id"]]
    decision = dict(
        design_id=item["id"],
        reference_version=item["reference_version"],
        basis="task",
        choice="Quote",
        reason="Metadata",
        reference_inspection="metadata",
    )
    receipt = data(http, "review_design_decisions", task=query, decisions=[decision])
    assert receipt["decisions"][0]["citation"] == "metadata_match"
    url = "/flows/?view=sections&kind=testimonial"
    for accept in ("text/html", "text/markdown"):
        page = client.get(url, HTTP_ACCEPT=accept)
        assert page.status_code == 200 and design.title.encode() in page.content
    design.published = False
    design.save()
    assert data(http, sections, kind="testimonial")["total"] == 0
    assert design.title.encode() not in client.get(url).content
