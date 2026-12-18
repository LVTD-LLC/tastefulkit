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
        ("notification settings", "Notification preferences", "Notification feed"),
        ("notifications preferences", "Notifications settings", "Account preferences"),
        ("manage notifications", "Notification settings", "Manage team"),
        ("account settings", "Account preferences", "Account activation"),
        ("security settings", "Security settings", "Privacy settings"),
        ("privacy settings", "Privacy settings", "Security settings"),
        ("workspace settings", "Workspace settings", "Workspace switcher"),
        ("user settings", "User settings", "User directory"),
        ("email preferences", "Email preferences", "Verify email"),
        ("search results page", "Search results", "Recent searches"),
        ("search result filters", "Filter search results", "Search results"),
        ("transaction history", "Transaction history", "Transaction details"),
        ("payment history", "Payment history", "Payment methods"),
        ("order history", "Order history", "Order confirmation"),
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


@pytest.mark.parametrize(
    ("query", "kind", "title", "wrong"),
    [
        ("choose a new password", "auth_form", "Set a new password", "Request password reset"),
        ("email verified", "auth_form", "Email verified", "Verify email"),
        ("verify code", "auth_form", "Verify code", "Send code"),
        ("invalid password", "auth_form", "Invalid password", "New password"),
        ("two factor setup", "auth_form", "Two-factor set up", "Two-factor challenge"),
        ("enter one time code", "auth_form", "Enter one-time code", "Send one-time code"),
        ("expired magic link", "auth_form", "Magic link expired", "Magic link sent"),
        ("magic link sent", "auth_form", "Magic link sent", "Magic link expired"),
        ("invitation sent", "dashboard", "Invitation sent", "Invite member"),
        ("accept invite", "dashboard", "Accept invitation", "Send invitation"),
        ("invite expired", "dashboard", "Expired invitation", "Pending invitation"),
        ("resend invite", "dashboard", "Resend invitation", "Send invite"),
        ("revoke invite", "dashboard", "Revoke invitation", "Invite sent"),
        ("API key created", "dashboard", "API key created", "Create API key"),
        ("subscription canceled", "dashboard", "Subscription cancelled", "Cancel subscription"),
        ("payment declined", "dashboard", "Payment declined", "Payment methods"),
        ("expired card", "dashboard", "Card expired", "Change card"),
        ("invoice paid", "dashboard", "Paid invoice", "Invoice not paid"),
        ("unpaid invoice", "dashboard", "Invoice not yet paid", "Paid invoice"),
        ("email verified", "auth_form", "Email verified", "Email not verified"),
        ("email not verified", "auth_form", "Unverified email", "Verified email"),
        ("2FA setup", "auth_form", "Set up two factor authentication", "2FA challenge"),
        ("CSV validation errors", "dashboard", "CSV validation errors", "CSV preview"),
        ("CSV import complete", "dashboard", "CSV import complete", "Import CSV"),
        ("empty data table", "dashboard", "Empty data table", "Data table"),
        ("loading table", "dashboard", "Loading table", "Data table"),
        ("retry upload", "dashboard", "Retry upload", "Upload file"),
        ("connect integration", "dashboard", "Connect integration", "Integration settings"),
        ("workspace created", "dashboard", "Workspace created", "Create workspace"),
        ("magic link", "auth_form", "Send magic link", "Send reset link"),
        ("login via single sign-on", "auth_form", "SSO sign in", "Email login"),
        (
            "enter verification code",
            "auth_form",
            "Enter verification code",
            "Resend verification code",
        ),
        ("MFA setup", "auth_form", "Setup multi-factor authentication", "MFA recovery"),
        ("one time password", "auth_form", "OTP", "New password"),
        ("account recovery", "auth_form", "Recover account", "Create account"),
        ("verify phone", "auth_form", "Phone verification", "Email verification"),
        ("reset password success", "auth_form", "Password reset success", "Reset password"),
        ("resend code", "auth_form", "Resend verification code", "Enter code"),
        ("sign out", "auth_form", "Logout", "Log in"),
        ("remove team member", "dashboard", "Remove member", "Add member"),
        ("invite pending", "dashboard", "Pending invitations", "Accept invitation"),
        ("workspace switcher", "dashboard", "Switch workspace", "Workspace settings"),
        ("assign role", "dashboard", "Assign roles", "Manage roles"),
        ("change permissions", "dashboard", "Update permission", "View permissions"),
        ("billing history", "dashboard", "Billing history", "Billing settings"),
        ("download invoice", "dashboard", "Download invoices", "Invoice list"),
        ("manage subscription", "dashboard", "Subscription settings", "Cancel subscription"),
        ("pause plan", "dashboard", "Pause subscription", "Cancel plan"),
        ("confirm cancellation", "dashboard", "Cancellation confirmation", "Cancel subscription"),
        ("trial expired", "dashboard", "Expired trial", "Trial offer"),
        ("add payment method", "dashboard", "Add payment methods", "Edit payment method"),
        ("payment failed", "dashboard", "Failed payment", "Payment method"),
        ("create workspace", "dashboard", "New workspace", "Workspace settings"),
        ("generate access token", "dashboard", "Create access token", "Access token list"),
        ("copy API key", "dashboard", "Copy API key", "New API key"),
        ("CSV preview", "dashboard", "Preview CSV", "Upload CSV"),
        ("export CSV", "dashboard", "CSV export", "Import CSV"),
        ("table filters", "dashboard", "Filter table", "Table sort"),
        ("profile settings", "dashboard", "Profile settings", "Team settings"),
        ("new project", "dashboard", "Create a project", "Project list"),
        ("compare plans", "pricing_page", "Plan comparison", "Annual plan"),
        ("enter a 6-digit code", "auth_form", "Enter six digit code", "Enter backup code"),
        ("authentication error", "auth_form", "Authentication error", "Authentication"),
        (
            "set up an authenticator app",
            "auth_form",
            "Set up authenticator app",
            "Authenticator app",
        ),
        ("log in via Microsoft", "auth_form", "Microsoft login", "Sign in without Microsoft"),
        ("SSO login with Okta", "auth_form", "Okta SSO login", "SSO login"),
        (
            "create a personal access token",
            "dashboard",
            "Generate personal access token",
            "Personal access token",
        ),
        ("copy API key to clipboard", "dashboard", "Copy API key", "Revoke API key"),
        ("remove a user", "dashboard", "Remove user", "Remove team"),
        ("switch between workspaces", "dashboard", "Workspace switcher", "New workspace"),
        ("edit billing details", "dashboard", "Edit billing details", "Billing details"),
        ("payment unsuccessful", "dashboard", "Payment failed", "Payment complete"),
        ("update credit card", "dashboard", "Change credit card", "Expired credit card"),
        ("invoice list", "dashboard", "Invoice list", "Invoice details"),
        ("import CSV file", "dashboard", "CSV import", "CSV export"),
        ("file upload error", "dashboard", "File upload error", "Upload file"),
        ("no data yet", "dashboard", "No data", "No results"),
        ("monthly vs annual pricing", "pricing_page", "Monthly annual pricing", "Monthly pricing"),
        ("pricing FAQ section", "pricing_page", "Pricing FAQ", "Pricing table"),
        ("incorrect password", "auth_form", "Invalid password", "Forgot password"),
        ("wrong password", "auth_form", "Incorrect password", "Incorrect code"),
        ("invalid credentials", "auth_form", "Incorrect credentials", "Invalid password"),
        ("account locked", "auth_form", "Locked account", "Account recovery"),
        ("session expired", "auth_form", "Expired session", "Session active"),
        (
            "invalid verification code",
            "auth_form",
            "Invalid verification code",
            "Verification code",
        ),
        (
            "expired verification code",
            "auth_form",
            "Verification code expired",
            "Verification code sent",
        ),
        (
            "verification code sent",
            "auth_form",
            "Verification code sent",
            "Verification code not sent",
        ),
        ("forgotten password", "auth_form", "Forgot password", "Password reset"),
        ("recover password", "auth_form", "Password recovery", "Account recovery"),
        ("confirm email", "auth_form", "Verify email", "Email verified"),
        ("email confirmation", "auth_form", "Verify email", "Email verified"),
        ("password changed", "auth_form", "Password changed", "Change password"),
        (
            "password reset successful",
            "auth_form",
            "Successful password reset",
            "Password reset failed",
        ),
        (
            "password reset failed",
            "auth_form",
            "Password reset failed",
            "Password reset successful",
        ),
        ("account locked", "auth_form", "Locked account", "Account is not locked"),
        ("password changed", "auth_form", "Password changed", "Password has not been changed"),
        ("session expired", "auth_form", "Session expired", "Session has not expired"),
    ],
)
def test_action_contrasts_reject_description_only_evidence(user, query, kind, title, wrong):
    decoy = reference(user, kind, wrong)
    decoy.description = title
    decoy.save()
    correct = reference(user, kind, title)
    reference(user, "ui_library", title)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([correct], "text")
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(correct.pk)
        ]
        embed.assert_not_called()


