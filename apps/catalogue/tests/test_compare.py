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
    rejected = client.get(url, {"first": item.pk, "second": f"pin-{pin.pk}", "region": "changes"})
    assert "Choose two private uploads" in rejected.text
    assert not rejected.context["changes"] and not rejected.context["panels"]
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


def replace_preview(item, color, size=(192, 96)):
    output = BytesIO()
    Image.new("RGB", size, color).save(output, format="JPEG", quality=95)
    item.preview = output.getvalue()
    item.save()


def test_private_change_map_links_to_matching_areas(client, user):
    from bs4 import BeautifulSoup

    client.force_login(user)
    brief = ProjectBrief.objects.create(owner=user, project="demo", share_mcp=True)
    first = capture(brief, "First")
    second = capture(brief, "Second", "bottom-right")
    replace_preview(second, "black")
    url = reverse("compare_captures", args=[brief.pk])
    pair = {"first": first.pk, "second": second.pk}
    ordinary = client.get(url, {**pair, "region": "whole"})
    assert not ordinary.context["changes"]
    assert "Map pixel changes" in ordinary.text
    page = client.get(url, {**pair, "region": "changes"}, HTTP_ACCEPT="text/markdown")
    assert page["Content-Type"].startswith("text/html") and "no-store" in page["Cache-Control"]
    assert [p["origin"] for p in page.context["panels"]] == [None, None]
    dom = BeautifulSoup(page.content, "html.parser")
    links = dom.select(".tk-change-map a")
    assert len(links) == 9
    assert "Bottom right" in links[8].text and "100%" in links[8].text
    assert all("0%" in a.text and "100%" not in a.text for a in links[:8])
    zoom = client.get(url + links[8]["href"])
    assert [p["item"].pk for p in zoom.context["panels"]] == [first.pk, second.pk]
    assert all(p["origin"] == "100% 100%" for p in zoom.context["panels"])
    first.refresh_from_db()
    assert first.region == "top-left" and not first.share_mcp


def test_change_map_rejects_mismatched_sizes_and_unrelated_uploads(client, user):
    client.force_login(user)
    brief = ProjectBrief.objects.create(owner=user, project="demo")
    other = ProjectBrief.objects.create(owner=user, project="other")
    first = capture(brief, "First")
    second = capture(brief, "Second")
    foreign = capture(other, "Outside")
    url = reverse("compare_captures", args=[brief.pk])

    def check(item):
        return client.get(url, {"first": first.pk, "second": item.pk, "region": "changes"})

    assert not check(foreign).context["panels"]
    assert not check(foreign).context["changes"]
    assert "No pixels" in check(second).text
    replace_preview(second, "black", (96, 192))
    unequal = check(second)
    assert "same dimensions" in unequal.text and not unequal.context["changes"]["cells"]


def test_change_map_threshold_endpoints_and_grid_rounding():
    from apps.catalogue.captures import cell_box, change_share

    delta = Image.new("L", (32, 32), 23)
    assert change_share(delta) == "0%"
    delta.putpixel((31, 31), 24)
    assert change_share(delta) == "<1%"
    delta.paste(24, (0, 0, 32, 32))
    assert change_share(delta) == "100%"
    delta.putpixel((0, 0), 0)
    assert change_share(delta) == ">99%"
    assert (
        sum(
            delta.crop(cell_box(delta.size, r, c)).histogram()[24]
            for r in range(3)
            for c in range(3)
        )
        == 1023
    )
