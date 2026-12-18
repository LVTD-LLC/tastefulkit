import io
import json
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django_q.models import Schedule
from PIL import Image

from apps.catalogue.models import Design
from apps.catalogue.providers import EMBEDDING_MODEL
from apps.catalogue.tasks import index_design, process_design

pytestmark = pytest.mark.django_db
VECTOR = [1.0] + [0.0] * 767
GUIDE = """---
version: alpha
name: Warm editorial
colors:
  primary: "#222222"
  neutral: "#ffffff"
typography:
  body:
    fontFamily: Georgia
    fontSize: 16px
components:
  card:
    textColor: "{colors.primary}"
---
## Overview
Warm editorial reference with generous whitespace. Preserve the serif headings and quiet palette.
## Layout
Use a single readable column on mobile. Spacing values are inferred from the supplied screenshot.
"""


def image_file(width=320, height=240):
    content = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(content, "PNG")
    return SimpleUploadedFile("reference.png", content.getvalue(), content_type="image/png")


@pytest.fixture
def admin_key(user):
    user.is_superuser = True
    user.is_staff = True
    user.save()
    return user.profile.rotate_api_key()


def bundle(**changes):
    payload = {
        "title": "Warm editorial reference",
        "source_url": "https://example.com/",
        "description": "A warm editorial design with serif typography and whitespace.",
        "tags": ["Warm", "minimal"],
        "viewport_width": 320,
        "captured_at": "2026-09-16T12:00:00Z",
        "embedding_model": EMBEDDING_MODEL,
        "embedding": VECTOR,
    }
    payload.update(changes)
    return {
        "payload": json.dumps(payload),
        "screenshot": image_file(),
        "thumbnail": image_file(),
        "design_md": SimpleUploadedFile("DESIGN.md", GUIDE.encode(), content_type="text/markdown"),
    }


def submit(client, key, files=None):
    with patch("apps.catalogue.ingestion.public_url", return_value="https://example.com/"):
        return client.post("/api/v1/designs", files or bundle(), HTTP_AUTHORIZATION=f"Bearer {key}")


def test_complete_admin_submission_is_ready_and_preserves_bytes(
    client, user, admin_key, qdrant_store
):
    files = bundle()
    shot = files["screenshot"].read()
    files["screenshot"].seek(0)
    with patch("apps.catalogue.providers.cloudflare_request") as provider:
        first = submit(client, admin_key, files)
        assert first.status_code == 201, first.content
        again = submit(client, admin_key)
        assert again.status_code == 200
        provider.assert_not_called()
    assert first.json()["id"] == again.json()["id"]
    design = Design.objects.get()
    assert design.capture_status == "ready" and design.published
    assert design.design_markdown == GUIDE
    assert design.screenshot.read() == shot
    assert design.embedding == []
    assert (
        qdrant_store.retrieve("test-designs", ids=[str(design.pk)], with_vectors=True)[0].vector
        == VECTOR
    )
    assert not Schedule.objects.exists()
    assert set(design.tags.values_list("name", flat=True)) == {"warm", "minimal"}
    assert (
        client.get(f"/api/v1/designs/{design.pk}", HTTP_X_API_KEY=admin_key).json()[
            "design_markdown"
        ]
        == GUIDE
    )
    assert (
        "design_markdown"
        not in client.get("/api/v1/designs", HTTP_X_API_KEY=admin_key).json()["items"][0]
    )


def test_submission_auth_boundaries(client, user, qdrant_store):
    key = user.profile.rotate_api_key()
    assert submit(client, "invalid").status_code == 401
    assert submit(client, key).status_code == 401
    user.is_staff = True
    user.save()
    assert submit(client, key).status_code == 401
    user.is_superuser = True
    user.is_active = False
    user.save()
    assert submit(client, key).status_code == 401
    assert not Design.objects.exists()


@pytest.mark.parametrize("field", ["screenshot", "thumbnail", "design_md"])
def test_missing_artifacts_rejected_before_creation(client, admin_key, field):
    files = bundle()
    files.pop(field)
    assert submit(client, admin_key, files).status_code == 422
    assert not Design.objects.exists()