def test_cta_sections_use_correct_kind_and_keep_style(user):
    from apps.catalogue.flows import search_sections

    dark = reference(user, "cta", "Dark banner")
    reference(user, "cta", "Light banner")
    reference(user, "landing_page", "Dark call to action")
    with patch("apps.catalogue.services.embed") as embed:
        for query in ("dark CTA section", "dark call to action"):
            assert search_designs(query) == ([dark], "text")
            assert search_sections(query, "cta", 1)["total"] == 1
        embed.assert_not_called()


def test_general_terms_dont_imply_actions():
    from apps.catalogue.retrieval import intent_for

    for term in (
        "Magic",
        "Linear",
        "Auth0",
        "New York",
        "Map",
        "Switch",
        "Plan",
        "Code",
        "Save changes",
    ):
        assert intent_for(term) is None


def test_screen_terms_preserve_names_outside_column_mapping():
    from apps.catalogue.flows import screen_terms
    from apps.catalogue.retrieval import tokens

    assert screen_terms(tokens("Map columns")) == screen_terms(tokens("Column mapping"))
    assert screen_terms(tokens("Map")) == {"map"}
    assert screen_terms(tokens("two columns")) == {"two", "columns"}


@pytest.mark.parametrize(
    ("query", "kind", "title", "wrong"),
    [
        ("invoice paid", "dashboard", "Paid invoice", "Invoice has not been paid"),
        ("unpaid invoice", "dashboard", "Invoice hasn't been paid", "Paid invoice"),
        ("invite sent", "dashboard", "Invitation sent", "Invite not sent"),
        ("invite not sent", "dashboard", "Invitation was not sent", "Invite sent"),
        ("invite expired", "dashboard", "Invitation expired", "Invite hasn't expired"),
        ("API key creation", "dashboard", "New API key", "Unable to generate an API key"),
        ("payment failed", "dashboard", "Failed payment", "Payment has not failed"),
        ("loading table", "dashboard", "Loading table", "Table finished loading"),
        ("empty table", "dashboard", "Empty table", "Table is not empty"),
        (
            "CSV validation errors",
            "dashboard",
            "CSV validation errors",
            "CSV validation with no errors",
        ),
        ("no results", "dashboard", "No results", "Results"),
        ("magic link sent", "auth_form", "Magic link sent", "Magic link could not be sent"),
        ("email verified", "auth_form", "Email verified", "Email has not been verified"),
        ("verify email", "auth_form", "Verify email", "Cannot verify email"),
        ("sign in with Google", "auth_form", "Google login", "Sign in without Google"),
        ("login without Google", "auth_form", "Sign in without Google", "Google login"),
        ("compare plans", "pricing_page", "Compare plans", "No plan comparison available"),
        ("pricing toggle", "pricing_page", "Pricing toggle", "Pricing without a toggle"),
    ],
)
def test_explicit_negation_needs_local_evidence(user, query, kind, title, wrong):
    correct = reference(user, kind, title)
    decoy = reference(user, kind, wrong)
    decoy.description = title
    decoy.save()
    if query in {"invoice paid", "invite sent", "sign in with Google", "pricing toggle"}:
        decoy.tags.add(Tag.objects.create(name=query))
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([correct], "text")
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(correct.pk)
        ]
        embed.assert_not_called()


