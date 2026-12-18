import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse


class Tag(models.Model):
    name = models.SlugField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Site(models.Model):
    """Optional source identity shared by pages and isolated components."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    url = models.URLField(max_length=2048, unique=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Design(models.Model):
    class Kind(models.TextChoices):
        UI_LIBRARY = "ui_library", "UI library"
        LANDING = "landing_page", "Landing page"
        PRICING = "pricing_page", "Pricing page"
        HERO = "hero", "Hero"
        CTA = "cta", "Call to action"
        AUTH_FORM = "auth_form", "Auth form"
        BLOG = "blog", "Blog"
        NAVIGATION = "navigation", "Navigation"
        FOOTER = "footer", "Footer"
        DASHBOARD = "dashboard", "Dashboard"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PENDING = "pending", "Queued"
        PROCESSING = "processing", "Capturing"
        READY = "ready", "Ready"
        FAILED = "failed", "Needs attention"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    fingerprint = models.CharField(max_length=64, unique=True, editable=False)
    title = models.CharField(max_length=160)
    source_url = models.URLField(max_length=2048)
    site = models.ForeignKey(
        Site, null=True, blank=True, on_delete=models.SET_NULL, related_name="designs"
    )
    description = models.TextField(max_length=5000)
    kind = models.CharField(
        max_length=30, choices=Kind.choices, default=Kind.LANDING, db_index=True
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="designs")
    industry = models.CharField(max_length=60, blank=True, db_index=True)
    selector = models.CharField(max_length=200, blank=True)
    viewport_width = models.PositiveIntegerField(default=1440)
    bundle_version = models.UUIDField(null=True, editable=False)
    screenshot = models.ImageField(upload_to="designs/screenshots/", blank=True)
    thumbnail = models.ImageField(upload_to="designs/thumbnails/", blank=True)
    video = models.FileField(upload_to="designs/videos/", blank=True)
    motion_notes = models.TextField(max_length=5000, blank=True)
    video_width = models.PositiveIntegerField(null=True, blank=True)
    video_height = models.PositiveIntegerField(null=True, blank=True)
    video_duration = models.FloatField(null=True, blank=True)
    capture_status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    capture_error = models.CharField(max_length=200, blank=True)
    design_markdown = models.TextField(blank=True)
    review_summary = models.CharField(max_length=600, blank=True, db_default="", editable=False)
    embedding = models.JSONField(default=list, blank=True)
    embedding_model = models.CharField(max_length=100, blank=True)
    embedding_error = models.CharField(max_length=200, blank=True)
    published = models.BooleanField(default=True, db_index=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    captured_at = models.DateTimeField(null=True, blank=True)
    processing_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "id"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        route = "ui_library_detail" if self.kind == self.Kind.UI_LIBRARY else "design_detail"
        return reverse(route, args=[self.pk])


class SavedDesign(models.Model):
    # NULL keeps the original save-date reset rule until an explicit preference.
    taste_generation = models.PositiveIntegerField(null=True, editable=False)
    taste_paused = models.BooleanField(default=False, db_default=False, editable=False)
    bundle_version = models.UUIDField(null=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    design = models.ForeignKey(Design, on_delete=models.CASCADE, related_name="saves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "design"], name="unique_saved_design")
        ]

    def __str__(self):
        return f"{self.user_id}: {self.design_id}"


class ArenaState(models.Model):
    """Singleton lock: ballot order and Elo updates share one transaction."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)

    def __str__(self):
        return "Arena write lock"


class TasteProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    generation = models.PositiveIntegerField(default=0)
    reset_at = models.DateTimeField(null=True, blank=True)
    rate_window = models.DateTimeField(null=True, blank=True)
    rate_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Taste profile {self.user_id}"