@pytest.mark.parametrize(
    "changes",
    [
        {"embedding": [0.0] * 768},
        {"embedding": [1.0] * 3},
        {"embedding": [float("nan")] * 768},
        {"embedding_model": "wrong-model"},
        {"captured_at": "2026-09-16T12:00:00"},
        {"published": True},
    ],
)
def test_invalid_payload_rejected(client, admin_key, changes):
    assert submit(client, admin_key, bundle(**changes)).status_code == 422
    assert not Design.objects.exists()


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# No tokens",
        GUIDE.replace("colors.primary", "colors.missing"),
        GUIDE.replace("name: Warm editorial", "name: Warm\nname: Duplicate"),
        GUIDE.replace('primary: "#222222"', 'primary: "{colors.primary}"'),
        GUIDE.replace("name: Warm editorial", "name: &name Warm\ndescription: *name"),
        GUIDE.replace(
            "fontSize: 16px", "fontSize: 16px\n    invalid: !!python/object/apply:os.system []"
        ),
    ],
)
def test_invalid_markdown_rejected(client, admin_key, text):
    files = bundle()
    files["design_md"] = SimpleUploadedFile("DESIGN.md", text.encode())
    assert submit(client, admin_key, files).status_code == 422
    assert not Design.objects.exists()


@pytest.mark.parametrize("field", ["screenshot", "thumbnail"])
def test_fake_images_are_not_accepted(client, admin_key, field):
    files = bundle()
    files[field] = SimpleUploadedFile(
        "photo.png", b"<svg onload='alert(1)'></svg>", content_type="image/png"
    )
    assert submit(client, admin_key, files).status_code == 422
    assert not Design.objects.exists()


def test_index_failure_rolls_back_database_and_files(
    client, admin_key, qdrant_store, tmp_path, settings
):
    settings.MEDIA_ROOT = tmp_path
    with patch("apps.catalogue.ingestion.upsert_vector", side_effect=TimeoutError):
        result = submit(client, admin_key)
    assert result.status_code == 503
    assert not Design.objects.exists()
    assert not list(tmp_path.rglob("*.png"))
    assert not Schedule.objects.exists()


def test_replace_is_explicit_and_preserves_identity_and_visibility(client, admin_key, qdrant_store):
    first = submit(client, admin_key)
    design = Design.objects.get()
    original_shot = design.screenshot.name
    design.review_summary = "Reviewed opening layout"
    design.published = False
    design.save()
    assert (
        submit(client, admin_key, bundle(title="Replacement title")).json()["title"] == design.title
    )
    updated = submit(client, admin_key, bundle(title="Replacement title", replace_existing=True))
    assert updated.status_code == 200 and updated.json()["id"] == first.json()["id"]
    design.refresh_from_db()
    assert design.title == "Replacement title" and not design.published
    assert design.review_summary == ""
    assert design.bundle_version is not None
    version = design.bundle_version
    assert submit(client, admin_key).status_code == 200
    design.refresh_from_db()
    assert design.bundle_version == version
    assert design.screenshot.name != original_shot
    assert Design.objects.count() == 1


def test_failed_replacement_restores_old_content_and_vector(client, admin_key, qdrant_store):
    submit(client, admin_key)
    design = Design.objects.get()
    from apps.catalogue.vector_store import upsert_vector

    def write_then_timeout(pk, vector):
        upsert_vector(pk, vector)
        raise TimeoutError

    with patch("apps.catalogue.ingestion.upsert_vector", side_effect=write_then_timeout):
        result = submit(
            client,
            admin_key,
            bundle(
                title="Replacement title", replace_existing=True, embedding=[0.0, 1.0] + [0.0] * 766
            ),
        )
    assert result.status_code == 503
    previous_title = design.title
    previous_shot = design.screenshot.name
    design.refresh_from_db()
    assert design.bundle_version is None
    assert design.title == previous_title and design.screenshot.name == previous_shot
    assert (
        qdrant_store.retrieve("test-designs", ids=[str(design.pk)], with_vectors=True)[0].vector
        == VECTOR
    )


def test_markdown_download_and_html_are_safe_and_scoped(client, user, admin_key, qdrant_store):
    files = bundle()
    malicious = GUIDE + '\n<script>alert("unsafe")</script>\n'
    files["design_md"] = SimpleUploadedFile("DESIGN.md", malicious.encode())
    submit(client, admin_key, files)
    design = Design.objects.get()
    url = f"/designs/{design.pk}/DESIGN.md"
    assert client.get(url).status_code == 200
    client.force_login(user)
    response = client.get(url)
    assert response.content.decode() == malicious
    assert response["Content-Disposition"] == 'attachment; filename="DESIGN.md"'
    html = client.get(design.get_absolute_url()).content.decode()
    assert '<script>alert("unsafe")</script>' not in html
    assert "&lt;script&gt;" in html
    design.published = False
    design.save()
    assert client.get(url).status_code == 404


def test_retired_entrypoints_never_generate(client, admin_key, user):
    design = Design.objects.create(
        submitted_by=user, fingerprint="retired", capture_status="pending"
    )
    with patch("apps.catalogue.providers.cloudflare_request") as provider:
        process_design(design.pk)
        index_design(design.pk)
        assert (
            client.post(f"/api/v1/designs/{design.pk}/retry", HTTP_X_API_KEY=admin_key).status_code
            == 404
        )
        provider.assert_not_called()
    assert not Schedule.objects.exists()
    design.refresh_from_db()
    assert design.capture_status == "pending"


