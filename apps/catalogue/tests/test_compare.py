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


def test_compare_pin_with_private_upload(client, user):
    from apps.catalogue.briefs import image_hash
    from apps.catalogue.models import SavedDesign
    from apps.catalogue.tests.test_retrieval import reference

    client.force_login(user)
    brief = ProjectBrief.objects.create(owner=user, project="atlas")
    design = reference(user, "dashboard", "Table <reference>")
    pin = SavedDesign.objects.create(user=user, design=design)
    brief.pins.add(pin)
    url = reverse("compare_captures", args=[brief.pk])
    gallery = reverse("project_captures", args=[brief.pk])
    assert client.get(url).url == gallery
    item = capture(brief, "Implementation")
    assert url in client.get(gallery).text
    response = client.get(url)
    assert "no-store" in response["Cache-Control"]
    assert 'referrerpolicy="no-referrer"' in response.text
    assert "Table &lt;reference&gt;" in response.text
    assert "No note yet" in response.text
    assert reverse("pin_note", args=[brief.pk, pin.pk]) in response.text
    assert response.context["panels"][1]["origin"] is None
    brief.pinnote_set.create(
        pin=pin,
        observation="Use narrow rows",
        region="bottom-right",
        image_hash=image_hash(design),
        feedback="keep:spacing",
    )
    response = client.get(url)
    assert "Use narrow rows" in response.text
    assert response.context["panels"][1]["origin"] == "100% 100%"
    assert "palette" not in response.context["panels"][1]
    pair = {"first": item.pk, "second": f"pin-{pin.pk}", "region": "middle-center"}
    assert all(p["origin"] == "50% 50%" for p in client.get(url, pair).context["panels"])
    design.screenshot = "new.jpg"
    design.save()
    response = client.get(url)
    assert "Use narrow rows" not in response.text and "screenshot changed" in response.text
    assert response.context["panels"][1]["origin"] is None
    assert not brief.pinnote_set.get().share_mcp
    design.published = False
    design.save()
    assert client.get(url, pair).url == gallery
    assert url not in client.get(gallery).text


def test_comparison_pin_must_belong_to_owner_and_project(client, user, django_user_model):
    from apps.catalogue.models import SavedDesign
    from apps.catalogue.tests.test_retrieval import reference

    brief = ProjectBrief.objects.create(owner=user, project="atlas")
    other = ProjectBrief.objects.create(owner=user, project="separate")
    stranger = django_user_model.objects.create_user(username="elsewhere")
    design = reference(user, "dashboard", "Other project title")
    misplaced = SavedDesign.objects.create(user=stranger, design=design)
    brief.pins.add(misplaced)
    separate = SavedDesign.objects.create(user=user, design=design)
    other.pins.add(separate)
    first = capture(brief, "First")
    capture(brief, "Second")
    client.force_login(user)
    url = reverse("compare_captures", args=[brief.pk])
    for pin in (misplaced, separate):
        response = client.get(
            url, {"first": first.pk, "second": f"pin-{pin.pk}", "region": "whole"}
        )
        assert not response.context["panels"]
        assert design.title not in response.text and design.screenshot.url not in response.text
