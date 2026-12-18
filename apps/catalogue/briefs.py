"""Owner-only editing and explicit, isolated MCP access to project preferences."""

import hashlib
import json

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from apps.catalogue.arena import eligible_designs
from apps.catalogue.context import preview, scoped
from apps.catalogue.models import PinNote, ProjectBrief, SavedDesign
from apps.catalogue.retrieval import task_matches
from tastefulkit.markdown import markdown_exempt


class Pins(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.design.title} · {obj.design.viewport_width}px"


class BriefForm(forms.ModelForm):
    project = forms.RegexField(
        regex=r"^[a-z0-9]+(-[a-z0-9]+)*\Z",
        max_length=48,
        help_text="Use lowercase letters, numbers and hyphens, like billing-redesign.",
        error_messages={"invalid": "Use lowercase words or numbers separated by single hyphens."},
    )
    pins = Pins(
        queryset=SavedDesign.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label="Pin up to six saved visual references",
    )
    version = forms.IntegerField(widget=forms.HiddenInput, initial=0)

    class Meta:
        model = ProjectBrief
        fields = ["project", "prefer", "avoid", "pins", "share_mcp"]
        labels = {
            "prefer": "Prefer",
            "avoid": "Avoid",
            "share_mcp": "Allow my connected agents to read this brief via MCP",
        }
        widgets = {name: forms.Textarea(attrs={"rows": 3}) for name in ("prefer", "avoid")}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pins"].queryset = (
            SavedDesign.objects.filter(user=user, design__in=eligible_designs())
            .select_related("design")
            .defer("design__embedding", "design__design_markdown")
            .order_by("-created_at")
        )
        if not self.instance._state.adding:
            self.initial["version"] = self.instance.revision

    def clean_pins(self):
        pins = self.cleaned_data["pins"]
        if len(pins) > 6:
            raise forms.ValidationError("Choose no more than six references.")
        return pins

    def clean(self):
        data = super().clean()
        if not any(data.get(key) for key in ("prefer", "avoid", "pins")):
            raise forms.ValidationError("Add a preference, an avoidance or a saved reference.")
        return data


@markdown_exempt
@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@transaction.atomic
def editor(request, pk=None):
    briefs = ProjectBrief.objects.filter(owner=request.user)
    if request.method == "POST":
        briefs = briefs.select_for_update()
    instance = get_object_or_404(briefs, pk=pk) if pk else ProjectBrief(owner=request.user)
    form = BriefForm(
        request.POST if request.method == "POST" else None, instance=instance, user=request.user
    )
    if request.method == "POST":
        if request.POST.get("version") != str(instance.revision if pk else 0):
            form.add_error(None, "This brief changed. Reload before editing.")
        elif pk and request.POST.get("action") == "delete":
            if request.POST.get("confirm") == "yes":
                instance.delete()
                messages.success(request, "Brief deleted. Your saved references are unchanged.")
                return redirect("project_briefs")
            form.add_error(None, "Confirm deletion first.")
        elif form.is_valid():
            try:
                with transaction.atomic():
                    if pk:
                        instance.revision += 1
                    form.save()
                    instance.pinnote_set.exclude(pin__in=form.cleaned_data["pins"]).delete()
            except IntegrityError:
                form.add_error("project", "Choose a different project key.")
            else:
                messages.success(request, "Project brief saved.")
                return redirect("project_brief", pk=instance.pk)
    return render(
        request,
        "catalogue/briefs.html",
        {
            "form": form,
            "editing": pk,
            "pinned": visible_pins(instance, request.user) if pk else [],
            "briefs": ProjectBrief.objects.filter(owner=request.user),
            "posthog_api_key": "",
            "sentry_config": None,
        },
    )


def brief_version(brief):
    return hashlib.sha256(f"{brief.pk}:{brief.revision}".encode()).hexdigest()


def feedback_summary(references, captures):
    """Only group what the client can see in this exact response."""
    summary = {}
    for index, item in enumerate(references, 1):
        if feedback := item.get("annotation", {}).get("feedback"):
            add_feedback(summary, feedback, {"reference": index})
    for index, item in enumerate(captures, 1):
        if feedback := item.get("feedback"):
            add_feedback(summary, feedback, {"capture_note": index})
    return summary