def test_backfill_cannot_generate_missing_vectors(user, qdrant_store):
    Design.objects.create(submitted_by=user, fingerprint="legacy", capture_status="ready")
    with patch("apps.catalogue.providers.cloudflare_request") as provider:
        with pytest.raises(CommandError, match="prepared"):
            call_command("backfill_qdrant")
        provider.assert_not_called()


@pytest.mark.django_db(transaction=True)
def test_commit_failure_removes_new_vector(client, admin_key, qdrant_store):
    from django.db import DatabaseError, connection

    with patch.object(connection, "commit", side_effect=DatabaseError):
        response = submit(client, admin_key)
    assert response.status_code == 503
    assert not Design.objects.exists()
    assert qdrant_store.get_collection("test-designs").points_count == 0


CAPTURE = {
    "key": "demo-team-empty",
    "state": "empty",
    "platform": "mobile_web",
    "rights_basis": "owned",
}
SITE = {"name": "Demo", "url": "https://example.com/"}


def state_files(**changes):
    return bundle(**{"kind": "dashboard", "site": SITE, "capture": CAPTURE, **changes})


def submit_screen(client, key, files):
    with patch("apps.catalogue.ingestion.public_url", return_value="https://example.com/"):
        return client.post("/api/v1/screen-captures", files, HTTP_X_API_KEY=key)


def test_screen_endpoint_requires_superuser_and_receipt(client, user, admin_key):
    assert submit(client, admin_key, state_files()).status_code == 422
    assert submit_screen(client, admin_key, bundle(site=SITE, kind="dashboard")).status_code == 422
    assert submit_screen(client, admin_key, state_files(capture=None)).status_code == 422
    assert "/v1/screen-captures" not in client.get("/api/openapi.json").text
    user.is_superuser = False
    user.save()
    assert submit_screen(client, admin_key, state_files()).status_code == 401
    assert not Design.objects.exists()


def test_capture_namespace_moderation_and_retry(client, user, admin_key, qdrant_store):
    legacy = submit(client, admin_key, bundle(kind="dashboard"))
    first = submit_screen(client, admin_key, state_files())
    assert first.status_code == 201, first.content
    pk = first.json()["id"]
    assert first.json() == {"id": pk, "published": False}
    assert legacy.json()["id"] != pk
    assert client.get(f"/designs/{pk}/").status_code == 404
    assert client.get("/api/v1/designs", HTTP_X_API_KEY=admin_key).json()["total"] == 1
    assert "CaptureIn" not in client.get("/api/openapi.json").text
    design = Design.objects.get(pk=pk)
    client.force_login(user)
    path = f"/admin/catalogue/design/{pk}/change/"
    assert CAPTURE["key"] in client.get(path).text
    result = client.post(
        path, {"site": str(design.site_id), "published": "on", "review_summary": ""}
    )
    assert result.status_code == 302
    client.logout()
    assert client.get(f"/designs/{pk}/").status_code == 200
    assert CAPTURE["key"] not in client.get(f"/designs/{pk}/").text
    with patch("apps.catalogue.ingestion.upsert_vector") as write:
        retry = submit_screen(client, admin_key, state_files())
        assert retry.status_code == 200 and retry.json() == {"id": pk, "published": True}
        for files in (
            state_files(title="Changed metadata"),
            {**state_files(), "thumbnail": image_file(height=180)},
        ):
            assert submit_screen(client, admin_key, files).status_code == 409
        write.assert_not_called()
    original = design.screenshot.name
    design.refresh_from_db()
    assert design.screenshot.name == original
    assert Design.objects.count() == 2


def test_keyed_capture_validation_and_rollback(client, admin_key, qdrant_store):
    from apps.catalogue.models import CaptureReceipt

    for changes in (
        {"site": None},
        {"replace_existing": True},
        {"source_url": "https://example.com/?tenant=abc"},
        {"capture": {**CAPTURE, "key": "bad key"}},
        {"capture": {**CAPTURE, "state": "bogus"}},
        {"capture": {**CAPTURE, "platform": "desktop_web"}},
        {"capture": {**CAPTURE, "published": True}},
        {"capture": {**CAPTURE, "rights_basis": "unknown"}},
    ):
        assert submit_screen(client, admin_key, state_files(**changes)).status_code == 422
    with patch("apps.catalogue.ingestion.upsert_vector", side_effect=RuntimeError):
        assert submit_screen(client, admin_key, state_files()).status_code == 503
    assert not CaptureReceipt.objects.exists() and not Design.objects.exists()
    assert submit_screen(client, admin_key, state_files()).status_code == 201


