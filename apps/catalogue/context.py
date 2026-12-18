"""Private, local-only design context. Never forward task text to query inference."""

from collections import Counter, defaultdict

from django.core.paginator import Paginator

from apps.catalogue.arena import eligible_designs, taste_scores
from apps.catalogue.retrieval import (
    FILLER,
    VIEWPORTS,
    diverse,
    intent_for,
    labels,
    matches_viewport,
    tokens,
)
from apps.catalogue.services import clean_search_text, visible_designs


def scoped(designs, kind, platform):
    if kind:
        designs = designs.filter(kind=clean_search_text(kind))
    if platform == "mobile":
        designs = designs.filter(viewport_width__lt=768)
    if platform == "desktop":
        designs = designs.filter(viewport_width__gte=768)
    return designs.only(
        "id", "kind", "title", "viewport_width", "thumbnail", "industry", "site_id", "source_url"
    ).prefetch_related("tags")


def preview(design):
    return {
        "id": str(design.pk),
        "title": design.title,
        "kind": design.kind,
        "width": design.viewport_width,
        "tags": [tag.name for tag in design.tags.all()][:8],
        "thumbnail_url": design.thumbnail.url if design.thumbnail else None,
    }


def saved_page(user, kind, platform, page):
    designs = scoped(visible_designs(), kind, platform).filter(saves__user=user)
    pager = Paginator(designs.order_by("-saves__created_at", "pk"), 12)
    current = pager.get_page(page)
    return {
        "items": [preview(d) for d in current],
        "page": current.number,
        "pages": pager.num_pages,
        "total": pager.count,
    }


class Evidence:
    """Count only distinguishing tags. A comparison is not a feature rating."""

    def __init__(self):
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


def design_context(user, task, kind, platform, limit):
    designs = list(scoped(eligible_designs(), kind, platform))
    evidence = Evidence()
    summary = taste_scores(user, designs, evidence=evidence)
    observations = summary["votes"] + summary["saves"]
    terms = tokens(task) - FILLER
    matches = task_matches(designs, task)
    matches.sort(key=lambda d: -d.personal_score)
    matches = diverse(matches)
    return {
        "scope": {"kind": kind or "all visual kinds", "platform": platform},
        "evidence": {**summary, "distinct_positive_designs": evidence.positive_count},
        "confidence": evidence.confidence(observations),
        "interpretation": (
            "Tags count saves and comparisons where only one side had the tag. "
            "Confidence describes activity and breadth, not certainty about a trait. "
            "Compare positive examples before generalizing. "
            "Ask about mixed signals; losses are not avoid rules."
            if observations
            else "No personal evidence in scope. Ask for examples or try Arena."
        ),
        "tag_signals": evidence.signals(),
        "matched_terms": sorted(terms) if matches else [],
        "references": [
            {
                **preview(d),
                "saved_since_reset": d.pk in evidence.saved,
                "wins": evidence.wins[d.pk],
                "comparisons": d.personal_comparisons,
            }
            for d in matches[:limit]
        ],
    }


def task_matches(designs, task):
    """Use the same conservative local evidence for context and decision review."""
    intent = intent_for(task)
    if intent:
        return [d for d in designs if intent.matches(d)]
    terms = tokens(task) - FILLER
    keywords = terms - VIEWPORTS
    if not keywords:
        return []
    return [
        d
        for d in designs
        if matches_viewport(terms, d) and keywords <= labels(d) | tokens(f"{d.kind} {d.industry}")
    ]
