from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html_join

from apps.catalogue.models import AISkill, Design, ProductFlow, SavedDesign, Site, Tag, UILibrary


@admin.register(Design)
class DesignAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "site", "capture_status", "published", "created_at"]
    list_filter = ["kind", "capture_status", "published"]
    search_fields = ["title", "source_url", "description", "receipt__key"]
    autocomplete_fields = ["site"]
    readonly_fields = [
        "id",
        "title",
        "description",
        "industry",
        "tags",
        "design_markdown",
        "submitted_by",
        "fingerprint",
        "capture_provenance",
        "source_url",
        "kind",
        "selector",
        "viewport_width",
        "screenshot",
        "thumbnail",
        "video",
        "motion_notes",
        "video_duration",
        "video_width",
        "video_height",
        "capture_status",
        "embedding",
        "embedding_model",
        "capture_error",
        "embedding_error",
        "captured_at",
        "processing_at",
        "created_at",
        "updated_at",
    ]

    @admin.display(description="Capture key · platform · state · rights basis")
    def capture_provenance(self, obj):
        receipt = getattr(obj, "receipt", None)
        if receipt:
            return " · ".join([receipt.key, receipt.platform, receipt.state, receipt.rights_basis])
        return None

    def has_add_permission(self, request):
        return False  # Complete prepared designs enter only through the admin POST.


admin.site.register(Tag)
admin.site.register(SavedDesign)


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ["name", "url"]
    search_fields = ["name", "url"]
    readonly_fields = ["url"]

    def has_add_permission(self, request):
        return False


@admin.register(UILibrary)
class UILibraryAdmin(admin.ModelAdmin):
    list_display = ["design", "website_url", "github_url", "pricing_checked_at"]
    search_fields = ["design__title", "website_url", "github_url"]
    readonly_fields = [
        "design",
        "website_url",
        "github_url",
        "frameworks",
        "notes",
        "pricing",
        "pricing_url",
        "pricing_checked_at",
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AISkill)
class AISkillAdmin(admin.ModelAdmin):
    list_display = ["name", "source_url", "published", "checked_at"]
    list_filter = ["published"]
    search_fields = ["name", "source_url", "description"]
    readonly_fields = [field.name for field in AISkill._meta.fields if field.name != "published"]

    def has_add_permission(self, request):
        return False


class FlowModerationForm(forms.ModelForm):
    reviewed_revision = forms.IntegerField(widget=forms.HiddenInput)

    class Meta:
        model = ProductFlow
        fields = ["published"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["reviewed_revision"] = self.instance.revision

    def clean_reviewed_revision(self):
        revision = self.cleaned_data["reviewed_revision"]
        if revision != self.instance.revision:
            raise forms.ValidationError("Flow changed. Reload and review the new revision.")
        return revision


@admin.register(ProductFlow)
class ProductFlowAdmin(admin.ModelAdmin):
    form = FlowModerationForm
    list_display = ["title", "site", "platform", "revision", "published"]
    list_filter = ["platform", "published"]
    readonly_fields = [
        field.name for field in ProductFlow._meta.fields if field.name != "published"
    ] + ["review_links"]

    @admin.display(description="Review each screen before publishing")
    def review_links(self, obj):
        return format_html_join(
            " ",
            '<a href="{}">{}. {} ({})</a>',
            (
                (
                    reverse("design_detail", args=[step["design_id"]]),
                    i,
                    step["pattern"],
                    step["state"],
                )
                for i, step in enumerate(obj.steps, 1)
            ),
        )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        ProductFlow.objects.filter(pk=obj.pk, revision=obj.revision).update(
            published=obj.published, updated_at=timezone.now()
        )
