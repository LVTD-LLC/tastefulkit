from io import BytesIO

import pytest
from django.urls import reverse
from PIL import Image

from apps.catalogue.captures import comparison_panel
from apps.catalogue.models import ProjectBrief

pytestmark = pytest.mark.django_db


def capture(brief, note, region="top-left"):
    image = Image.new("RGB", (192, 96), "black")
    image.paste("white", (128, 64, 192, 96))
    output = BytesIO()
    image.save(output, format="JPEG")
    return brief.captures.create(
        preview=output.getvalue(), observation=note, region=region, palette=["#000000", "#ffffff"]
    )


def test_compare_saved_and_matching_cells(client, user, settings):
    settings.POSTHOG_API_KEY = "analytics-disabled-here"
    settings.SENTRY_BROWSER_DSN = "https://public@example.org/1"
    brief = ProjectBrief.objects.create(owner=user, project="atlas", share_mcp=True)
    url = reverse("compare_captures", args=[brief.pk])
    gallery = reverse("project_captures", args=[brief.pk])
    assert client.get(url).status_code == 302
    client.force_login(user)
    first = capture(brief, "Reference <layout>")
    assert client.get(url).url == gallery
    assert url not in client.get(gallery).text
    second = capture(brief, "Implementation", "bottom-right")
    assert url in client.get(gallery).text
    response = client.get(url, HTTP_ACCEPT="text/markdown")
    assert "no-store" in response["Cache-Control"]
    assert response["Content-Type"].startswith("text/html")
    assert "analytics-disabled-here" not in response.text and "sentry-config" not in response.text
    assert "Reference &lt;layout&gt;" in response.text
    assert "transform-origin: 100% 100%" in response.text
    assert [p["palette"] for p in response.context["panels"]] == [["#ffffff"], ["#000000"]]
    selected = {"first": first.pk, "second": second.pk}
    for region, origin in [
        ("middle-center", "50% 50%"),
        ("bottom-right", "100% 100%"),
        ("whole", None),
    ]:
        response = client.get(url, {**selected, "region": region})
        panels = response.context["panels"]
        assert [p["item"].pk for p in panels] == [first.pk, second.pk]
        assert all(p["origin"] == origin for p in panels)
        assert panels[0]["palette"] == panels[1]["palette"]
    first.refresh_from_db()
    assert first.region == "top-left" and not first.share_mcp
    assert first.palette == ["#000000", "#ffffff"]
    assert comparison_panel(first, "saved")["palette"] == ["#000000"]


def test_compare_rejects_foreign_and_invalid_pairs(client, user, django_user_model):
    brief = ProjectBrief.objects.create(owner=user, project="atlas")
    other = ProjectBrief.objects.create(owner=user, project="other")
    stranger = django_user_model.objects.create_user(username="elsewhere")
    foreign = ProjectBrief.objects.create(owner=stranger, project="atlas")
    first = capture(brief, "First")
    second = capture(brief, "Second")
    same_owner = capture(other, "Not here")
    different_owner = capture(foreign, "Never here")
    url = reverse("compare_captures", args=[brief.pk])
    client.force_login(user)
    for value in (same_owner.pk, different_owner.pk, first.pk, "invalid"):
        response = client.get(url, {"first": first.pk, "second": value, "region": "whole"})
        assert not response.context["panels"]
        assert "Not here" not in response.text and "Never here" not in response.text
    assert not client.get(
        url, {"first": first.pk, "second": second.pk, "region": "unknown"}
    ).context["panels"]
    client.force_login(stranger)
    assert client.get(url).status_code == 404
    assert client.post(url).status_code == 405
