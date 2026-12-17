"""Conservative screen intent matching, independent of user and vector scores."""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from apps.catalogue.models import Design

Kind = Design.Kind
ALIASES = (
    (r"(?:sign|log) ?in", "signin"),
    (r"sign ?up|register|registration|account creation", "signup"),
    (r"landing pages?", "landing"),
    (r"pricing pages?", "pricing"),
    (r"api keys?", "apikey"),
    (r"(?:create|generate|new) (?:an? )?apikey|apikey (?:creation|generation)", "apikey creation"),
    (r"empty states?", "emptystate"),
    (r"error states?", "errorstate"),
    (r"inviting|invitations?|invites?", "invite"),
    (r"dashboards?", "dashboard"),
    (r"ui librar(?:y|ies)|component librar(?:y|ies)", "uilibrary"),
)
PATTERNS = [(re.compile(rf"\b(?:{pattern})\b"), label) for pattern, label in ALIASES]
SCREENS = {
    "signin": Kind.AUTH_FORM,
    "signup": Kind.AUTH_FORM,
    "pricing": Kind.PRICING,
    "landing": Kind.LANDING,
    "dashboard": Kind.DASHBOARD,
    "uilibrary": Kind.UI_LIBRARY,
}
WORKFLOWS = (
    {"billing", "settings"},
    {"apikey"},
    {"apikey", "creation"},
    {"csv", "mapping"},
    {"emptystate"},
    {"errorstate"},
    {"invite", "team"},
    {"cancel", "subscription"},
)
FILLER = set("a an and the for in to my with build design create page ui screen form".split())


def tokens(text):
    normalized = " ".join(re.findall(r"[^\W_]+", text.casefold()))
    for pattern, label in PATTERNS:
        normalized = pattern.sub(label, normalized)
    return set(normalized.split())


def labels(design):
    result = tokens(design.title)
    for tag in design.tags.all():
        result.update(tokens(tag.name))
    return result


@dataclass(frozen=True)
class Intent:
    kind: str
    markers: set[str]
    modifiers: set[str]

    def matches(self, design, *, description=False):
        if design.kind != self.kind:
            return False
        fields = labels(design)
        if not self.markers <= fields:
            return False
        if description and self.modifiers:
            fields.update(tokens(design.description))
        fields.update(tokens(design.industry))
        return self.modifiers <= fields


def intent_for(query):
    terms = tokens(query) - FILLER
    markers = set().union(*(group for group in WORKFLOWS if group <= terms))
    if markers:
        return Intent(Kind.DASHBOARD, markers, terms - markers - {"dashboard"})
    for word, kind in SCREENS.items():
        if word in terms:
            required = {word} if kind == Kind.AUTH_FORM else set()
            return Intent(kind, required, terms - {word})
    return None


def diverse(designs):
    """Show one result per source before repeats; never drop additional matches."""
    first, rest, seen = [], [], set()
    for design in designs:
        source = design.site_id or urlsplit(design.source_url).hostname or design.pk
        (rest if source in seen else first).append(design)
        seen.add(source)
    return first + rest


def related_ids(ranked, literal):
    """Ignore weak neighbours and the long cosine tail, not strong literal results."""
    scores = [(pk, score) for pk, score in ranked if pk not in literal]
    if not scores:
        return []
    floor = max(0.70, scores[0][1] - 0.06)
    return [pk for pk, score in scores if score >= floor][:48]
