from unittest.mock import patch

import pytest

from apps.catalogue.models import Design, ProductFlow
from apps.catalogue.tests.test_ingestion import (
    CAPTURE,
    bundle,
    image_file,
    resolve,
    staged_plan,
    staged_resolution,
    state_files,
    submit,
    submit_screen,
)
from apps.catalogue.tests.test_ui_libraries import submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_key(user):
    user.is_staff = user.is_superuser = True
    user.save()
    return user.profile.rotate_api_key()


def post(client, route, key, payload):
    return client.post(
        f"/api/v1/{route}", payload, content_type="application/json", HTTP_X_API_KEY=key
    )


@pytest.mark.parametrize("route", ["screen-captures/publish", "flows/publish"])
def test_private_review(client, user, admin_key, route):
    assert route not in client.get("/api/openapi.json").text
    assert post(client, route, admin_key, {}).status_code == 422
    user.is_superuser = False
    user.save()
    assert post(client, route, admin_key, {}).status_code == 401


def test_atomic_screen_review(client, admin_key, django_user_model, qdrant_store):
    entries = []
    for i, step in enumerate(staged_plan()["steps"]):
        files = state_files(capture={**CAPTURE, "key": step["capture_key"], "state": step["state"]})
        files["screenshot"] = image_file(height=500 + i)
        result = submit_screen(client, admin_key, files)
        d = Design.objects.get(pk=result.json()["id"])
        entries.append(
            dict(
                id=str(d.pk),
                key=d.receipt.key,
                digest=d.receipt.digest,
                review_version=result["X-Review-Version"],
            )
        )
        assert not d.published
        assert "X-Repair-Version" not in client.get(
            f"/api/v1/designs/{d.pk}", HTTP_X_API_KEY=admin_key
        )

    def publish(key=admin_key, **changes):
        return post(
            client, "screen-captures/publish", key, {"entries": [entries[0], entries[1] | changes]}
        )

    other = django_user_model.objects.create_user(username="other", is_superuser=True)
    assert publish(other.profile.rotate_api_key()).status_code == 409
    assert publish(review_version=entries[0]["review_version"]).status_code == 409
    assert publish(digest="0" * 64).status_code == 409
    assert publish(id=entries[0]["id"]).status_code == 409
    assert not Design.objects.filter(published=True).exists()
    assert publish().json() == [{"id": e["id"], "published": True} for e in entries]
    assert publish().status_code == 409
    Design.objects.update(published=False)
    assert publish().status_code == 409
    assert not Design.objects.filter(published=True).exists()


def test_intervening_review_invalidates_version(client, admin_key, qdrant_store):
    result = submit_screen(client, admin_key, state_files())
    assert "X-Review-Version" not in submit_screen(client, admin_key, state_files())
    d = Design.objects.get()
    d.save()
    entry = dict(
        id=str(d.pk),
        key=d.receipt.key,
        digest=d.receipt.digest,
        review_version=result["X-Review-Version"],
    )
    assert (
        post(client, "screen-captures/publish", admin_key, {"entries": [entry]}).status_code == 409
    )


def test_flow_review(client, admin_key, django_user_model, qdrant_store, tmp_path):
    plan, ids = staged_resolution(client, admin_key, tmp_path)
    Design.objects.update(published=True)
    manifest = resolve(client, admin_key, plan).json()
    created = post(client, "flows", admin_key, manifest)
    assert "X-Review-Version" not in post(client, "flows", admin_key, manifest)
    review = dict(
        id=created.json()["id"],
        revision=1,
        review_version=created["X-Review-Version"],
        manifest=manifest,
    )

    def publish(key=admin_key, **changes):
        return post(client, "flows/publish", key, review | changes)

    other = django_user_model.objects.create_user(username="other", is_superuser=True)
    assert publish(other.profile.rotate_api_key()).status_code == 409
    assert publish(revision=2).status_code == 409
    assert publish(manifest=manifest | {"title": "Changed"}).status_code == 409
    Design.objects.filter(pk=ids[1]).update(published=False)
    assert publish().status_code == 422
    assert not ProductFlow.objects.get().published
    Design.objects.update(published=True)
    assert publish().json() == created.json() | {"published": True}
    path = f"/flows/{created.json()['id']}/"
    assert path in client.get("/sitemap.xml").text
    assert "ItemList" in client.get(path).text
    Design.objects.filter(pk=ids[1]).update(published=False)
    assert path not in client.get("/sitemap.xml").text
    Design.objects.update(published=True)
    ProductFlow.objects.update(published=False)
    assert publish().status_code == 409
    revised = manifest | {"title": "Fixed action", "expected_revision": 1}
    draft = post(client, "flows", admin_key, revised)
    assert publish(manifest=revised, revision=2).status_code == 409
    assert (
        publish(manifest=revised, revision=2, review_version=draft["X-Review-Version"]).status_code
        == 200
    )


@pytest.mark.parametrize("library", [False, True])
def test_conditional_repair(client, admin_key, qdrant_store, library):
    original = (submission if library else submit)(client, admin_key).json()
    pk = original["id"]
    headers = {"HTTP_X_API_KEY": admin_key}
    detail = client.get(f"/api/v1/designs/{pk}", **headers)
    token = detail["X-Repair-Version"]
    route = "ui-libraries" if library else "designs"
    extra = {"kind": "ui_library", "library": original["library"]} if library else {}

    def repair(url="https://example.com/"):
        with patch("apps.catalogue.ingestion.public_url", side_effect=lambda u: u):
            return client.post(
                f"/api/v1/{route}",
                bundle(title="Corrected", replace_existing=True, source_url=url, **extra),
                HTTP_X_REPAIR_VERSION=token,
                **headers,
            )

    assert repair("https://example.com/other").status_code == 409
    assert Design.objects.count() == 1
    assert repair().json()["id"] == pk
    assert repair().status_code == 409
    assert Design.objects.get().title == "Corrected"
    Design.objects.update(published=False)
    assert "X-Repair-Version" not in client.get(f"/api/v1/designs/{pk}", **headers)