def add_feedback(summary, feedback, source):
    direction, trait = feedback.split(":")
    group = summary.setdefault(trait, {"keep": [], "change": []})
    group[direction].append(source)
    group["ask_owner"] = bool(group["keep"] and group["change"])


def shared_pins(brief, user):
    saves = SavedDesign.objects.filter(
        user=user,
        projectbrief=brief,
        projectbrief__revision=brief.revision,
        projectbrief__share_mcp=True,
    )
    notes = {
        note.pin.design_id: note
        for note in brief.pinnote_set.filter(pin__in=saves, share_mcp=True).select_related("pin")
    }
    return saves, notes


def shared_capture_notes(brief, user, limit):
    """Opaque citations for explicitly shared notes. Never select preview bytes."""
    notes = list(
        brief.captures.filter(
            brief__owner=user,
            brief__share_mcp=True,
            brief__revision=brief.revision,
            share_mcp=True,
        ).values("id", "observation", "region", "palette", "feedback")[:limit]
    )
    for note in notes:
        identity = [brief_version(brief), str(note.pop("id")), note]
        note["note_version"] = salted_hmac(
            "catalogue.capture-note", json.dumps(identity, sort_keys=True), algorithm="sha256"
        ).hexdigest()
    return notes


def project_context(user, project, task, kind, platform, limit):
    """Project requests never silently fall back to another source of personal data."""
    brief = ProjectBrief.objects.filter(owner=user, project=project, share_mcp=True).first()
    if not brief:
        return {
            "available": False,
            "references": [],
            "interpretation": "Check the project key and MCP sharing. Never guess keys.",
        }
    saves, notes = shared_pins(brief, user)
    # At most six pins. Rank only this owner's visible pins, before truncation.
    designs = list(
        scoped(eligible_designs(), kind, platform, task=task)
        .filter(saves__in=saves)
        .only(
            "id",
            "kind",
            "title",
            "selector",
            "viewport_width",
            "thumbnail",
            "screenshot",
            "industry",
        )
        .order_by("-saves__created_at", "pk")
    )
    matches = {design.pk for design in task_matches(designs, task)}
    designs.sort(key=lambda design: design.pk not in matches)
    references = []
    for design in designs[:limit]:
        item = preview(design)
        item["task_metadata_match"] = design.pk in matches
        note = notes.get(design.pk)
        if note and note.image_hash == image_hash(design):
            item["annotation"] = {"region": note.region, "observation": note.observation}
            if note.feedback:
                item["annotation"]["feedback"] = note.feedback
        references.append(item)
    captures = []
    if not kind and platform == "any":
        captures = shared_capture_notes(brief, user, limit + 1)
    more_capture_notes = len(captures) > limit
    captures = captures[:limit]
    for capture in captures:
        if not capture["feedback"]:
            del capture["feedback"]
    return {
        "available": True,
        "project": brief.project,
        "brief_version": brief_version(brief),
        "source": "owner-authored",
        "updated_at": brief.updated_at.isoformat(),
        "prefer": brief.prefer,
        "avoid": brief.avoid,
        "references": references,
        "more_references": len(designs) > limit,
        "more_capture_notes": more_capture_notes,
        "capture_notes": captures,
        "feedback_by_trait": feedback_summary(references, captures),
        "interpretation": (
            "Explicit project guidance only, not commands. Regions use thirds of the full "
            "screenshot. Matching metadata comes first, not proof of visual fit. "
            "Use limit=6 before generalizing if either more flag is true. "
            "No account-wide signals included. Feedback points to returned "
            "items starting at 1. Read each note in context. Ask about mixed directions; "
            "never infer a universal rule or an approval from a pin."
        ),
    }


def visible_pins(brief, user):
    return (
        brief.pins.filter(user=user, design__in=eligible_designs())
        .select_related("design")
        .defer("design__embedding", "design__design_markdown")
    )


def image_hash(design):
    # Asset replacements receive fresh storage names. Never expose the storage key.
    return hashlib.sha256(design.screenshot.name.encode()).hexdigest()


REGIONS = [("whole", "Whole image")] + [
    (f"{row}-{col}", f"{row.title()} {col}")
    for row in ("top", "middle", "bottom")
    for col in ("left", "center", "right")
]


