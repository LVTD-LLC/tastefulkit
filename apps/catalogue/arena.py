"""Guest and account comparisons, reproducible Elo, and private metadata-based taste."""

import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from itertools import groupby
from math import sqrt
from uuid import UUID

from django.core import signing
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalogue.models import (
    ArenaBallot,
    ArenaGuest,
    ArenaState,
    Design,
    DesignRating,
    ProjectBrief,
    SavedDesign,
    TasteProfile,
)
from apps.catalogue.services import visible_designs

TOKEN_SALT = "catalogue.arena.v1"


class ArenaError(ValueError):
    pass


def eligible_designs():
    return (
        visible_designs()
        .exclude(kind=Design.Kind.UI_LIBRARY)
        .exclude(screenshot="")
        .exclude(thumbnail="")
        .defer("design_markdown", "description")
    )


def comparison_group(design):
    return design.kind, design.viewport_width < 768


def personal_ballots(user, generation, by_id):
    for ballot in ArenaBallot.objects.filter(user=user, generation=generation):
        if ballot.design_a not in by_id or ballot.design_b not in by_id:
            continue
        a, b = ballot.design_a, ballot.design_b
        if (ballot.version_a, ballot.version_b) != (
            by_id[a].bundle_version,
            by_id[b].bundle_version,
        ):
            continue
        yield ballot


def voter_filter(user):
    return {"guest_id": user.pk} if isinstance(user, ArenaGuest) else {"user": user}


def comparison_ballots(user, generation):
    return ArenaBallot.objects.filter(**voter_filter(user), generation=generation)


def choose_pair(user, generation, kind="", skipped=()):
    """Shuffle anchors and sides; compare like elements and viewport families."""
    designs = eligible_designs()
    if kind:
        designs = designs.filter(kind=kind)
    candidates = list(designs.only("id", "kind", "viewport_width"))
    random.SystemRandom().shuffle(candidates)
    seen_pairs = defaultdict(set)
    for a, b in comparison_ballots(user, generation).values_list("design_a", "design_b"):
        seen_pairs[a].add(b)
        seen_pairs[b].add(a)
    skipped = set(skipped)
    for anchor in candidates:
        seen = seen_pairs[anchor.pk]
        opponents = [
            item
            for item in candidates
            if item.pk != anchor.pk
            and item.pk not in seen
            and comparison_group(item) == comparison_group(anchor)
            and ":".join(sorted([str(anchor.pk), str(item.pk)])) not in skipped
        ]
        if opponents:
            opponent = random.SystemRandom().choice(opponents)
            pair = {d.pk: d for d in designs.filter(pk__in=[anchor.pk, opponent.pk])}
            if len(pair) == 2:
                return [pair[anchor.pk], pair[opponent.pk]]
    return []


def pair_versions(pair):
    return {str(d.pk): str(d.bundle_version or "") for d in pair}


def pair_token(user, generation, pair):
    return signing.dumps(
        {
            "user": str(user.pk) if isinstance(user, ArenaGuest) else user.pk,
            "generation": generation,
            "versions": pair_versions(pair),
            "pair": [str(d.pk) for d in pair],
        },
        salt=TOKEN_SALT,
    )


def parse_token(user, token):
    try:
        data = signing.loads(token, salt=TOKEN_SALT, max_age=3600)
        ids = sorted(UUID(value) for value in data["pair"])
        identity = str(user.pk) if isinstance(user, ArenaGuest) else user.pk
        if data["user"] != identity or len(ids) != 2 or ids[0] == ids[1]:
            raise ValueError
        return data["generation"], ids, data["versions"]
    except (signing.BadSignature, ValueError, KeyError, TypeError) as exc:
        raise ArenaError("This comparison expired. Refresh the arena and try again.") from exc


def elo_update(a, b, a_won):
    expected = 1 / (1 + 10 ** max(-20, min(20, (b - a) / 400)))
    change = 32 * (int(a_won) - expected)
    return a + change, b - change


