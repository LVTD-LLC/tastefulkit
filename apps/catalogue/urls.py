from django.urls import path

from apps.catalogue import (
    arena_views,
    briefs,
    captures,
    flow_views,
    libraries,
    skills,
    social,
    views,
)

urlpatterns = [
    path("briefs/<uuid:pk>/sharing/", briefs.sharing, name="project_sharing"),
    path("briefs/<uuid:pk>/captures/compare/", captures.compare, name="compare_captures"),
    path("briefs/<uuid:pk>/captures/", captures.gallery, name="project_captures"),
    path("briefs/<uuid:pk>/captures/<uuid:capture_id>/", captures.gallery, name="edit_capture"),
    path(
        "briefs/<uuid:pk>/captures/<uuid:capture_id>/image/", captures.image, name="capture_image"
    ),
    path("briefs/<uuid:pk>/pins/<int:pin_id>/", briefs.annotate, name="pin_note"),
    path("briefs/", briefs.editor, name="project_briefs"),
    path("briefs/<uuid:pk>/", briefs.editor, name="project_brief"),
    path("flows/", flow_views.directory, name="product_flows"),
    path("flows/<uuid:pk>/", flow_views.detail, name="product_flow"),
    path("ai-skills/", skills.directory, name="ai_skills"),
    path("ai-skills/<uuid:pk>/", skills.detail, name="ai_skill_detail"),
    path("ui-libraries/", libraries.directory, name="ui_libraries"),
    path("ui-libraries/<uuid:pk>/", libraries.detail, name="ui_library_detail"),
    path("arena/", arena_views.voting_arena, name="voting_arena"),
    path("arena/vote/", arena_views.vote, name="arena_vote"),
    path("arena/revisit/", arena_views.revisit_skipped, name="arena_revisit"),
    path("rankings/", arena_views.rankings, name="design_rankings"),
    path("rankings/reset/", arena_views.reset_taste, name="reset_taste"),
    path("explore/", views.library, name="library"),
    path("design-md/", views.design_md_examples, name="design_md_examples"),
    path("login-page-examples/", views.login_page_examples, name="login_page_examples"),
    path("website-footer-examples/", views.website_footer_examples, name="website_footer_examples"),
    path("designs/<uuid:pk>/social.png", social.design_social_image, name="design_social_image"),
    path("designs/<uuid:pk>/", views.detail, name="design_detail"),
    path("designs/<uuid:pk>/DESIGN.md", views.design_markdown, name="design_markdown"),
    path("saves/<int:pk>/taste/", views.save_taste, name="save_taste"),
    path("designs/<uuid:pk>/save/", views.save_design, name="save_design"),
]