def test_flow_checks_capture_evidence(client, admin_key, qdrant_store):
    from apps.catalogue.flows import search_flows
    from apps.catalogue.models import ProductFlow

    def upload(key, state, height):
        files = state_files(capture={**CAPTURE, "key": key, "state": state})
        files["screenshot"] = image_file(height=height)
        return submit_screen(client, admin_key, files).json()["id"]

    first = upload("team-empty", "empty", 240)
    copy = upload("team-duplicate", "success", 240)
    last = upload("team-sent", "success", 250)
    assert len({first, copy, last}) == 3

    def send(end, state="success", **overrides):
        payload = {
            "key": "demo-invite",
            "title": "Invite a teammate",
            "objective": "Grow a team",
            "platform": "mobile_web",
            "rights_basis": "owned",
            "steps": [
                {"design_id": first, "state": "empty", "pattern": "Team", "action": "Send invite"},
                {
                    "design_id": end,
                    "state": state,
                    "pattern": "Receipt",
                    "action": "Return to dashboard",
                },
            ],
            **overrides,
        }
        return client.post(
            "/api/v1/flows", payload, content_type="application/json", HTTP_X_API_KEY=admin_key
        )

    assert send(last).status_code == 422
    Design.objects.update(published=True)
    assert send(copy).status_code == 422
    assert send(last, state="error").status_code == 422
    assert send(last, platform="ios").status_code == 422
    assert send(last, rights_basis="permission").status_code == 422
    assert send(last).status_code == 201
    ProductFlow.objects.update(published=True)
    results = search_flows("", "", "", 1, screens=True)
    assert results["total"] == 3
    assert search_flows("minimal", "", "", 1, screens=True)["total"] == 3
    assert search_flows("grow", "", "", 1, screens=True)["total"] == 0
    assert [item["source"] for item in results["items"]] == ["flow", "flow", "standalone"]
    assert {item["match"]["design"]["id"] for item in results["items"]} == {first, copy, last}
    ProductFlow.objects.update(published=False)
    results = search_flows("", "", "", 1, screens=True)
    assert all(item["source"] == "standalone" for item in results["items"])
    assert "Grow a team" not in str(results)


def stage_screen(folder, files):
    folder.mkdir()
    (folder / "payload.json").write_text(files["payload"])
    for field, name in (
        ("design_md", "DESIGN.md"),
        ("screenshot", "screen.png"),
        ("thumbnail", "thumb.png"),
    ):
        (folder / name).write_bytes(files[field].read())
        files[field].seek(0)
    return folder


def test_preflight_matches_moderated_receipt(
    tmp_path, client, admin_key, qdrant_store, django_assert_num_queries
):
    from apps.catalogue.models import CaptureReceipt

    files = state_files()
    folder = stage_screen(tmp_path / "one", files)
    second = state_files(capture={**CAPTURE, "key": "other", "state": "success"})
    second["screenshot"] = image_file(height=500)
    other = stage_screen(tmp_path / "two", second)
    output = io.StringIO()
    with django_assert_num_queries(0), patch("socket.getaddrinfo", side_effect=AssertionError):
        call_command("preflight_screens", str(folder), str(other), stdout=output)
    result = json.loads(output.getvalue())
    assert result["offline"] is True
    assert len(set(result["digests"])) == 2
    for bundle_files, digest in zip([files, second], result["digests"], strict=True):
        response = submit_screen(client, admin_key, bundle_files)
        assert response.status_code == 201
        assert CaptureReceipt.objects.get(design_id=response.json()["id"]).digest == digest


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({}, "repeated capture key"),
        ({"capture": {**CAPTURE, "key": "different"}}, "repeated screenshot"),
        ({"capture": {**CAPTURE, "platform": "ios"}}, "inconsistent"),
        ({"capture": {**CAPTURE, "rights_basis": "licensed"}}, "inconsistent"),
        ({"site": {**SITE, "url": "https://other.example.com"}}, "inconsistent"),
        ({"source_url": "https://private:secret@example.com/"}, "payload.json"),
        ({"viewport_width": 400}, "screen.png"),
        ({"motion_notes": "private"}, "motion.mp4"),
        ({"capture": {**CAPTURE, "state": "private"}}, "capture"),
    ],
)
def test_preflight_rejects_bad_sequences(tmp_path, changes, message):
    first = stage_screen(tmp_path / "one", state_files())
    second = stage_screen(tmp_path / "two", state_files(**changes))
    output = io.StringIO()
    with pytest.raises(CommandError, match="Screen 2:.*" + message) as error:
        call_command("preflight_screens", str(first), str(second), stdout=output)
    assert "private" not in str(error.value)
    assert not output.getvalue()


