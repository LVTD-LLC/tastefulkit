from unittest.mock import patch

import pytest

from apps.catalogue.context import design_context
from apps.catalogue.models import Design, SavedDesign, Tag
from apps.catalogue.retrieval import related_ids
from apps.catalogue.services import search_designs

pytestmark = pytest.mark.django_db


def reference(user, kind, title, source="example.org"):
    return Design.objects.create(
        submitted_by=user,
        title=title,
        kind=kind,
        source_url=f"https://{source}/",
        capture_status="ready",
        thumbnail="small.jpg",
        screenshot="full.jpg",
        fingerprint=str(Design.objects.count()),
    )


@pytest.mark.parametrize(
    ("query", "title", "wrong"),
    [
        (
            "cancel subscription confirmation",
            "Confirm cancellation of subscription",
            "Cancel subscription",
        ),
        ("change payment method", "Update payment method", "Payment methods"),
        ("upload CSV", "CSV upload", "CSV download"),
        ("map columns", "Column mapping", "Export columns"),
        ("empty dashboard", "Dashboard empty state", "Dashboard totals"),
        ("API key rotation", "Rotate API key", "API key list"),
        ("revoke API key", "Revoke API key", "New API key"),
        ("billing settings", "Billing preferences", "Invoice history"),
        ("add team member", "Add member", "Team directory"),
        ("invite teammate", "Team invitation", "Team list"),
        ("manage billing", "Billing settings", "Billing history"),
        ("payment method", "Payment methods", "Payment history"),
        ("cancel plan", "Cancel subscription", "Upgrade subscription"),
        ("delete account", "Account deletion", "Account settings"),
        ("CSV import", "Import CSV", "Export CSV"),
        ("CSV mapping", "Map CSV columns", "CSV upload"),
        ("no results", "No search results", "Search results"),
        ("onboarding checklist", "Onboarding checklist", "Team checklist"),
        ("billing settings", "Billing settings", "Billing plans"),
        ("API key creation", "Generate an API key", "API key list"),
        ("CSV mapping", "CSV column mapping", "CSV export"),
        ("empty state dashboard", "Dashboard — empty state", "Dashboard"),
        ("invite team", "Team invitation", "Team details"),
        ("cancel subscription", "Cancel your subscription", "Subscription details"),
    ],
)
def test_workflow_requires_functional_evidence(user, query, title, wrong):
    reference(user, "dashboard", wrong)
    for kind in ("auth_form", "pricing_page", "ui_library", "landing_page"):
        reference(user, kind, title)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([], "text")
        correct = reference(user, "dashboard", title)
        assert search_designs(query)[0] == [correct]
        assert search_designs(query, kind="pricing_page")[0] == []
        assert search_designs(query, saved_by=user)[0] == []
        SavedDesign.objects.create(user=user, design=correct)
        assert search_designs(query, saved_by=user)[0] == [correct]
        assert design_context(user, query, "", "any", 3)["references"][0]["id"] == str(correct.pk)
        correct.published = False
        correct.save()
        assert search_designs(query)[0] == []
        embed.assert_not_called()


def test_auth_aliases_exclude_substrings_and_incidental_mentions(user):
    reference(user, "footer", "Mailing-list signoff in Paris")
    signup = reference(user, "auth_form", "Create account")
    signup.tags.add(Tag.objects.create(name="sign-up"))
    signup.description = "Existing members can sign in instead."
    signup.save()
    SavedDesign.objects.create(user=user, design=signup)
    login = reference(user, "auth_form", "Passwordless access")
    login.tags.add(Tag.objects.create(name="sign-in"))
    for query in ("sign in", "log-in", "login", "passwordless sign in form"):
        assert search_designs(query)[0] == [login]
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(login.pk)
        ]
    assert search_designs("registration")[0] == [signup]