@pytest.mark.parametrize(
    ("query", "title", "wrong"),
    [
        ("invite a teammate", "Team invitation", "Team seats"),
        ("subscription cancelled", "Plan canceled", "Cancel subscription"),
        ("cancel my plan", "Cancel subscription", "Upgrade subscription"),
        ("cannot cancel plan", "Unable to cancel subscription", "Cancel subscription"),
        ("cannot invite teammate", "Unable to invite team", "Invite team"),
        ("cannot download invoices", "Unable to download invoice", "Download invoice"),
        ("billing management", "Billing settings", "Billing history"),
        ("switch between workspaces", "Workspace switcher", "Workspace settings"),
        ("update credit card", "Change credit card", "Add credit card"),
        ("invoice list", "Invoices list", "Invoice"),
        ("API key rotation", "Rotate API key", "Create API key"),
        ("CSV validation errors", "CSV validation error", "CSV validation with no errors"),
        ("table filters", "Filter table", "Table sorting"),
        ("account recovery", "Recover account", "Password reset"),
        ("Map", "Map columns", "Column mapping"),
        ("Switch", "Switch", "Workspace switcher"),
        ("Update", "Update", "Change credit card"),
    ],
)
def test_screen_variants_require_a_complete_task(query, title, wrong):
    from apps.catalogue.flows import screen_evidence, screen_terms
    from apps.catalogue.retrieval import FILLER, tokens

    task = screen_terms(tokens(query) - FILLER)
    assert task <= screen_evidence(tokens(title), task)
    assert not task <= screen_evidence(tokens(wrong), task)


def test_step_action_does_not_restore_negated_state():
    from apps.catalogue.flows import screen_evidence
    from apps.catalogue.retrieval import tokens

    fields = tokens("Invite not sent") | tokens("View sent invitations")
    assert "sent" not in screen_evidence(fields, tokens("invite sent"))
    assert "not_sent" in screen_evidence(fields, tokens("invite sent"))


@pytest.mark.parametrize(
    ("action", "blocked"),
    [
        ("cancel subscription", "Cannot cancel plan"),
        ("download invoice", "Unable to download invoice"),
        ("rotate API key", "Failed to rotate API key"),
        ("change payment method", "Can't update payment method"),
        ("delete account", "Could not delete account"),
        ("invite team", "Unable to invite team"),
        ("reset password", "Unable to reset password"),
        ("sign in", "Cannot sign in"),
        ("create API key", "Failed to create API key"),
        ("copy API key", "Couldn't copy API key"),
        ("export CSV", "Could not export CSV"),
        ("upload CSV", "Cannot upload CSV"),
    ],
)
def test_blocked_actions_are_distinct_from_positive_tasks(user, action, blocked):
    from apps.catalogue.flows import screen_evidence, screen_terms
    from apps.catalogue.retrieval import FILLER, intent_for, tokens

    kind = intent_for(action).kind
    available = reference(user, kind, action)
    unavailable = reference(user, kind, blocked)
    unavailable.tags.add(Tag.objects.create(name=action))
    with patch("apps.catalogue.services.embed") as embed:
        for query, expected in [(action, available), (blocked, unavailable)]:
            assert search_designs(query) == ([expected], "text")
            result = design_context(user, query, "", "any", 3)
            assert [r["id"] for r in result["references"]] == [str(expected.pk)]
        embed.assert_not_called()
    task = screen_terms(tokens(action) - FILLER)
    assert not task <= screen_evidence(tokens(blocked) | tokens(action), task)


@pytest.mark.parametrize(
    ("query", "kind", "title", "other"),
    [
        ("desktop navbar", "navigation", "Header", "footer"),
        ("navigation section", "navigation", "Header", "cta"),
        ("call to action", "cta", "Start now", "footer"),
        ("footer", "footer", "Links", "cta"),
        ("hero section", "hero", "Intro", "navigation"),
        ("sign up", "auth_form", "Create account", "cta"),
        ("sign in auth form", "auth_form", "Login", "hero"),
        ("auth form", "auth_form", "Login", "hero"),
        ("recover password", "auth_form", "Password recovery", "hero"),
    ],
)
def test_section_intent_beats_cross_type_labels(user, query, kind, title, other):
    from apps.catalogue.flows import search_sections

    target = reference(user, kind, title)
    target.viewport_width = 1440
    target.save()
    decoy = reference(user, other, query)
    decoy.viewport_width = 1440
    decoy.save()
    assert [r["id"] for r in search_sections(query, "", 1)["items"]] == [str(target.pk)]
    assert search_sections(query, other, 1)["total"] == 0
    assert search_sections("", other, 1)["total"] == 1


def test_section_site_is_a_modifier_not_auth_evidence(user):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.models import Site

    item = reference(user, "auth_form", "Password recovery")
    item.site = Site.objects.create(name="Acme Google", url="https://example.org")
    item.save()
    assert search_sections("Acme recover password", "", 1)["total"] == 1
    assert search_sections("Acme", "auth_form", 1)["total"] == 1
    item.title = "Sign in"
    item.save()
    assert search_sections("Acme sign in", "", 1)["total"] == 1
    assert search_sections("sign in with Google", "", 1)["total"] == 0


def test_general_task_width_is_not_a_label(user):
    from apps.catalogue.retrieval import task_matches

    desktop = reference(user, "blog", "Minimal mobile article")
    desktop.viewport_width = 768
    desktop.save()
    mobile = reference(user, "blog", "Minimal desktop article")
    mobile.viewport_width = 767
    mobile.save()
    for task, expected in (("mobile minimal", mobile), ("desktop blog", desktop)):
        assert task_matches([desktop, mobile], task) == [expected]
        assert [r["id"] for r in design_context(user, task, "", "any", 3)["references"]] == [
            str(expected.pk)
        ]
    for task in ("mobile", "desktop", "mobile desktop blog", "design a screen", "!!!"):
        assert task_matches([desktop, mobile], task) == []