@pytest.mark.parametrize(
    "name", ["payload.json", "screen.png", "thumb.png", "DESIGN.md", "motion.mp4"]
)
def test_preflight_bad_files(tmp_path, name):
    folder = stage_screen(
        tmp_path / "one", state_files(motion_notes="Demo" if name == "motion.mp4" else "")
    )
    (folder / name).write_bytes(b"private")
    with pytest.raises(CommandError, match=name) as error:
        call_command("preflight_screens", str(folder))
    assert "private" not in str(error.value)


def ledger_check(client, key, entries):
    return client.post(
        "/api/v1/screen-captures/check",
        {"entries": entries},
        content_type="application/json",
        HTTP_X_API_KEY=key,
    )


def test_ledger_requires_superuser_and_bounded_unique_entries(client, user, admin_key):
    entry = {"key": "demo-team", "digest": "a" * 64}
    for entries in (
        [],
        [entry, entry],
        [dict(entry, digest="short")],
        [dict(entry, key="Bad key")],
        [dict(entry, publish=True)],
        [dict(entry, key=f"team-{i}") for i in range(25)],
    ):
        assert ledger_check(client, admin_key, entries).status_code == 422
    assert "/screen-captures" not in client.get("/api/openapi.json").text
    user.is_superuser = False
    user.save()
    assert ledger_check(client, admin_key, [entry]).status_code == 401
    assert ledger_check(client, "", [entry]).status_code == 401


def test_reconcile_preflight_without_reupload_or_publication(
    client, admin_key, qdrant_store, tmp_path, django_user_model
):
    files = state_files()
    folder = stage_screen(tmp_path / "empty", files)
    out = io.StringIO()
    call_command("preflight_screens", str(folder), stdout=out)
    entry = {"key": CAPTURE["key"], "digest": json.loads(out.getvalue())["digests"][0]}
    pk = submit_screen(client, admin_key, files).json()["id"]
    design = Design.objects.filter(pk=pk)
    with patch("apps.catalogue.ingestion.upsert_vector") as write:
        response = ledger_check(client, admin_key, [dict(entry, key="other"), entry])
        assert response["Cache-Control"] == "private, no-store"
        assert response.json() == [
            {"id": None, "status": "missing"},
            {"id": pk, "status": "withheld"},
        ]
        assert not design.get().published
        design.update(published=True)
        assert ledger_check(client, admin_key, [entry]).json() == [{"id": pk, "status": "ready"}]
        conflict = [{"id": None, "status": "conflict"}]
        assert ledger_check(client, admin_key, [dict(entry, digest="0" * 64)]).json() == conflict
        other = django_user_model.objects.create_user(username="other-reviewer", is_superuser=True)
        assert ledger_check(client, other.profile.rotate_api_key(), [entry]).json() == conflict
        design.update(viewport_width=1440)
        assert ledger_check(client, admin_key, [entry]).json()[0]["status"] == "withheld"
        design.update(viewport_width=390, site=None)
        assert ledger_check(client, admin_key, [entry]).json()[0]["status"] == "withheld"
        write.assert_not_called()


@pytest.mark.parametrize("mode", ["RGB", "RGBA", "P"])
def test_preflight_rejects_reencoded_pixels_but_accepts_small_changes(tmp_path, mode):
    from PIL.PngImagePlugin import PngInfo

    first = stage_screen(tmp_path / "one", state_files())
    files = state_files(capture={**CAPTURE, "key": "other"})
    second = stage_screen(tmp_path / "two", files)
    metadata = PngInfo()
    metadata.add_text("note", "private")
    shot = Image.new("RGB", (320, 900), "white")
    shot.save(first / "screen.png")
    shot.convert(mode).save(second / "screen.png", pnginfo=metadata, compress_level=0)
    output = io.StringIO()
    with pytest.raises(CommandError, match="Screen 2: repeated screenshot"):
        call_command("preflight_screens", str(first), str(second), stdout=output)
    assert not output.getvalue()
    shot.putpixel((319, 899), (1, 2, 3))
    shot.save(second / "screen.png")
    call_command("preflight_screens", str(first), str(second), stdout=output)
    assert set(json.loads(output.getvalue())) == {"offline", "digests"}


def test_preflight_pixel_identity_respects_orientation():
    from apps.catalogue.management.commands.preflight_screens import inspect_screen

    shot = Image.new("RGB", (800, 600), "white")
    shot.putpixel((799, 599), (20, 50, 80))
    original = io.BytesIO()
    shot.save(original, "PNG")
    rotated = io.BytesIO()
    exif = Image.Exif()
    exif[274] = 6
    shot.transpose(Image.Transpose.ROTATE_90).save(rotated, "PNG", exif=exif)
    digest, flagged = inspect_screen(original.getvalue())
    assert not flagged
    assert inspect_screen(rotated.getvalue()) == (digest, True)


