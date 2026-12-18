from uuid import uuid4

import pytest
from django.test import Client
from django.urls import reverse

from apps.catalogue.arena import reset_taste, taste_scores
from apps.catalogue.context import design_context, saved_page
from apps.catalogue.models import Design, ProjectBrief, SavedDesign

pytestmark = pytest.mark.django_db


@pytest.fixture
def saved(user):
    design = Design.objects.create(
        title="Minimal website",
        fingerprint="a" * 64,
        source_url="https://example.com/",
        submitted_by=user,
        capture_status="ready",
        screenshot="shot.jpg",
        thumbnail="thumb.jpg",
    )
    return SavedDesign.objects.create(user=user, design=design)


def controls(saved, action="pause", generation=0):
    return {
        "action": action,
        "generation": generation,
        "bundle_version": str(saved.design.bundle_version or ""),
    }


def test_pause_keeps_collection_notes_and_project(client, user, saved):
    client.force_login(user)
    brief = ProjectBrief.objects.create(owner=user, project="demo", share_mcp=True)
    brief.pins.add(saved)
    note = brief.pinnote_set.create(pin=saved, observation="Example only", region="whole")
    detail = saved.design.get_absolute_url()
    url = reverse("save_taste", args=[saved.pk])
    assert url in client.get(detail).text
    assert "Pause this save" not in client.get(detail, HTTP_ACCEPT="text/markdown").text
    assert taste_scores(user, [saved.design])["saves"] == 1
    assert client.post(url, controls(saved)).status_code == 302
    assert "Use for taste" in client.get(detail).text
    assert design_context(user, "", "", "any", 1)["confidence"] == "none"
    assert saved_page(user, "", "any", 1)["total"] == 1
    assert brief.pins.get() == saved and brief.pinnote_set.get() == note
    assert client.post(url, controls(saved, "include")).status_code == 302
    assert taste_scores(user, [saved.design])["saves"] == 1
    assert SavedDesign.objects.get().created_at == saved.created_at


def test_reconfirmation_requires_current_generation_and_bundle(client, user, saved):
    client.force_login(user)
    url = reverse("save_taste", args=[saved.pk])
    old = controls(saved, "include")
    saved.design.bundle_version = uuid4()
    saved.design.save()
    assert client.post(url, old).status_code == 409
    assert not taste_scores(user, [saved.design])["has_taste"]
    assert client.post(url, controls(saved, "include")).status_code == 302
    assert taste_scores(user, [saved.design])["has_taste"]
    reset_taste(user)
    assert client.post(url, controls(saved, "include")).status_code == 409
    assert not taste_scores(user, [saved.design])["has_taste"]
    assert client.post(url, controls(saved, "include", 1)).status_code == 302
    assert taste_scores(user, [saved.design])["has_taste"]
    reset_taste(user)
    assert not taste_scores(user, [saved.design])["has_taste"]


def test_save_control_is_owner_only(client, user, saved, django_user_model):
    url = reverse("save_taste", args=[saved.pk])
    assert client.post(url, controls(saved)).status_code == 302
    client.force_login(django_user_model.objects.create_user(username="other"))
    assert url not in client.get(saved.design.get_absolute_url()).text
    assert client.post(url, controls(saved)).status_code == 404
    client.force_login(user)
    assert client.get(url).status_code == 405
    csrf = Client(enforce_csrf_checks=True)
    csrf.force_login(user)
    assert csrf.post(url, controls(saved)).status_code == 403
    assert client.post(url, controls(saved, "invalid")).status_code == 400
    assert not SavedDesign.objects.get().taste_paused
    saved.design.published = False
    saved.design.save()
    assert client.post(url, controls(saved)).status_code == 404