@pytest.mark.parametrize(
    ("query", "kind", "title"),
    [
        ("desktop navigation section", "navigation", "Site menu"),
        ("minimal footer sections", "footer", "Minimal links"),
        ("login section", "auth_form", "Sign in"),
        ("sign in auth form", "auth_form", "Login"),
        ("recover password section", "auth_form", "Password recovery"),
    ],
)
def test_named_section_task_consistency(user, query, kind, title):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    target = reference(user, kind, title)
    target.viewport_width = 1440
    target.save()
    assert search_sections(query, "", 1)["total"] == 1
    assert search_designs(query)[0] == [target]
    assert task_matches([target], query) == [target]


@pytest.mark.parametrize(
    "query",
    [
        "forgot my password",
        "password help",
        "recover password",
        "forgotten password",
        "reset password",
        "new password",
    ],
)
def test_login_is_not_the_next_screen(user, query):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    login = reference(user, "auth_form", "Login with password recovery")
    login.tags.add(
        Tag.objects.create(name="new-password"), Tag.objects.create(name="password-reset")
    )
    target = reference(
        user,
        "auth_form",
        query if query in ("new password", "reset password") else "Password recovery",
    )
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([target], "text")
        assert task_matches([login, target], query) == [target]
        assert [x["id"] for x in search_sections(query, "", 1)["items"]] == [str(target.pk)]
        assert search_designs("sign in with password recovery") == ([login], "text")
        embed.assert_not_called()


def test_adjacent_search_is_scoped_and_only_on_miss():
    from apps.catalogue.retrieval import adjacent_search

    hint = adjacent_search("mobile forgot password", "auth_form", 0)["adjacent_search"]
    assert hint["q"] == "mobile sign in with password recovery"
    assert "Do not cite" in hint["scope"]
    assert not adjacent_search("password recovery", "", 1)
    assert not adjacent_search("reset password", "footer", 0)
    for task in ("desktop mobile reset password", "reset password failed", "Acme forgot password"):
        assert not adjacent_search(task, "", 0)


def test_explicit_state_phrases_use_reviewed_state(user):
    from types import SimpleNamespace
    from typing import get_args

    from apps.catalogue.flows import matches
    from apps.catalogue.schemas import State

    states = get_args(State)
    site = SimpleNamespace(name="Example")
    designs = {s: reference(user, "dashboard", "Billing settings") for s in states}
    for wanted in states:
        steps = [
            dict(state=s, design_id=s, pattern="Settings", action=f"Open {wanted} state")
            for s in states
        ]
        flow = SimpleNamespace(site=site, title="Billing", objective="Review settings", steps=steps)
        with patch("apps.catalogue.flows.published_flows", return_value=[(flow, designs)]):
            for phrase in (f"{wanted} state", f"billing settings {wanted}-states"):
                results = list(matches(phrase, "", "", screens=True))
                assert [step["state"] for _, _, step, _ in results] == [wanted]
            assert not list(matches("empty state error state", "", "", screens=True))


def test_reviewed_state_beats_incidental_metadata(user):
    from apps.catalogue.models import CaptureReceipt, Site

    site = Site.objects.create(name="Example", url="https://example.org/")
    target = reference(user, "dashboard", "Dashboard")
    decoy = reference(user, "dashboard", "Empty state dashboard")
    for design, state in [(target, "empty"), (decoy, "default")]:
        design.site = site
        design.save()
        CaptureReceipt.objects.create(
            design=design,
            key=f"demo-{state}",
            state=state,
            platform="desktop_web" if design.viewport_width >= 768 else "mobile_web",
            rights_basis="owned",
            digest="a" * 64,
            screenshot_digest="b" * 64,
        )
    for task in ("empty state dashboard", "empty-state", "dashboard empty states"):
        with patch("apps.catalogue.services.embed") as embed:
            assert search_designs(task)[0] == [target]
            embed.assert_not_called()
        refs = design_context(user, task, "", "any", 3)["references"]
        assert [ref["id"] for ref in refs] == [str(target.pk)]
    assert search_designs("empty state dashboard default state")[0] == []
    assert search_designs("empty state dashboard", kind="auth_form")[0] == []


def test_sign_in_error_state_stays_in_auth(user):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.models import CaptureReceipt, Site

    task = "sign in error state"
    reference(user, "dashboard", task)
    ordinary = reference(user, "auth_form", "Sign in")
    ordinary.description = task
    ordinary.save()
    target = reference(user, "auth_form", "Sign in")
    target.site = Site.objects.create(name="Example", url="https://example.org/")
    target.viewport_width = 390
    target.save()
    CaptureReceipt.objects.create(
        design=target,
        key="login-error",
        state="error",
        platform="ios",
        rights_basis="owned",
        digest="a" * 64,
        screenshot_digest="b" * 64,
    )
    assert search_designs(task)[0] == [target]
    assert [item["id"] for item in search_sections(task, "", 1)["items"]] == [str(target.pk)]
    assert search_designs("desktop " + task)[0] == []
    target.viewport_width = 1400
    target.save()
    assert search_designs(task)[0] == []


@pytest.mark.parametrize(
    ("query", "title", "opposite"),
    [
        ("payment successful", "Successful payment", "Payment was not successful"),
        ("payment success", "Payment success", "Payment was not successful"),
        ("payment pending", "Pending payment", "Payment is not pending"),
        ("invite accepted", "Invitation accepted", "Invite hasn't been accepted"),
        ("invite declined", "Invitation declined", "Invitation not declined"),
        ("API key revoked", "Revoked API key", "API key has not been revoked"),
        ("API key rotated", "API key rotated", "API key not yet rotated"),
        ("API key expired", "Expired API key", "API key has not expired"),
        ("subscription paused", "Plan paused", "Subscription is not paused"),
        ("CSV import failed", "Failed CSV import", "CSV import has not failed"),
    ],
)
def test_result_needs_direct_evidence(user, query, title, opposite):
    from apps.catalogue.flows import screen_evidence, screen_terms
    from apps.catalogue.retrieval import tokens

    target = reference(user, "dashboard", title)
    negative = reference(user, "dashboard", opposite)
    negative.tags.add(Tag.objects.create(name=query))
    incidental = reference(user, "dashboard", query.rsplit(" ", 1)[0])
    incidental.description = title
    incidental.save()
    reference(user, "pricing_page", title)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([target], "text")
        refs = design_context(user, query, "", "any", 3)["references"]
        assert [ref["id"] for ref in refs] == [str(target.pk)]
        embed.assert_not_called()
    task = screen_terms(tokens(query))
    assert task <= screen_evidence(tokens(title), task)
    assert not task <= screen_evidence(tokens(opposite) | tokens(query), task)