@pytest.mark.parametrize("filename", ["screen.png", "thumb.png"])
@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_preflight_blocks_embedded_metadata_without_disclosure(tmp_path, filename, fmt):
    from PIL.PngImagePlugin import PngInfo

    folder = stage_screen(tmp_path / "one", state_files())
    path = folder / filename
    text = PngInfo()
    text.add_itxt("private field", "private value")
    exif = Image.Exif()
    exif[315] = "private author"
    options = {
        "PNG": {"pnginfo": text},
        "JPEG": {"comment": b"private comment"},
        "WEBP": {"exif": exif},
    }
    Image.new("RGB", (320, 240)).save(path, fmt, **options[fmt])
    original = path.read_bytes()
    output = io.StringIO()
    with pytest.raises(CommandError) as error:
        call_command("preflight_screens", str(folder), stdout=output)
    assert str(error.value) == f"Screen 1: remove embedded metadata from {filename}."
    assert not output.getvalue()
    assert path.read_bytes() == original


def staged_plan():
    return {
        "key": "team-mobile",
        "expected_revision": 0,
        "platform": "mobile_web",
        "rights_basis": "owned",
        "title": "Team",
        "objective": "Invite a teammate",
        "steps": [
            {
                "capture_key": CAPTURE["key"],
                "state": "empty",
                "pattern": "Team",
                "action": "Invite",
            },
            {
                "capture_key": "other",
                "state": "success",
                "pattern": "Receipt",
                "action": "Close",
                "alternative": "Invite again",
            },
        ],
    }


def test_offline_flow_plan(tmp_path, django_assert_num_queries):
    first = stage_screen(tmp_path / "one", state_files())
    files = state_files(capture={**CAPTURE, "key": "other", "state": "success"})
    files["screenshot"] = image_file(height=500)
    other = stage_screen(tmp_path / "two", files)
    path = tmp_path / "private.json"
    path.write_text(json.dumps(staged_plan()))
    output = io.StringIO()
    with django_assert_num_queries(0), patch("socket.getaddrinfo", side_effect=AssertionError):
        call_command(
            "preflight_screens", "--plan", str(path), str(first), str(other), stdout=output
        )
    result = json.loads(output.getvalue())
    assert set(result) == {"offline", "digests"}
    assert len(set(result["digests"])) == 2
    with pytest.raises(CommandError, match="step 1: screen key mismatch"):
        call_command("preflight_screens", str(other), str(first), plan=path)
    with pytest.raises(CommandError, match="one directory"):
        call_command("preflight_screens", str(first), plan=path)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("platform", "ios", "screen platform mismatch"),
        ("rights_basis", "licensed", "screen rights_basis mismatch"),
        ("state", "error", "step 2: screen state mismatch"),
        ("action", "   ", "step 2: invalid action"),
        ("alternative", "private" * 60, "step 2: invalid alternative"),
        ("design_id", "private", "step 2: invalid fields"),
        ("private", "private", "step 2: invalid fields"),
        ("expected_revision", -1, "invalid expected_revision"),
        ("steps", [], "invalid steps"),
    ],
)
def test_bad_plan_is_private(tmp_path, field, value, message):
    plan = staged_plan()
    target = plan if field in plan else plan["steps"][1]
    target[field] = value
    path = tmp_path / "private.json"
    path.write_text(json.dumps(plan))
    first = stage_screen(tmp_path / "one", state_files())
    files = state_files(capture={**CAPTURE, "key": "other", "state": "success"})
    files["screenshot"] = image_file(height=500)
    other = stage_screen(tmp_path / "two", files)
    output = io.StringIO()
    with pytest.raises(CommandError, match=message) as error:
        call_command("preflight_screens", str(first), str(other), plan=path, stdout=output)
    assert "private" not in str(error.value)
    assert not output.getvalue()


def test_plan_file_guards(tmp_path):
    path = tmp_path / "private.json"
    link = tmp_path / "link"
    path.write_text(json.dumps(staged_plan()))
    link.symlink_to(path)
    with pytest.raises(CommandError, match="Check flow plan file"):
        call_command("preflight_screens", "one", "two", plan=link)
    for data in (b"\xff", b"private", b" " * 131073 + path.read_bytes()):
        path.write_bytes(data)
        with pytest.raises(CommandError, match="Check flow plan file"):
            call_command("preflight_screens", "one", "two", plan=path)