def test_visual_modifiers_and_source_diversity(user):
    reference(user, "ui_library", "Minimal pricing")
    reference(user, "pricing_page", "Dark plan comparison")
    different = reference(user, "pricing_page", "Minimal plans", "other.org")
    second = reference(user, "pricing_page", "Minimal tiers")
    first = reference(user, "pricing_page", "Minimal pricing")
    assert search_designs("minimal pricing")[0] == [first, different, second]
    assert search_designs("ui libraries")[0][0].kind == "ui_library"


def test_related_results_drop_weak_and_distant_matches():
    assert related_ids([(1, 1), (2, 0.91), (3, 0.88), (4, 0.78)], {1}) == [2, 3]
    assert related_ids([(2, 0.65)], set()) == []
    assert len(related_ids([(i, 0.9) for i in range(100)], set())) == 48


@pytest.mark.parametrize(
    ("query", "kind", "title", "wrong"),
    [
        ("dark hero section", "hero", "Dark hero", "Light hero"),
        ("create an account", "auth_form", "Sign up", "Sign in"),
        ("log into account", "auth_form", "Login", "Create account"),
        ("sign in using github", "auth_form", "GitHub login", "Login"),
        ("two-factor authentication", "auth_form", "2FA setup", "Email verification"),
        ("verify email address", "auth_form", "Email verification", "Verify phone number"),
        ("send password reset link", "auth_form", "Request password reset link", "Reset password"),
        ("forgot password", "auth_form", "Forgot password", "Sign in"),
        ("password reset", "auth_form", "Reset your password", "Create account"),
        ("2FA verification", "auth_form", "Two-factor verification", "Verify email"),
        ("two factor", "auth_form", "2FA code", "Email code"),
        ("verify email", "auth_form", "Verify email", "Verify phone"),
        ("minimalist hero", "hero", "Minimalist headline", "Dense headline"),
        ("pricing toggle", "pricing_page", "Monthly yearly toggle", "Plans"),
        ("sign in with Google", "auth_form", "Google login", "Google sign up"),
    ],
)
def test_specific_screen_search(user, query, kind, title, wrong):
    reference(user, "ui_library", title)
    correct = reference(user, kind, title)
    reference(user, kind, wrong)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([correct], "text")
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(correct.pk)
        ]
        embed.assert_not_called()


def test_descriptions_cannot_supply_actions_or_outrank_direct_style_matches(user):
    exact = reference(user, "pricing_page", "Minimal plans")
    fallback = reference(user, "pricing_page", "Annual plans", "other.org")
    fallback.description = "Minimal page without a toggle"
    fallback.save()
    assert search_designs("minimal pricing")[0] == [exact, fallback]
    assert search_designs("pricing toggle")[0] == []
    login = reference(user, "auth_form", "Email login")
    login.description = "No Google option"
    login.save()
    assert search_designs("Google login")[0] == []


def test_action_evidence_cannot_come_from_description(user):
    listing = reference(user, "dashboard", "API keys")
    listing.description = "Revoke or rotate API keys from the settings page."
    listing.save()
    for task in ("API key rotation", "revoke API key"):
        assert search_designs(task) == ([], "text")
        assert not design_context(user, task, "", "any", 3)["references"]


def test_navbar_is_a_navigation_query(user):
    nav = reference(user, "navigation", "Header")
    reference(user, "ui_library", "Desktop navbar")
    assert search_designs("desktop navbar") == ([nav], "text")
    assert search_designs("mobile nav bar") == ([], "text")


def test_capture_width_overrides_incidental_mobile_mentions(user):
    desktop = reference(user, "navigation", "Mobile menu")
    desktop.description = "Reduces to a mobile menu on smaller screens."
    desktop.viewport_width = 768
    desktop.save()
    mobile = reference(user, "navigation", "Compact header")
    mobile.viewport_width = 767
    mobile.save()
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs("mobile navigation")[0] == [mobile]
        assert search_designs("desktop navigation")[0] == [desktop]
        assert search_designs("mobile desktop navigation")[0] == []
        assert design_context(user, "mobile navigation", "", "desktop", 3)["references"] == []
        assert design_context(user, "mobile navigation", "", "any", 3)["references"][0][
            "id"
        ] == str(mobile.pk)
        embed.assert_not_called()