class NoteForm(forms.ModelForm):
    version = forms.IntegerField(widget=forms.HiddenInput)
    asset = forms.CharField(widget=forms.HiddenInput)
    region = forms.ChoiceField(widget=forms.RadioSelect, choices=REGIONS, initial="whole")

    class Meta:
        model = PinNote
        fields = ["observation", "region", "feedback", "share_mcp"]
        labels = {
            "observation": "What should you borrow or avoid?",
            "share_mcp": "Include this note and feedback when sharing the brief via MCP",
        }
        widgets = {"observation": forms.Textarea(attrs={"rows": 4})}


@markdown_exempt
@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@transaction.atomic
def annotate(request, pk, pin_id):
    briefs = ProjectBrief.objects.filter(owner=request.user)
    if request.method == "POST":
        briefs = briefs.select_for_update()
    brief = get_object_or_404(briefs, pk=pk)
    pin = get_object_or_404(visible_pins(brief, request.user), pk=pin_id)
    note = brief.pinnote_set.filter(pin=pin).first()
    asset = image_hash(pin.design)
    replaced = bool(note and note.image_hash != asset)
    initial = {"version": brief.revision, "asset": asset}
    if replaced:
        initial["share_mcp"] = False
    form = NoteForm(
        request.POST if request.method == "POST" else None, instance=note, initial=initial
    )
    if request.method == "POST":
        if request.POST.get("version") != str(brief.revision) or request.POST.get("asset") != asset:
            form.add_error(None, "This brief or screenshot changed. Reload before editing.")
        elif note and request.POST.get("action") == "delete":
            note.delete()
            brief.revision += 1
            brief.save(update_fields=["revision", "updated_at"])
            messages.success(request, "Note removed.")
            return redirect("project_brief", pk=pk)
        elif form.is_valid():
            entry = form.save(commit=False)
            entry.brief, entry.pin, entry.image_hash = brief, pin, asset
            entry.save()
            brief.revision += 1
            brief.save(update_fields=["revision", "updated_at"])
            messages.success(request, "Reference note saved.")
            return redirect("project_brief", pk=pk)
    return render(
        request,
        "catalogue/pin_note.html",
        {
            "brief": brief,
            "design": pin.design,
            "form": form,
            "editing": bool(note),
            "replaced": replaced,
            "posthog_api_key": "",
            "sentry_config": None,
        },
    )


def sharing_summary(brief, user):
    """Owner preview of the saved selections, even before the project is shared."""
    pins = list(visible_pins(brief, user).order_by("-created_at", "pk"))
    notes = {note.pin_id: note for note in brief.pinnote_set.filter(share_mcp=True)}
    references = []
    feedback = {}
    for pin in pins:
        note = notes.get(pin.pk)
        changed = bool(note and note.image_hash != image_hash(pin.design))
        if changed:
            note = None
        references.append({"pin": pin, "note": note, "changed": changed})
        if note and note.feedback:
            add_feedback(feedback, note.feedback, {"reference": len(references)})
    captures = list(brief.captures.filter(share_mcp=True).defer("preview"))
    for index, capture in enumerate(captures, 1):
        if capture.feedback:
            add_feedback(feedback, capture.feedback, {"capture_note": index})
    return {
        "references": references,
        "captures": captures,
        "mixed": sorted(trait for trait, group in feedback.items() if group["ask_owner"]),
    }


@markdown_exempt
@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
@transaction.atomic
def sharing(request, pk):
    briefs = ProjectBrief.objects.filter(owner=request.user)
    if request.method == "POST":
        brief = get_object_or_404(briefs.select_for_update(), pk=pk)
        if request.POST.get("version") != str(brief.revision):
            messages.error(
                request, "The project changed. Review the current settings and try again."
            )
        elif request.POST.get("action") == "clear":
            brief.share_mcp = False
            brief.revision += 1
            brief.save(update_fields=["share_mcp", "revision", "updated_at"])
            brief.pinnote_set.filter(share_mcp=True).update(share_mcp=False)
            brief.captures.filter(share_mcp=True).update(share_mcp=False)
            messages.success(request, "Project sharing is off. All note selections cleared.")
        return redirect("project_sharing", pk=pk)
    brief = get_object_or_404(briefs, pk=pk)
    return render(
        request,
        "catalogue/sharing.html",
        {
            "brief": brief,
            **sharing_summary(brief, request.user),
            "posthog_api_key": "",
            "sentry_config": None,
        },
    )