def staged_resolution(client, admin_key, tmp_path, *, basis="owned"):
    plan = staged_plan()
    plan["rights_basis"] = basis
    folders, ids = [], []
    for index, step in enumerate(plan["steps"]):
        capture = {
            **CAPTURE,
            "key": step["capture_key"],
            "state": step["state"],
            "rights_basis": basis,
        }
        files = state_files(capture=capture)
        files["screenshot"] = image_file(height=500 + index)
        folders.append(str(stage_screen(tmp_path / str(index), files)))
        ids.append(submit_screen(client, admin_key, files).json()["id"])
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan))
    out = io.StringIO()
    call_command("preflight_screens", *folders, plan=path, stdout=out)
    entries = [
        {"key": step["capture_key"], "digest": digest}
        for step, digest in zip(plan["steps"], json.loads(out.getvalue())["digests"], strict=True)
    ]
    return {"plan": plan, "entries": entries}, ids


def resolve(client, key, payload):
    return client.post(
        "/api/v1/flows/resolve", payload, content_type="application/json", HTTP_X_API_KEY=key
    )


@pytest.mark.parametrize("basis", ["owned", "no_prohibition_found"])
def test_resolve_review_then_submit(client, admin_key, qdrant_store, tmp_path, basis):
    from apps.catalogue.models import ProductFlow

    payload, ids = staged_resolution(client, admin_key, tmp_path, basis=basis)
    assert resolve(client, admin_key, payload).status_code == 409
    Design.objects.update(published=True)
    wrong = {**payload, "plan": {**payload["plan"], "rights_basis": "permission"}}
    assert resolve(client, admin_key, wrong).status_code == 422
    result = resolve(client, admin_key, payload)
    assert result.status_code == 200
    assert result["Cache-Control"] == "private, no-store"
    expected = payload["plan"]
    for step, pk in zip(expected["steps"], ids, strict=True):
        step.pop("capture_key")
        step["design_id"] = pk
        step.setdefault("alternative", None)
    assert result.json() == expected
    assert not ProductFlow.objects.exists()
    created = client.post(
        "/api/v1/flows", result.json(), content_type="application/json", HTTP_X_API_KEY=admin_key
    )
    assert created.status_code == 201 and not created.json()["published"]
    assert ProductFlow.objects.get().rights_basis == basis


def test_screenshot_review_excludes_motion(client, admin_key, qdrant_store, tmp_path):
    basis = "no_prohibition_found"
    files = state_files(capture={**CAPTURE, "rights_basis": basis}, motion_notes="Open panel")
    response = submit_screen(client, admin_key, files)
    assert response.status_code == 422 and "does not cover video" in response.text
    payload, ids = staged_resolution(client, admin_key, tmp_path, basis=basis)
    Design.objects.update(published=True)
    Design.objects.filter(pk=ids[0]).update(video="demo.mp4")
    assert resolve(client, admin_key, payload).status_code == 422


def test_resolve_fails_closed(client, admin_key, qdrant_store, tmp_path, django_user_model):
    payload, ids = staged_resolution(client, admin_key, tmp_path)
    Design.objects.update(published=True)
    entries = payload["entries"]
    other = django_user_model.objects.create_user(username="other", is_superuser=True)
    denied = resolve(client, other.profile.rotate_api_key(), payload)
    assert denied.status_code == 409
    for invalid in [entries[:1], entries[::-1], [entries[0]] * 2]:
        assert resolve(client, admin_key, dict(payload, entries=invalid)).status_code == 422
    swapped = [
        dict(entry, digest=opposite["digest"])
        for entry, opposite in zip(entries, reversed(entries), strict=True)
    ]
    stale = resolve(client, admin_key, dict(payload, entries=swapped))
    assert stale.status_code == 409 and stale.json() == denied.json()
    assert all(pk not in stale.text for pk in ids)
    Design.objects.filter(pk=ids[1]).update(published=False)
    hidden = resolve(client, admin_key, payload)
    assert hidden.status_code == 409 and hidden.json() == denied.json()
    Design.objects.update(published=True)
    payload["plan"]["steps"][0]["state"] = "error"
    assert resolve(client, admin_key, payload).status_code == 422


def test_resolve_private(client, user, admin_key):
    assert "/v1/flows" not in client.get("/api/openapi.json").text
    user.is_superuser = False
    user.save()
    assert resolve(client, admin_key, {}).status_code == 401
    assert resolve(client, "", {}).status_code == 401


