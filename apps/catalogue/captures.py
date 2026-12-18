"""Owner-only project screenshots; no public storage, inference or external URLs."""

import warnings
from io import BytesIO
from uuid import UUID

from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods
from PIL import Image, ImageChops, ImageOps

from apps.catalogue.briefs import REGIONS, image_hash, visible_pins
from apps.catalogue.models import PrivateCapture, ProjectBrief
from tastefulkit.markdown import markdown_exempt

MAX_BYTES = 4 * 1024 * 1024
MAX_PER_BRIEF = 6
MAX_PER_USER = 12


def approximate_colors(image):
    image.thumbnail((128, 128))
    colors = image.quantize(colors=5).convert("RGB").getcolors()
    return ["#" + bytes(rgb).hex() for _, rgb in sorted(colors, reverse=True)]


def normalize(upload):
    if upload.size > MAX_BYTES:
        raise forms.ValidationError("Choose a file up to 4 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload, formats=["PNG", "JPEG", "WEBP"]) as source:
                if (
                    source.width * source.height > 8_000_000
                    or max(source.size) > 8192
                    or min(source.size) < 32
                    or getattr(source, "is_animated", False)
                ):
                    raise ValueError
                source.thumbnail((1600, 1600))
                layer = ImageOps.exif_transpose(source).convert("RGBA")
                # Composite onto a new canvas; discard transparent pixels and metadata.
                image = Image.new("RGB", layer.size, "white")
                image.paste(layer, mask=layer.getchannel("A"))
                output = BytesIO()
                image.save(output, format="JPEG", quality=85)
                if output.tell() > 512 * 1024:
                    raise forms.ValidationError("Preview is too large. Crop the screenshot first.")
                return output.getvalue(), approximate_colors(image)
    except (
        OSError,
        SyntaxError,
        ValueError,
        OverflowError,
        Image.DecompressionBombWarning,
        Image.DecompressionBombError,
    ) as exc:
        raise forms.ValidationError(
            "Choose a static PNG, JPEG or WebP (32–8192 px per side, up to 8 megapixels)."
        ) from exc


class UploadForm(forms.Form):
    version = forms.IntegerField(widget=forms.HiddenInput)
    screenshot = forms.FileField(
        widget=forms.FileInput(attrs={"accept": "image/png,image/jpeg,image/webp"})
    )
    observation = forms.CharField(
        max_length=400,
        widget=forms.Textarea(attrs={"rows": 3}),
        label="What should you borrow or avoid?",
    )
    permission = forms.BooleanField(
        label="I can store this screenshot and have removed sensitive content."
    )


class CaptureForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput)
    region = forms.ChoiceField(widget=forms.RadioSelect, choices=REGIONS)

    class Meta:
        model = PrivateCapture
        fields = ["observation", "region", "feedback", "share_mcp"]
        labels = {
            "observation": "What should you borrow or avoid?",
            "share_mcp": "Include note, feedback, region and palette when sharing via MCP",
        }
        widgets = {"observation": forms.Textarea(attrs={"rows": 3})}


def add_capture(user, brief, form):
    # Caller holds an account lock so simultaneous uploads across projects share a quota.
    if (
        brief.captures.count() >= MAX_PER_BRIEF
        or PrivateCapture.objects.filter(brief__owner=user).count() >= MAX_PER_USER
    ):
        form.add_error(None, "Capture limit reached. Remove a capture before adding another.")
        return False
    key = f"capture-upload:{user.pk}"
    if not cache.add(key, 1, timeout=60):
        try:
            attempts = cache.incr(key)
        except ValueError:  # Previous minute expired between add and increment.
            cache.set(key, 1, timeout=60)
            attempts = 1
    else:
        attempts = 1
    if attempts > 12:
        form.add_error(None, "Please wait a minute before uploading again.")
        return False
    try:
        preview, palette = normalize(form.cleaned_data["screenshot"])
    except forms.ValidationError as exc:
        form.add_error("screenshot", exc)
        return False
    brief.captures.create(
        preview=preview, palette=palette, observation=form.cleaned_data["observation"]
    )
    return True


@markdown_exempt
@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@transaction.atomic
def gallery(request, pk, capture_id=None):
    posting = request.method == "POST"
    briefs = ProjectBrief.objects.filter(owner=request.user)
    if posting:
        if not capture_id:
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
        briefs = briefs.select_for_update()
    brief = get_object_or_404(briefs, pk=pk)
    items = brief.captures.defer("preview")
    capture = get_object_or_404(items, pk=capture_id) if capture_id else None
    initial = {"version": brief.revision}
    data = request.POST if posting else None
    if capture:
        form = CaptureForm(data, instance=capture, initial=initial)
    else:
        form = UploadForm(data, request.FILES, initial=initial)
    if posting:
        changed = False
        if data.get("version") != str(brief.revision):
            form.add_error(None, "This project changed. Reload before editing.")
        elif capture and data.get("action") == "delete":
            capture.delete()
            changed = True
        elif form.is_valid():
            if capture:
                form.save()
                changed = True
            else:
                changed = add_capture(request.user, brief, form)
        if changed:
            brief.revision += 1
            brief.save(update_fields=["revision", "updated_at"])
            messages.success(request, "Project captures updated.")
            return redirect("project_captures", pk=pk)
    return render(
        request,
        "catalogue/captures.html",
        {
            "brief": brief,
            "items": items,
            "has_pins": not capture and visible_pins(brief, request.user).exists(),
            "capture": capture,
            "form": form,
            "posthog_api_key": "",
            "sentry_config": None,
        },
    )