def lock_arena():
    ArenaState.objects.get_or_create(pk=1)
    return ArenaState.objects.select_for_update().get(pk=1)


def update_global(ballot):
    a, _ = DesignRating.objects.get_or_create(design_id=ballot.design_a)
    b, _ = DesignRating.objects.get_or_create(design_id=ballot.design_b)
    a_won = ballot.winner == ballot.design_a
    a.score, b.score = elo_update(a.score, b.score, a_won)
    for rating, won in [(a, a_won), (b, not a_won)]:
        rating.comparisons += 1
        rating.wins += int(won)
        rating.save()


def lock_pair(ids, versions):
    designs = list(eligible_designs().select_for_update().filter(pk__in=ids).order_by("id"))
    if len(designs) != 2 or comparison_group(designs[0]) != comparison_group(designs[1]):
        raise ArenaError("These designs are no longer available to compare. Try the next pair.")
    if versions != pair_versions(designs):
        raise ArenaError("A design changed. Refresh the arena and try again.")
    return designs


@transaction.atomic
def submit_comparison(user, token, choice):
    generation, ids, versions = parse_token(user, token)
    # This row lock is held until commit, including profile rate checks/increments.
    # All vote/reset writers use it, so concurrent requests cannot read a stale counter.
    lock_arena()
    if isinstance(user, ArenaGuest):
        profile, _ = ArenaGuest.objects.get_or_create(pk=user.pk)
        current_generation = 0
    else:
        profile, _ = TasteProfile.objects.get_or_create(user=user)
        current_generation = profile.generation
    if generation != current_generation:
        raise ArenaError("Your taste profile changed. Refresh the arena and try again.")
    designs = lock_pair(ids, versions)
    if choice not in [str(pk) for pk in ids] + ["skip"]:
        raise ArenaError("Choose one of the two designs, or skip this comparison.")
    existing = comparison_ballots(user, generation).filter(design_a=ids[0], design_b=ids[1])
    if existing.exists():
        return "duplicate", ids
    now = timezone.now()
    if profile.rate_window is None or now - profile.rate_window >= timedelta(minutes=1):
        profile.rate_window, profile.rate_count = now, 0
    if profile.rate_count >= 30:
        raise ArenaError("You've compared a lot of designs. Please wait a minute and try again.")
    profile.rate_count += 1
    profile.save(update_fields=["rate_window", "rate_count"])
    if choice == "skip":
        return "skipped", ids
    counted = not ArenaBallot.objects.filter(
        **voter_filter(user), design_a=ids[0], design_b=ids[1], global_counted=True
    ).exists()
    ballot = ArenaBallot.objects.create(
        **voter_filter(user),
        generation=generation,
        design_a=ids[0],
        design_b=ids[1],
        version_a=designs[0].bundle_version,
        version_b=designs[1].bundle_version,
        winner=UUID(choice),
        global_counted=counted,
    )
    if counted:
        update_global(ballot)
    return "saved", ids


@transaction.atomic
def reset_taste(user):
    lock_arena()
    profile, _ = TasteProfile.objects.get_or_create(user=user)
    ProjectBrief.objects.filter(owner=user, share_mcp=True).update(
        share_mcp=False, revision=F("revision") + 1
    )
    profile.generation += 1
    profile.reset_at = timezone.now()
    profile.save(update_fields=["generation", "reset_at"])


def features(design):
    """A transparent style proxy, not image/embedding inference."""
    result = {f"kind:{design.kind}": 0.25}
    if design.industry:
        result[f"industry:{design.industry.casefold()}"] = 0.5
    tags = list(design.tags.all())
    for tag in tags:
        result[f"tag:{tag.name.casefold()}"] = 1 / sqrt(len(tags))
    return result


def save_counts(save, design, profile):
    if save.taste_paused or save.bundle_version != design.bundle_version:
        return False
    if save.taste_generation is not None:
        return save.taste_generation == (profile.generation if profile else 0)
    return not profile or not profile.reset_at or save.created_at > profile.reset_at