def test_reconcile_flow_without_replay(
    client, admin_key, qdrant_store, tmp_path, django_user_model
):
    from apps.catalogue.models import ProductFlow

    plan, ids = staged_resolution(client, admin_key, tmp_path)
    Design.objects.update(published=True)
    payload = resolve(client, admin_key, plan).json()

    def post(path="/check", key=admin_key, **changes):
        return client.post(
            "/api/v1/flows" + path,
            payload | changes,
            content_type="application/json",
            HTTP_X_API_KEY=key,
        )

    assert post().status_code == 404
    assert not ProductFlow.objects.exists()
    created = post("").json()
    assert post().json() == created
    ProductFlow.objects.update(published=True)
    before = ProductFlow.objects.values().get()
    result = post()
    assert result["Cache-Control"] == "private, no-store"
    assert result.json() == {**created, "published": True}
    other = django_user_model.objects.create_user(username="other", is_superuser=True)
    denied = post(key=other.profile.rotate_api_key())
    assert denied.status_code == 409 and created["id"] not in denied.text
    for changes in (
        {"title": "New", "expected_revision": 1},
        {"steps": payload["steps"][::-1]},
        {"objective": "Another objective"},
    ):
        conflict = post(**changes)
        assert conflict.status_code == 409 and conflict.json() == denied.json()
    end = Design.objects.filter(pk=ids[1])
    end.update(published=False)
    assert post().status_code == 422
    end.update(published=True, screenshot="replacement.png")
    assert post().status_code == 409
    assert ProductFlow.objects.values().get() == before
    revised = post("", title="New", expected_revision=1).json()
    assert revised == {**created, "revision": 2}
    assert post(title="New", expected_revision=1).json() == revised
    assert post().status_code == 409


def test_flow_check_private(client, admin_key, user):
    user.is_superuser = False
    user.save()
    for key in ("", admin_key):
        response = client.post(
            "/api/v1/flows/check", {}, content_type="application/json", HTTP_X_API_KEY=key
        )
        assert response.status_code == 401
    assert "/v1/flows" not in client.get("/api/openapi.json").text


def test_preflight_predicts_screen_evidence_without_disclosure(
    client, admin_key, qdrant_store, tmp_path, django_assert_num_queries
):
    from apps.catalogue.flows import search_flows
    from apps.catalogue.models import ProductFlow

    payload, ids = staged_resolution(client, admin_key, tmp_path)
    folders = [str(tmp_path / str(i)) for i in range(2)]
    path = tmp_path / "plan.json"

    def probe(task, **options):
        output = io.StringIO()
        with django_assert_num_queries(0), patch("socket.getaddrinfo", side_effect=AssertionError):
            call_command("preflight_screens", *folders, task=task, stdout=output, **options)
        result = json.loads(output.getvalue())
        assert result["digests"] == [entry["digest"] for entry in payload["entries"]]
        return result["screen_matches"]

    assert probe("team invite") == {"standalone": []}
    assert probe("team invite", plan=path) == {"standalone": [], "steps": [1]}
    assert probe("mobile minimal", plan=path) == {"standalone": [1, 2], "steps": [1, 2]}
    assert probe("desktop minimal", plan=path) == {"standalone": [], "steps": []}
    assert probe("empty state", plan=path) == {"standalone": [1], "steps": [1]}
    assert probe("success state", plan=path) == {"standalone": [2], "steps": [2]}
    assert probe("Invite again", plan=path) == {"standalone": [], "steps": []}
    for task in (" ", "mobile", "private" * 50):
        with pytest.raises(CommandError, match="task") as exc:
            probe(task)
        assert "private" not in str(exc.value)

    Design.objects.update(published=True)
    resolved = resolve(client, admin_key, payload)
    response = client.post(
        "/api/v1/flows", resolved.json(), content_type="application/json", HTTP_X_API_KEY=admin_key
    )
    assert response.status_code == 201
    ProductFlow.objects.update(published=True)
    for task in ("team invite", "minimal", "desktop minimal", "empty state", "success state"):
        hits = search_flows(task, "", "", 1, screens=True)["items"]
        assert {item["match"]["design"]["id"] for item in hits} == {
            ids[i - 1] for i in probe(task, plan=path)["steps"]
        }


def test_offline_screen_prediction_uses_submission_tags_and_not_recovery_links(tmp_path):
    folder = stage_screen(
        tmp_path / "auth",
        state_files(
            kind="auth_form", title="Sign in or reset password", tags=["Dark Theme", "Email"]
        ),
    )
    for task, expected in (
        ("dark mode email login", [1]),
        ("password login", []),
        ("reset password", []),
        ("Google login", []),
    ):
        out = io.StringIO()
        call_command("preflight_screens", "--task", task, str(folder), stdout=out)
        result = json.loads(out.getvalue())
        assert set(result) == {"offline", "digests", "screen_matches"}
        assert result["screen_matches"] == {"standalone": expected}