class ArenaGuest(models.Model):
    """Opaque browser-session identity; no account or personal taste profile."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rate_window = models.DateTimeField(null=True, blank=True)
    rate_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return "Arena guest"


class ArenaBallot(models.Model):
    # UUID snapshots retain replay after catalogue deletion; no source/user content.
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    guest = models.ForeignKey(ArenaGuest, null=True, on_delete=models.SET_NULL)
    generation = models.PositiveIntegerField(default=0)
    version_a = models.UUIDField(null=True, editable=False)
    design_a = models.UUIDField()
    version_b = models.UUIDField(null=True, editable=False)
    design_b = models.UUIDField()
    winner = models.UUIDField()
    global_counted = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(user__isnull=True) | models.Q(guest__isnull=True),
                name="arena_single_voter_type",
            ),
            models.UniqueConstraint(
                fields=["guest", "design_a", "design_b"], name="arena_one_guest_pair"
            ),
            models.CheckConstraint(
                condition=models.Q(design_a__lt=models.F("design_b")), name="arena_ordered_pair"
            ),
            models.CheckConstraint(
                condition=models.Q(winner=models.F("design_a"))
                | models.Q(winner=models.F("design_b")),
                name="arena_winner_in_pair",
            ),
            models.UniqueConstraint(
                fields=["user", "generation", "design_a", "design_b"],
                name="arena_one_personal_pair",
            ),
            models.UniqueConstraint(
                fields=["user", "design_a", "design_b"],
                condition=models.Q(global_counted=True),
                name="arena_one_global_pair",
            ),
        ]
        indexes = [models.Index(fields=["user", "generation"], name="arena_personal_history")]

    def __str__(self):
        return f"Arena ballot {self.pk}"


class DesignRating(models.Model):
    # Historical opponents remain replayable when references are deleted.
    design_id = models.UUIDField(primary_key=True)
    score = models.FloatField(default=1000)
    comparisons = models.PositiveIntegerField(default=0)
    wins = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"Rating {self.design_id}"


class UILibrary(models.Model):
    """Library-specific editorial metadata; Design owns assets, visibility and ballots."""

    design = models.OneToOneField(
        Design, primary_key=True, on_delete=models.CASCADE, related_name="ui_library"
    )
    website_url = models.URLField(max_length=2048, blank=True)
    github_url = models.URLField(max_length=2048, blank=True)
    frameworks = models.JSONField(default=list, blank=True)
    notes = models.TextField(max_length=10000, blank=True)
    pricing = models.JSONField(default=list, blank=True)
    pricing_url = models.URLField(max_length=2048, blank=True)
    pricing_checked_at = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.design.title


class AISkill(models.Model):
    """Editorial directory entries, not executable code or visual arena references."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=160)
    source_url = models.URLField(max_length=2048, unique=True)
    website_url = models.URLField(max_length=2048, blank=True)
    repository_url = models.URLField(max_length=2048, blank=True)
    description = models.TextField(max_length=5000)
    notes = models.TextField(max_length=10000, blank=True)
    installation = models.TextField(max_length=10000, blank=True)
    compatible_agents = models.JSONField(default=list, blank=True)
    tags = models.JSONField(default=list, blank=True)
    license = models.CharField(max_length=160, blank=True)
    checked_at = models.DateField(null=True, blank=True)
    github_stars = models.PositiveBigIntegerField(null=True, blank=True)
    github_stars_checked_at = models.DateTimeField(null=True, blank=True)
    skills_sh_url = models.URLField(max_length=2048, blank=True)
    skills_sh_installs = models.PositiveBigIntegerField(null=True, blank=True)
    skills_sh_installs_checked_at = models.DateTimeField(null=True, blank=True)
    published = models.BooleanField(default=True, db_index=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("ai_skill_detail", args=[self.pk])


class ProductFlow(models.Model):
    """Versioned editorial manifest; a missing or changed capture invalidates the whole flow."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=160)
    objective = models.CharField(max_length=400)
    platform = models.CharField(max_length=24)
    site = models.ForeignKey(Site, null=True, on_delete=models.SET_NULL)
    steps = models.JSONField()
    rights_basis = models.CharField(max_length=24)
    revision = models.PositiveIntegerField(default=1)
    published = models.BooleanField(default=False, db_index=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "id"]

    def __str__(self):
        return self.title


class CaptureReceipt(models.Model):
    """Private, immutable provenance for an independently reviewed screen state."""

    design = models.OneToOneField(
        Design, primary_key=True, on_delete=models.CASCADE, related_name="receipt"
    )
    key = models.SlugField(max_length=100, unique=True)
    platform = models.CharField(max_length=24)
    state = models.CharField(max_length=24)
    rights_basis = models.CharField(max_length=24)
    digest = models.CharField(max_length=64)
    screenshot_digest = models.CharField(max_length=64)

    def __str__(self):
        return self.key


class ProjectBrief(models.Model):
    """Private, user-authored guidance. Not catalogue content or ranking input."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    project = models.SlugField(max_length=48)
    prefer = models.TextField(max_length=600, blank=True)
    avoid = models.TextField(max_length=600, blank=True)
    pins = models.ManyToManyField(SavedDesign, blank=True)
    share_mcp = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "project"], name="unique_owner_brief")
        ]
        ordering = ["project"]

    def __str__(self):
        return str(self.pk)


FEEDBACK_CHOICES = [("", "Observation only")] + [
    (f"{direction}:{trait}", f"{direction.title()} · {trait}")
    for direction in ("keep", "change")
    for trait in ("layout", "density", "spacing", "typography", "color", "motion", "interaction")
]


class PinNote(models.Model):
    """One optional region observation per saved reference per brief."""

    brief = models.ForeignKey(ProjectBrief, on_delete=models.CASCADE)
    pin = models.ForeignKey(SavedDesign, on_delete=models.CASCADE)
    feedback = models.CharField(
        max_length=24, choices=FEEDBACK_CHOICES, blank=True, db_default="", default=""
    )
    observation = models.TextField(max_length=400)
    region = models.CharField(max_length=16)
    image_hash = models.CharField(max_length=64)
    share_mcp = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["brief", "pin"], name="unique_brief_pin_note")
        ]

    def __str__(self):
        return str(self.pk)


class PrivateCapture(models.Model):
    """Small normalized previews stay in Postgres, never catalogue storage."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    brief = models.ForeignKey(ProjectBrief, on_delete=models.CASCADE, related_name="captures")
    preview = models.BinaryField()
    palette = models.JSONField(default=list)
    feedback = models.CharField(
        max_length=24, choices=FEEDBACK_CHOICES, blank=True, db_default="", default=""
    )
    observation = models.TextField(max_length=400)
    region = models.CharField(max_length=16, default="whole")
    share_mcp = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "pk"]

    def __str__(self):
        return str(self.pk)