@pytest.mark.parametrize(
    ("request_text", "keywords"),
    [
        ("Show me sign-in examples", "sign in"),
        ("Find a pricing page with a billing toggle", "pricing billing toggle"),
        ("Show pricing pages with a billing switch", "pricing billing toggle"),
        ("Show me 3 dark mode sign-in examples", "dark mode sign in"),
        ("Find a dark theme login page", "dark theme sign in"),
        ("Show me 4 dark theme login examples", "dark mode sign in"),
        ("Dark mode login forms", "dark mode sign in"),
        ("Show Google login screens", "Google sign in"),
        ("Find sign-in forms with Google", "Google sign in"),
        ("Google sign-in pages", "Google sign in"),
        ("Find a hero with two CTAs", "hero dual CTA"),
        ("Show minimalist landing pages", "minimal landing page"),
        ("Find 3 tier pricing pages", "pricing 3 tiers"),
        ("Please find 3 pricing examples", "pricing"),
        ("Can you show mobile signup pages without Google?", "mobile signup without Google"),
        ("Find desktop sign up forms with email", "desktop signup email"),
        ("Show me 3 light-themed landing page references", "light theme landing page"),
        ("Can you show me some sign in examples?", "sign in"),
        ("I want to design a sign in page", "sign in"),
        ("I am designing a sign in screen", "sign in"),
        ("Give me 3 examples of sign in forms", "sign in"),
        ("Find me minimal pricing pages", "minimal pricing"),
        ("Minimal pricing page designs", "minimal pricing"),
        ("Show me 5 warm landing page examples", "warm landing page"),
        ("Find a warm landing page design", "warm landing page"),
        (
            "Could you please give me 2 references for mobile sign in without Google?",
            "mobile sign in without Google",
        ),
        ("Show me 6 digit code examples", "6 digit code"),
        ("Show me 3 pricing tiers examples", "3 pricing tiers"),
        ("Show me 3 tier pricing examples", "3 tier pricing"),
        ("Give me 4 examples of 2FA setup", "2FA setup"),
        ("Show me 2 step sign in examples", "2 step sign in"),
        ("Show me 3 examples of failed payment", "failed payment"),
        ("Find me API key creation dialog examples", "API key creation dialog"),
        ("Examples of sign in screens", "sign in"),
        ("Find sign in references", "sign in"),
        ("Examples of minimal pricing pages", "minimal pricing"),
        ("Warm landing page inspiration", "warm landing page"),
        ("Please show me examples of mobile navigation", "mobile navigation"),
        ("Inspiration for a sign in page", "sign in"),
        ("Show examples of CSV mapping", "CSV mapping"),
        ("I need a form to create an API key", "API key creation"),
        ("Find screens for a team invite", "team invite"),
        ("Redesign my billing settings page", "billing settings"),
        ("Show me sign in without Google examples", "sign in without Google"),
        ("Examples of failed payment", "failed payment"),
        ("Show me empty state dashboard examples", "empty state dashboard"),
    ],
)
def test_request_framing_keeps_task_requirements(request_text, keywords):
    from apps.catalogue.retrieval import intent_for, task_terms

    assert task_terms(request_text) == task_terms(keywords)
    assert intent_for(request_text) == intent_for(keywords)


def test_request_framing_is_not_catalogue_evidence(user):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches, task_terms, tokens

    query = "Give me 3 examples of sign-in forms"
    target = reference(user, "auth_form", "Email sign in")
    other = reference(user, "auth_form", "Show me sign-up examples")
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query)[0] == [target]
        assert design_context(user, query, "", "any", 3)["matched_terms"] == ["signin"]
        assert search_sections(query, "", 1)["items"][0]["id"] == str(target.pk)
        assert task_matches([target, other], query) == [target]
        assert task_matches([target], "Show me desktop examples") == []
        assert task_matches([target], "Show me examples") == []
        assert task_matches([target], "Show me mobile sign in examples") == []
        assert task_matches([target], "Show me sign in with Google examples") == []
        embed.assert_not_called()
    assert "examples" in tokens(other.title)
    assert "examples" in task_terms("pricing examples toggle")


@pytest.mark.parametrize(
    ("query", "positive", "negative"),
    [
        ("sign in with password", "Password login", "Login with password recovery"),
        ("email and password sign in", "Email-password login", "Email login with password reset"),
        ("password sign up", "Password signup", "Sign up without a password"),
        ("sign in with password", "Login with password and forgot password link", "OTP login"),
        ("sign in with email", "Email login", "Member login"),
        ("sign in with phone", "Phone login", "Member login"),
        ("sign in with phone", "Phone login", "Login without phone"),
        ("sign in with email", "Email login", "Login without email"),
        ("sign in with passkey", "Passkey login", "Member login"),
        ("sign in with username", "Username login", "Member login"),
        ("sign in without a password", "Passwordless login", "Password login"),
        ("passwordless sign in", "Sign in without password", "Login without password recovery"),
    ],
)
def test_entry_method_requires_capture_evidence(user, query, positive, negative):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "auth_form", positive)
    bad = reference(user, "auth_form", negative)
    bad.description = query
    bad.save()
    bad.tags.add(Tag.objects.create(name="password-recovery"))
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([good], "text")
        assert search_sections(query, "", 1)["total"] == 1
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
        assert task_matches([bad, good], query) == [good]
        embed.assert_not_called()


