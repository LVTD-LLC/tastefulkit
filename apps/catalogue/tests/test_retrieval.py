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
