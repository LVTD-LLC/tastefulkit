"""Private, local-only design context. Never forward task text to query inference."""

from collections import Counter, defaultdict
from itertools import combinations

from django.core.paginator import Paginator

from apps.catalogue.arena import comparison_group, current_save_ids, eligible_designs, taste_scores
from apps.catalogue.models import TasteProfile
from apps.catalogue.retrieval import (
    diverse,
    task_matches,
    task_terms,
    with_task_state,
)
from apps.catalogue.services import clean_search_text, reference_version, visible_designs


def scoped(designs, kind, platform, *, task=""):
    if kind:
        designs = designs.filter(kind=clean_search_text(kind))
    if platform == "mobile":
        designs = designs.filter(viewport_width__lt=768)
    if platform == "desktop":
        designs = designs.filter(viewport_width__gte=768)
    return (
        with_task_state(designs, task)
        .only(
            "id",
            "kind",
            "title",
            "selector",
            "viewport_width",
            "bundle_version",
            "thumbnail",
            "screenshot",
            "industry",
            "site_id",
            "source_url",
        )
        .prefetch_related("tags")
    )


def preview(design):
    return {
        "id": str(design.pk),
        "reference_version": reference_version(design),
        "title": design.title,
        "kind": design.kind,
        "width": design.viewport_width,
        "tags": [tag.name for tag in design.tags.all()][:8],
        "thumbnail_url": design.thumbnail.url if design.thumbnail else None,
    }


def saved_page(user, kind, platform, page, task=None):
    """Collection membership is not consent to use a save for ranking."""
    designs = (
        scoped(visible_designs(), kind, platform, task=task or "")
        .filter(saves__user=user)
        .order_by("-saves__created_at", "pk")
    )
    # Filter before paginating; never forward a private query to general search.
    matches = task_matches(designs.iterator(chunk_size=128), task) if task else designs
    pager = Paginator(matches, 12)
    current = pager.get_page(page)
    by_id = {d.pk: d for d in current}
    profile = TasteProfile.objects.filter(user=user).first()
    active = current_save_ids(user, profile, by_id)
    eligible = set(eligible_designs().filter(pk__in=active).values_list("pk", flat=True))
    return {
        "items": [{**preview(d), "counts_toward_taste": d.pk in eligible} for d in current],
        "page": current.number,
        "pages": pager.num_pages,
        "total": pager.count,
    }


class Evidence:
    """Count only distinguishing tags. A comparison is not a feature rating."""

    def __init__(self):
        self.ranking = None
        self.wins = Counter()
        self.saved = set()
        self.tags = defaultdict(Counter)
        self.examples = defaultdict(dict)
        self.sources = defaultdict(set)
        self.positive = defaultdict(set)

    @property
    def positive_count(self):
        return len(self.wins.keys() | self.saved)

    def confidence(self, observations):
        # Repeated wins by one design do not demonstrate breadth.
        if not observations:
            return "none"
        if observations < 5 or self.positive_count < 3:
            return "limited"
        return "tentative"

    def record(self, design, signal, excluding=()):
        for tag in design.tags.all():
            if tag.name not in excluding:
                self.tags[tag.name][signal] += 1
                self.sources[tag.name].add(design.pk)
                if signal in {"wins", "saves"}:
                    self.positive[tag.name].add(design.pk)
                self.examples[tag.name][signal] = str(design.pk)

    def comparison(self, winner, other):
        self.wins[winner.pk] += 1
        self.record(winner, "wins", {t.name for t in other.tags.all()})
        self.record(other, "losses", {t.name for t in winner.tags.all()})

    def save(self, design):
        self.saved.add(design.pk)
        self.record(design, "saves")

    def pattern(self, tag):
        counts = self.tags[tag]
        if counts["losses"]:
            return "mixed" if counts["wins"] or counts["saves"] else "losses_only"
        return "single_example" if len(self.sources[tag]) == 1 else "multiple_examples"

    def signals(self):
        # A favorite seen repeatedly in Arena is still just one design.
        ordered = sorted(
            self.tags, key=lambda tag: (-len(self.positive[tag]), -len(self.sources[tag]), tag)
        )
        return [
            {
                "tag": tag,
                **self.tags[tag],
                "distinct_designs": len(self.sources[tag]),
                "distinct_positive_designs": len(self.positive[tag]),
                "positive_example_ids": sorted(map(str, self.positive[tag]))[:2],
                "pattern": self.pattern(tag),
                "example_ids": self.examples[tag],
            }
            for tag in ordered[:8]
        ]

    def taste_check(self, shortlist, signals):
        """One question about comparable results, never a new preference."""
        pairs = [
            (a, b)
            for a, b in combinations(shortlist, 2)
            if comparison_group(a) == comparison_group(b)
        ]
        if not pairs:
            return None
        if not self.positive_count:
            return {
                "basis": "no_activity",
                "references": comparison_inputs(pairs[0]),
                "question": "Which direction, if either, fits this task? What would you keep?",
            }
        for signal in signals:
            tag = signal["tag"]
            for pair in pairs:
                if all(d.pk in self.positive[tag] for d in pair):
                    return {
                        "basis": "positive_examples",
                        "tag": tag,
                        "pattern": signal["pattern"],
                        "references": comparison_inputs(pair),
                        "question": (
                            "Does this tag fit both examples? When would you use it here?"
                            if signal["pattern"] == "mixed"
                            else "What, if anything, do these examples share that you’d use here?"
                        ),
                    }
        return None


def comparison_inputs(pair):
    return [{"design_id": str(d.pk), "reference_version": reference_version(d)} for d in pair]


def design_context(user, task, kind, platform, limit):
    designs = list(scoped(eligible_designs(), kind, platform, task=task))
    evidence = Evidence()
    summary = taste_scores(user, designs, evidence=evidence)
    observations = summary["votes"] + summary["saves"]
    terms = task_terms(task)
    matches = task_matches(designs, task)
    matches.sort(key=lambda d: -d.personal_score)
    matches = diverse(matches)[:limit]
    signals = evidence.signals()
    return {
        "scope": {"kind": kind or "all visual kinds", "platform": platform},
        "evidence": {**summary, "distinct_positive_designs": evidence.positive_count},
        "confidence": evidence.confidence(observations),
        "interpretation": (
            "Tags count saves and comparisons where only one side had the tag. "
            "Confidence describes activity and breadth, not certainty about a trait. "
            "Compare positive examples before generalizing. "
            "Ranking points explain ordering before source diversity, not confidence. "
            "Similarity is metadata overlap, not an endorsement. "
            "Ask about mixed signals; losses are not avoid rules."
            if observations
            else "No personal evidence in scope. Ask for examples or try Arena."
        ),
        "tag_signals": signals,
        "taste_check": evidence.taste_check(matches, signals),
        "matched_terms": sorted(terms) if matches else [],
        "references": [
            {
                **preview(d),
                "saved_since_reset": d.pk in evidence.saved,
                "wins": evidence.wins[d.pk],
                "ranking_evidence": evidence.ranking.explain(d) if evidence.ranking else None,
                "comparisons": d.personal_comparisons,
            }
            for d in matches
        ],
    }