@pytest.mark.parametrize(
    ("query", "tag", "contradiction"),
    [
        ("yearly pricing", "annual-billing", "No yearly billing"),
        ("pricing with frequently asked questions", "faq", "No FAQ"),
        ("FAQ section on pricing page", "frequently-asked-questions", "No FAQ section"),
        ("pricing with a FAQ section", "faq", "Without frequently asked questions"),
        ("pricing FAQs", "faq", "No FAQs"),
        ("annual pricing", "yearly-billing", "Without annual billing"),
        ("pricing with billing switch", "billing-toggle", "No billing switch"),
        ("billing toggle pricing", "billing-switch", "Without a billing toggle"),
        ("monthly vs yearly pricing", "monthly-annual", "No monthly option"),
        ("annual versus monthly pricing", "monthly-yearly", "No annual option"),
    ],
)
def test_pricing_features_require_consistent_capture_evidence(user, query, tag, contradiction):
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "pricing_page", "Plans")
    conflict = reference(user, "pricing_page", contradiction)
    label = Tag.objects.create(name=tag)
    good.tags.add(label)
    conflict.tags.add(label)
    incidental = reference(user, "pricing_page", "Plans")
    incidental.description = query
    incidental.save()
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([good], "text")
        assert task_matches([conflict, incidental, good], query) == [good]
        assert [r["id"] for r in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
        embed.assert_not_called()


def test_price_period_hint_never_substitutes_a_toggle(user):
    from apps.catalogue.retrieval import adjacent_search

    reference(user, "pricing_page", "Billing toggle")
    query = "mobile yearly versus monthly pricing"
    assert search_designs("monthly vs annual pricing")[0] == []
    hint = adjacent_search(query, "pricing_page", 0)["adjacent_search"]
    assert hint["q"] == "mobile pricing billing toggle"
    assert "Do not cite" in hint["scope"]
    assert adjacent_search("pricing with monthly yearly billing switch", "", 0)
    assert not adjacent_search(query, "", 1)
    assert not adjacent_search(query, "dashboard", 0)
    for extra in ("desktop", "minimal", "without a toggle", "section"):
        assert not adjacent_search(f"{query} {extra}", "", 0)


def test_query_match_basis_on_state_and_later_pages(user):
    from apps.catalogue.services import design_page

    reference(user, "dashboard", "Loading state")
    assert design_page("loading state")["items"][0]["match_basis"] == "task_metadata"
    incidental = reference(user, "landing_page", "Home")
    incidental.description = "Warm colors"
    incidental.save()
    for i in range(24):
        reference(user, "landing_page", f"Warm home {i}")
    first = design_page("warm landing page")
    second = design_page("warm landing page", page=2)
    assert first["total"] == 25
    assert {x["match_basis"] for x in first["items"]} == {"task_metadata"}
    assert [x["match_basis"] for x in second["items"]] == ["description"]


@pytest.mark.parametrize(
    ("query", "tag", "contrary"),
    [
        ("hero with two CTAs", "dual-cta", "single CTA"),
        ("show me examples of heroes with two CTAs", "dual-cta", "single CTA"),
        ("hero with 2 calls to action", "two-ctas", "one CTA"),
        ("hero with dual CTA", "2-calls-to-action", "single CTA"),
        ("hero with one CTA", "single-cta", "two CTAs"),
        ("hero with 1 call to action", "one-cta", "dual CTA"),
    ],
)
def test_cta_count_requires_one_affirmative_phrase(user, query, tag, contrary):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "hero", "Download hero")
    ambiguous = reference(user, "hero", f"Download hero with {contrary}")
    negated = reference(user, "hero", "Hero without a CTA")
    negated.description = "Alternative with CTA"
    negated.save()
    unrelated = reference(user, "hero", "One product, two columns, blue CTA")
    unrelated.description = query
    unrelated.save()
    label = Tag.objects.create(name=tag)
    for item in (good, ambiguous, negated):
        item.tags.add(label)
    reference(user, "cta", query)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([good], "text")
        assert search_sections(query, "", 1)["total"] == 1
        assert task_matches([ambiguous, negated, unrelated, good], query) == [good]
        assert [x["id"] for x in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
        general = search_designs("hero with CTA")[0]
        assert good in general and negated not in general
        embed.assert_not_called()


def test_no_cta_count_from_negated_phrase(user):
    reference(user, "hero", "Hero without a dual CTA")
    reference(user, "hero", "Hero with no single call to action")
    assert search_designs("dual CTA hero")[0] == []
    assert search_designs("single CTA hero")[0] == []


@pytest.mark.parametrize(
    ("query", "label", "other"),
    [
        ("3 tier pricing", "three-tiers", "three plans"),
        ("pricing with 3 tiers", "three-tier", "three cards"),
        ("Show me 3 pricing tiers examples", "3 tiers", "three columns"),
        ("three tier pricing", "3-pricing-tiers", "three years"),
        ("pricing with four plans", "4-plan", "four tiers"),
        ("two pricing plans", "two-plans", "two tiers"),
        ("5 plan pricing", "five plans", "five cards"),
    ],
)
def test_pricing_count_requires_adjacent_metadata(user, query, label, other):
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "pricing_page", "Subscription pricing")
    conflict = reference(user, "pricing_page", "Six-tier pricing")
    negated = reference(user, "pricing_page", f"Pricing without {label}")
    unrelated = reference(user, "pricing_page", f"Annual tiers and plans with {other}")
    unrelated.description = query
    unrelated.save()
    tag = Tag.objects.create(name=label)
    for item in (good, conflict, negated):
        item.tags.add(tag)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([good], "text")
        assert task_matches([conflict, negated, unrelated, good], query) == [good]
        assert [x["id"] for x in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
        embed.assert_not_called()


def test_plan_price_and_result_limit_are_not_plan_counts(user):
    price = reference(user, "pricing_page", "Get the $3 plan")
    three = reference(user, "pricing_page", "Three-plan pricing")
    assert search_designs("3 plan pricing")[0] == [three]
    assert set(search_designs("show me 3 pricing examples")[0]) == {price, three}


@pytest.mark.parametrize(
    ("query", "label"),
    [
        ("sign in with email address and password", "Email and password login"),
        ("sign in via email", "Email sign in"),
        ("sign up using an email address", "Email signup"),
        ("sign up via Google", "Google registration"),
        ("sign up using GitHub", "GitHub signup"),
        ("register using SSO", "SSO signup"),
        ("login using my phone number", "Phone login"),
        ("signup with phone number", "Phone signup"),
        ("create an account using a passkey", "Passkey signup"),
    ],
)
def test_auth_method_phrasing_keeps_direct_evidence(user, query, label):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "auth_form", label)
    prose = reference(user, "auth_form", "Shared sign-in and signup")
    prose.description = label
    prose.save()
    reference(user, "landing_page", label)
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([good], "text")
        assert search_sections(query, "", 1)["total"] == 1
        assert task_matches([prose, good], query) == [good]
        assert [x["id"] for x in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
        embed.assert_not_called()


def test_phone_mockup_not_a_phone_credential(user):
    from apps.catalogue.retrieval import task_matches

    mockup = reference(user, "auth_form", "Split registration and phone preview")
    device = reference(user, "auth_form", "Signup with phone mockup")
    phone = reference(user, "auth_form", "Phone number signup with phone preview")
    tagged = reference(user, "auth_form", "Registration and phone preview")
    tagged.tags.add(Tag.objects.create(name="phone"))
    for query in ("sign up with phone", "register using phone number"):
        assert set(search_designs(query)[0]) == {phone, tagged}
        assert task_matches([device, mockup], query) == []
    assert search_designs("phone verification")[0] == []


def test_auth_method_phrasing_does_not_remove_other_constraints():
    from apps.catalogue.retrieval import task_terms

    assert "number" in task_terms("assigning phone number")
    assert "number" in task_terms("edit phone number")
    assert "address" in task_terms("change email address")
    assert "via" in task_terms("sign up via referral")
    assert task_terms("phone number verification") == {"phone", "verify"}
    assert task_terms("email address verification") == {"verify", "email"}
    assert task_terms("sign up via Google without email address") == {
        "signup",
        "google",
        "not_email",
    }


@pytest.mark.parametrize(
    ("query", "method"),
    [
        ("continue with Google", "Google"),
        ("GitHub authentication", "GitHub"),
        ("authentication with Apple", "Apple"),
        ("continue with email address", "email"),
        ("continue with a phone number", "phone"),
        ("show me examples of continue with SSO", "SSO"),
    ],
)
def test_shared_auth_entry_requires_both_entry_and_method(user, query, method):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    login = reference(user, "auth_form", f"{method} login")
    signup = reference(user, "auth_form", "Registration")
    tag = Tag.objects.create(name=method)
    signup.tags.add(tag)
    blocked = reference(user, "auth_form", f"Sign up without {method}")
    blocked.tags.add(tag)
    prose = reference(user, "auth_form", "Login")
    prose.description = method
    prose.save()
    reference(user, "auth_form", f"Continue with {method}")
    reference(user, "landing_page", f"{method} signup")
    with patch("apps.catalogue.services.embed") as embed:
        hits, mode = search_designs(query)
        assert mode == "text" and set(hits) == {login, signup}
        assert search_sections(query, "", 1)["total"] == 2
        assert task_matches([login, signup, blocked, prose], query) == [login, signup]
        assert search_designs(f"sign in with {method}")[0] == [login]
        assert search_designs(f"sign up with {method}")[0] == [signup]
        embed.assert_not_called()


def test_shared_entry_does_not_infer_controls_or_ignore_failures(user):
    from apps.catalogue.retrieval import task_terms

    login = reference(user, "auth_form", "Google sign in")
    reference(user, "auth_form", "Cannot sign in with Google")
    blocked = reference(user, "auth_form", "Login: cannot continue with Google")
    blocked.tags.add(Tag.objects.create(name="Google"))
    assert search_designs("Google authentication")[0] == [login]
    for query in ("continue with Google button", "Google authentication error"):
        assert not search_designs(query)[0]
    assert "continue" in task_terms("continue with checkout")
    assert "authentication" in task_terms("multi tenant authentication")


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_mode_queries_require_whole_theme_tags(user, theme):
    opposite = "light" if theme == "dark" else "dark"
    unrelated = reference(user, "landing_page", f"{theme} mode toggle on a {opposite} page")
    unrelated.tags.add(
        Tag.objects.create(name=opposite), Tag.objects.create(name=f"{theme}-section")
    )
    incidental = reference(user, "landing_page", "Marketing page")
    incidental.description = f"{theme} mode"
    incidental.save()
    correct = reference(user, "landing_page", "Product showcase")
    correct.tags.add(Tag.objects.create(name=theme))
    for label in ("mode", "theme", "themed"):
        query = f"{theme}-{label} landing page"
        assert search_designs(query) == ([correct], "text")
        assert design_context(user, query, "", "any", 3)["references"][0]["id"] == str(correct.pk)
    assert correct not in search_designs(f"landing page with {theme} mode toggle")[0]
    assert correct not in search_designs(f"landing page without {theme} mode")[0]
    assert correct not in search_designs(f"mobile {theme} theme landing page")[0]
    correct.tags.add(Tag.objects.get(name=opposite))
    assert not search_designs(f"{theme} mode landing page")[0]


def test_minimalist_matches_minimal_metadata_without_dropping_task(user):
    minimal = reference(user, "pricing_page", "Plans")
    minimal.tags.add(Tag.objects.create(name="minimal"))
    reference(user, "landing_page", "Minimalist")
    assert search_designs("minimalist pricing") == ([minimal], "text")
    assert search_designs("minimalist annual pricing") == ([], "text")


def test_theme_without_screen_name_uses_visual_metadata_not_vector_results(user):
    page = reference(user, "pricing_page", "Plans")
    page.tags.add(Tag.objects.create(name="dark-mode"), Tag.objects.create(name="minimal"))
    hero = reference(user, "hero", "Hero")
    hero.tags.add(Tag.objects.create(name="dark"))
    library = reference(user, "ui_library", "Dark mode library")
    library.tags.add(Tag.objects.get(name="dark"))
    with patch("apps.catalogue.services.embed") as embed:
        assert set(search_designs("dark mode")[0]) == {page, hero}
        assert search_designs("dark theme", kind="pricing_page") == ([page], "text")
        assert search_designs("minimalist", kind="pricing_page") == ([page], "text")
        assert search_designs("light theme") == ([], "text")
        embed.assert_not_called()


@pytest.mark.parametrize(
    "query",
    [
        "show password on login page",
        "find my account sign in",
        "show more pricing",
        "show password reset link",
        "find team member",
        "find email address",
        "show password sign in",
        "find my dashboard",
        "show all plans",
    ],
)
def test_control_actions_are_not_request_framing(query):
    from apps.catalogue.retrieval import task_terms

    assert query.split()[0] in task_terms(query)


def test_discovery_prompt_matches_only_direct_toggle_evidence(user):
    from apps.catalogue.retrieval import task_matches

    query = "Find a pricing page with a billing toggle"
    target = reference(user, "pricing_page", "Pricing with billing switch")
    plain = reference(user, "pricing_page", "Annual pricing")
    negative = reference(user, "pricing_page", "Pricing without a billing toggle")
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([target], "text")
        assert task_matches([target, plain, negative], query) == [target]
        refs = design_context(user, query, "", "any", 3)["references"]
        assert [ref["id"] for ref in refs] == [str(target.pk)]
        embed.assert_not_called()


@pytest.mark.parametrize(("theme", "other"), [("light", "dark"), ("dark", "light")])
def test_pricing_theme_and_billing_control_are_independent(user, theme, other):
    from apps.catalogue.retrieval import task_matches

    good = reference(user, "pricing_page", "Plans")
    plain = reference(user, "pricing_page", "Plans")
    opposite = reference(user, "pricing_page", "Plans")
    mixed = reference(user, "pricing_page", "Plans")
    toggle = Tag.objects.create(name="billing-toggle")
    wanted = Tag.objects.create(name=theme)
    wrong = Tag.objects.create(name=other)
    good.tags.add(wanted, toggle)
    plain.tags.add(wanted)
    opposite.tags.add(wrong, toggle)
    mixed.tags.add(wanted, wrong, toggle)
    for query in (
        f"{theme} mode pricing with billing toggle",
        f"{theme} theme pricing with billing switch",
    ):
        assert search_designs(query) == ([good], "text")
        assert task_matches([plain, opposite, mixed, good], query) == [good]
        assert [ref["id"] for ref in design_context(user, query, "", "any", 3)["references"]] == [
            str(good.pk)
        ]
    for extra in ("theme switch", "mode toggle", "theme picker", "switch theme"):
        assert (
            good not in search_designs(f"{theme} mode pricing with billing toggle and {extra}")[0]
        )
    assert good not in search_designs(f"{theme} mode pricing without a billing toggle")[0]


@pytest.mark.parametrize(
    ("kind", "query", "label", "negative", "other"),
    [
        (
            "hero",
            "Find a hero section with illustrations",
            "illustration",
            "Hero without illustrations",
            "Plain headline",
        ),
        (
            "footer",
            "Show footers with social media links",
            "social-links",
            "No social media links",
            "Social proof and legal links",
        ),
        (
            "pricing_page",
            "pricing with an annual billing option",
            "annual-billing",
            "No annual billing",
            "Monthly billing",
        ),
        (
            "pricing_page",
            "pricing with a monthly billing option",
            "monthly-billing",
            "Without monthly billing",
            "Annual billing",
        ),
    ],
)
def test_feature_phrases_need_direct_evidence(user, kind, query, label, negative, other):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    target = reference(user, kind, "Sample")
    conflict = reference(user, kind, negative)
    tag = Tag.objects.create(name=label)
    target.tags.add(tag)
    conflict.tags.add(tag)
    unsupported = reference(user, kind, other)
    unsupported.description = label
    unsupported.save()
    with patch("apps.catalogue.services.embed") as embed:
        assert search_designs(query) == ([target], "text")
        assert task_matches([target, unsupported, conflict], query) == [target]
        refs = design_context(user, query, "", "any", 3)["references"]
        assert [ref["id"] for ref in refs] == [str(target.pk)]
        if kind != "pricing_page":
            assert search_sections(query, "", 1)["total"] == 1
        embed.assert_not_called()


def test_feature_shorthand_preserves_unrelated_constraints(user):
    from apps.catalogue.retrieval import task_matches, task_terms

    footer = reference(user, "footer", "Social media links")
    assert task_matches([footer], "footer social links") == [footer]
    assert task_matches([footer], "footer with links") == [footer]
    assert not task_matches([footer], "footer without social links")
    assert not task_matches([footer], "footer with social media icons")
    assert "option" in task_terms("change annual billing option")
    assert "option" in task_terms("pricing with a custom option")
    assert task_terms("pricing yearly billing option") == task_terms("pricing annual billing")


def test_testimonial_sections_need_section_capture_and_tag(user):
    from apps.catalogue.flows import search_sections
    from apps.catalogue.retrieval import task_matches

    tag = Tag.objects.create(name="testimonial")
    examples = []
    for kind, selector, tagged in [
        ("other", ".stories", True),
        ("other", "", True),
        ("other", "body", True),
        ("other", "#quotes", False),
        ("pricing_page", "#plans", True),
        ("auth_form", "#form", True),
    ]:
        example = reference(user, kind, "Testimonial carousel")
        example.selector = selector
        example.save()
        if tagged:
            example.tags.add(tag)
        examples.append(example)
    negative = reference(user, "other", "Carousel without testimonials")
    negative.selector = "#cards"
    negative.save()
    negative.tags.add(tag)
    examples.append(negative)
    with patch("apps.catalogue.services.embed") as embed:
        for query in (
            "testimonial section",
            "show testimonial sections",
            "testimonials section with carousel",
        ):
            assert search_designs(query) == ([examples[0]], "text")
            assert task_matches(examples, query) == examples[:1]
            assert search_sections(query, "", 1)["total"] == 1
        assert search_sections("", "testimonial", 1)["total"] == 1
        assert search_sections("mobile testimonial section", "", 1)["total"] == 0
        assert search_sections("testimonial section with video", "", 1)["total"] == 0
        embed.assert_not_called()