@markdown_exempt
@never_cache
@login_required
@require_GET
def image(request, pk, capture_id):
    capture = get_object_or_404(
        PrivateCapture, brief__owner=request.user, brief_id=pk, pk=capture_id
    )
    response = HttpResponse(bytes(capture.preview), content_type="image/jpeg")
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Disposition"] = 'inline; filename="preview.jpg"'
    return response


class ComparisonForm(forms.Form):
    first = forms.ChoiceField(label="First screenshot")
    second = forms.ChoiceField(label="Second screenshot or pinned reference")
    region = forms.ChoiceField(
        label="Compare",
        choices=[("saved", "Each saved region"), *REGIONS, ("changes", "Map pixel changes")],
    )

    def __init__(self, data, *, items, pins):
        choices = [
            (str(item.pk), f"{index}. {item.observation[:60]}")
            for index, item in enumerate(items, 1)
        ]
        second = choices + [
            (key, f"Pin · {pin.design.title} · {pin.design.viewport_width}px")
            for key, pin in pins.items()
        ]
        super().__init__(
            data, initial={"first": choices[0][0], "second": second[1][0], "region": "saved"}
        )
        self.fields["first"].choices = choices
        self.fields["second"].choices = second

    def clean(self):
        data = super().clean()
        if data.get("first") and data.get("first") == data.get("second"):
            self.add_error("second", "Choose two different screenshots.")
        if data.get("region") == "changes" and data.get("second", "").startswith("pin-"):
            self.add_error("region", "Choose two private uploads to map changes.")
        return data


def region_view(region):
    label = dict(REGIONS)[region]
    if region == "whole":
        return {"label": label, "origin": None}
    row, col = divmod([key for key, _ in REGIONS].index(region) - 1, 3)
    return {"label": label, "origin": f"{col * 50}% {row * 50}%", "row": row, "col": col}


def pin_panel(brief, pin, selection):
    note = brief.pinnote_set.filter(pin=pin).first()
    replaced = bool(note and note.image_hash != image_hash(pin.design))
    if replaced:
        note = None
    saved = note.region if note else "whole"
    return {
        "pin": pin,
        "item": note,
        "replaced": replaced,
        **region_view(saved if selection == "saved" else selection),
    }


def cell_box(size, row, col):
    w, h = size
    return col * w // 3, row * h // 3, (col + 1) * w // 3, (row + 1) * h // 3


def change_share(delta):
    """Report exact endpoints, never round a small change down to zero."""
    changed = sum(delta.histogram()[24:])
    total = delta.width * delta.height
    percentage = round(100 * changed / total)
    if changed and percentage == 0:
        return "<1%"
    if changed < total and percentage == 100:
        return ">99%"
    return f"{percentage}%"


def preview_changes(first, second):
    """Compare only the normalized JPEGs of two validated project uploads."""
    with (
        Image.open(BytesIO(first.preview), formats=["JPEG"]) as left,
        Image.open(BytesIO(second.preview), formats=["JPEG"]) as right,
    ):
        if left.size != right.size:
            return {"cells": [], "different_sizes": True}
        red, green, blue = ImageChops.difference(left, right).split()
    delta = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    cells = []
    for index, (region, label) in enumerate(REGIONS[1:]):
        area = delta.crop(cell_box(delta.size, *divmod(index, 3)))
        cells.append({"region": region, "label": label, "share": change_share(area)})
    return {"cells": cells, "share": change_share(delta)}


def comparison_panel(item, selection):
    view = region_view(item.region if selection == "saved" else selection)
    palette = item.palette
    if view["origin"]:
        row, col = view["row"], view["col"]
        with Image.open(BytesIO(item.preview), formats=["JPEG"]) as preview:
            cell = preview.crop(cell_box(preview.size, row, col))
            palette = approximate_colors(cell)
    return {"item": item, "palette": palette, **view}


@markdown_exempt
@never_cache
@login_required
@require_GET
def compare(request, pk):
    brief = get_object_or_404(ProjectBrief, owner=request.user, pk=pk)
    items = list(brief.captures.only("id", "observation"))
    pins = {f"pin-{pin.pk}": pin for pin in visible_pins(brief, request.user)}
    if not items or (len(items) == 1 and not pins):
        messages.info(
            request, "Upload a screenshot and pin a reference or add a second screenshot."
        )
        return redirect("project_captures", pk=pk)
    form = ComparisonForm(request.GET or None, items=items, pins=pins)
    panels = []
    changes = None
    if not form.is_bound or form.is_valid():
        values = form.cleaned_data if form.is_bound else form.initial
        pin = pins.get(values["second"])
        selected = [UUID(values["first"])]
        if not pin:
            selected.append(UUID(values["second"]))
        # Load private previews only after validating their project membership.
        current = brief.captures.in_bulk(selected)
        if len(current) != len(selected):
            return redirect("project_captures", pk=pk)
        region = values["region"]
        if region == "changes" and not pin:
            changes = preview_changes(current[selected[0]], current[selected[1]])
            region = "whole"
        panels = [comparison_panel(current[key], region) for key in selected]
        if pin:
            panels.append(pin_panel(brief, pin, values["region"]))
    return render(
        request,
        "catalogue/compare.html",
        {
            "brief": brief,
            "form": form,
            "panels": panels,
            "changes": changes,
            "posthog_api_key": "",
            "sentry_config": None,
        },
    )