def current_save_ids(user, profile, by_id):
    saves = SavedDesign.objects.filter(user=user, design_id__in=by_id)
    return {save.design_id for save in saves if save_counts(save, by_id[save.design_id], profile)}


@dataclass
class PersonalRanking:
    """One scoped replay. Keep the unrounded inputs local to this request."""

    ratings: dict
    saved_ids: set
    affinity: dict
    scale: float

    def contributions(self, design):
        return {key: self.affinity.get(key, 0) * value for key, value in features(design).items()}

    def similarity_points(self, value):
        return 16 * (value / self.scale)

    def save_bonus(self, design):
        return 8 if design.pk in self.saved_ids else 0

    def score(self, design):
        return (
            self.ratings.get(design.pk, 1000.0)
            + self.similarity_points(sum(self.contributions(design).values()))
            + self.save_bonus(design)
        )

    def apply(self, designs, counts):
        for design in designs:
            design.personal_score = self.score(design)
            design.personal_comparisons = counts[design.pk]

    def explain(self, design):
        contributions = self.contributions(design)
        leading = sorted(contributions.items(), key=lambda item: (-abs(item[1]), item[0]))
        top = [(key, round(self.similarity_points(value), 2)) for key, value in leading[:3]]
        return {
            "comparison_points": round(self.ratings.get(design.pk, 1000.0) - 1000, 2),
            "save_points": self.save_bonus(design),
            "similarity_points": round(self.similarity_points(sum(contributions.values())), 2),
            "leading_features": [
                {"feature": key, "points": points} for key, points in top if points
            ],
        }


def taste_scores(user, designs, *, evidence=None):
    profile = TasteProfile.objects.filter(user=user).first()
    generation = profile.generation if profile else 0
    by_id = {d.pk: d for d in designs}
    ratings, counts, affinity = defaultdict(lambda: 1000.0), defaultdict(int), defaultdict(float)
    used = 0
    for ballot in personal_ballots(user, generation, by_id):
        a, b = ballot.design_a, ballot.design_b
        if evidence is not None:
            evidence.comparison(by_id[ballot.winner], by_id[b if ballot.winner == a else a])
        ratings[a], ratings[b] = elo_update(ratings[a], ratings[b], ballot.winner == a)
        for pk in (a, b):
            counts[pk] += 1
            for key, value in features(by_id[pk]).items():
                affinity[key] += value * (1 if pk == ballot.winner else -1)
        used += 1
    saved_ids = current_save_ids(user, profile, by_id)
    for pk in saved_ids:
        if evidence is not None:
            evidence.save(by_id[pk])
        for key, value in features(by_id[pk]).items():
            affinity[key] += value * 0.5
    scale = max(1, sqrt(used + len(saved_ids)))
    ranking = PersonalRanking(ratings, saved_ids, affinity, scale)
    if evidence is not None and (used or saved_ids):
        evidence.ranking = ranking
    ranking.apply(designs, counts)
    return {"votes": used, "saves": len(saved_ids), "has_taste": bool(used or saved_ids)}


def ranked_designs(user, mode="global", kind=""):
    designs = eligible_designs()
    if kind:
        designs = designs.filter(kind=kind)
    designs = list(designs.prefetch_related("tags"))
    ratings = DesignRating.objects.in_bulk([d.pk for d in designs])
    summary = taste_scores(user, designs) if mode == "personal" else {}
    for design in designs:
        rating = ratings.get(design.pk)
        design.elo = rating.score if rating else 1000
        design.comparisons = rating.comparisons if rating else 0
        design.wins = rating.wins if rating else 0
        design.rank_score = design.personal_score if summary.get("has_taste") else design.elo
    designs.sort(key=lambda d: (-d.rank_score, str(d.pk)))
    for _, group in groupby(enumerate(designs, 1), key=lambda entry: entry[1].rank_score):
        entries = list(group)
        for _, design in entries:
            design.rank = entries[0][0]
    return designs, summary
