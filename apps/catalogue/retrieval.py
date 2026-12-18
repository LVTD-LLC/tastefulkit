"""Conservative screen intent matching, independent of user and vector scores."""

import re
from dataclasses import dataclass
from typing import get_args
from urllib.parse import urlsplit

from django.db.models import Case, F, Q, Value, When

from apps.catalogue.models import Design
from apps.catalogue.schemas import State

Kind = Design.Kind
SECTION_KINDS = (Kind.HERO, Kind.CTA, Kind.NAVIGATION, Kind.FOOTER, Kind.AUTH_FORM)
ALIASES = (
    (r"(has|have|is|was|could|did)n t", r"\1 not"),
    (r"(?:has |have |is |was )?not (?:yet )?(?:been )?(paid|verified)", r"un\1"),
    (r"(?:wrong|incorrect) (password|credentials)", r"invalid \1"),
    (r"without (?:a )?password(?! (?:reset|recovery|help|link|change))", "passwordless"),
    (r"(?:forgotten|forgot|lost) (?:my |your )?password|password help", "password recovery"),
    (r"confirm (?:your )?email(?: address)?|email confirmation", "verify email"),
    (r"set up (?:two factor|2fa)(?: authentication)?", "2fa setup"),
    (r"(?:two factor|2fa) set up", "2fa setup"),
    (r"(?:choose|set) (?:a )?new password", "new password"),
    (r"set up (?:an? )?authenticator app", "setup authenticator app"),
    (r"(?:6|six) digit code", "six digit code"),
    (r"(?:generate|create|new) (?:an? )?personal access token", "new personal access token"),
    (r"switch between workspaces", "switch workspace"),
    (r"payment unsuccessful|unsuccessful payment", "payment failed"),
    (r"no data yet", "no data"),
    (r"import (?:a )?csv file|csv file import", "csv import"),
    (r"yearly", "annual"),
    (r"minimalist", "minimal"),
    (r"monthly (?:vs|versus) annual|annual (?:vs|versus) monthly", "monthly annual"),
    (r"billing switch", "billing toggle"),
    (r"(?:without|no|not) (?:a )?billing toggle", "billing not_toggle"),
    (r"(?:frequently asked questions|faqs?)(?: section)?", "faq"),
    (r"faq on (?:a |the )?pricing", "faq pricing"),
    (r"single sign on", "sso"),
    (r"(?:sign|log) ?out", "signout"),
    (r"multi factor authentication", "mfa"),
    (r"one time password", "otp"),
    (r"phone (?:number )?verification", "verify phone"),
    (r"(?:calls? to action|ctas?)(?: sections?)?", "cta"),
    (r"(?:dual|two|2) cta", "dual_cta"),
    (r"(?:single|one|1) cta", "single_cta"),
    (r"(?:create (?:an? )?|new )(workspace|project)", r"new \1"),
    (r"(?:generate|create|new) (?:an? )?access token", "new access token"),
    (r"remove (?:a )?team member", "remove member"),
    (r"(?:sign|log) (?:in|into) (?:my |your |an )?account", "signin"),
    (r"(?:sign|log) ?in", "signin"),
    (r"create (?:an? |your )?account", "signup"),
    (r"(?:two factor|2fa) authentication", "2fa"),
    (r"email (?:address )?verification|verify (?:your )?email address", "verify email"),
    (r"navbar|nav bar|navigation bar", "navigation"),
    (r"testimonials", "testimonial"),
    (r"footers", "footer"),
    (r"illustrations", "illustration"),
    (r"social (?:media )?links", "social_links"),
    (r"hero sections?|heroes", "hero"),
    (r"empty dashboards?", "emptystate dashboard"),
    (r"(?:request|send) (?:a )?password reset link", "request password reset link"),
    (r"add (?:a )?team member", "add member"),
    (r"(billing|account|notifications?) preferences", r"\1 settings"),
    (r"sign ?up|register|registration|account creation", "signup"),
    (
        r"(signin|signup) (?:using|via) (?:an? |my |your )?"
        r"(google|github|apple|microsoft|okta|sso|email|phone|passkey|username)",
        r"\1 \2",
    ),
    (r"phone (preview|mockup|demo)", r"phone_\1"),
    (r"landing pages?", "landing"),
    (r"pricing pages?", "pricing"),
    (r"copy (?:the )?api key to (?:the )?clipboard", "copy api key"),
    (r"api keys?", "apikey"),
    (r"(?:create|generate|new) (?:an? )?apikey|apikey (?:creation|generation)", "apikey creation"),
    (r"(?:no|without) (?:a )?plan comparison", "plan not_compare"),
    (r"finished loading", "not_loading"),
    (r"(loading|disabled|success|confirmation|default) states", r"\1 state"),
    (r"empty states?", "emptystate"),
    (r"error states?", "errorstate"),
    (r"inviting|invitations?|invites?", "invite"),
    (r"dashboards?", "dashboard"),
    (r"ui librar(?:y|ies)|component librar(?:y|ies)", "uilibrary"),
)
PATTERNS = [(re.compile(rf"\b(?:{pattern})\b"), label) for pattern, label in ALIASES]
SCREENS = {
    "auth_entry": Kind.AUTH_FORM,
    "signin": Kind.AUTH_FORM,
    "signup": Kind.AUTH_FORM,
    "pricing": Kind.PRICING,
    "landing": Kind.LANDING,
    "hero": Kind.HERO,
    "cta": Kind.CTA,
    "navigation": Kind.NAVIGATION,
    "footer": Kind.FOOTER,
    "dashboard": Kind.DASHBOARD,
    "uilibrary": Kind.UI_LIBRARY,
}
# Only normalize these variants for workflow detection and evidence. A brand
# named Map, a flow state or a visual modifier must keep its literal meaning.
VARIANTS = {
    "cancelled": "canceled",
    "errors": "error",
    "map": "mapping",
    "recover": "recovery",
    "switcher": "switch",
    "roles": "role",
    "permissions": "permission",
    "invoices": "invoice",
    "filters": "filter",
    "plans": "subscription",
    "comparison": "compare",
    "teammate": "team",
    "teammates": "team",
    "members": "member",
    "methods": "method",
    "notifications": "notification",
    "result": "results",
    "deletion": "delete",
    "cancellation": "cancel",
    "manage": "settings",
    "management": "settings",
    "plan": "subscription",
    "importing": "import",
    "columns": "column",
    "confirmation": "confirm",
    "rotation": "rotate",
    "update": "change",
}
WORKFLOWS = {
    Kind.AUTH_FORM: (
        {"six", "digit", "code"},
        {"authenticator", "app"},
        {"authentication", "error"},
        {"new", "password"},
        {"email", "verified"},
        {"email", "unverified"},
        {"verify", "code"},
        {"invalid", "password"},
        {"invalid", "credentials"},
        {"account", "locked"},
        {"session", "expired"},
        {"password", "recovery"},
        {"password", "changed"},
        {"one", "time", "code"},
        {"magic", "link"},
        {"sso"},
        {"signout"},
        {"mfa"},
        {"otp"},
        {"verification", "code"},
        {"resend", "code"},
        {"account", "recovery"},
        {"verify", "phone"},
        {"reset", "password"},
        {"reset", "password", "link"},
        {"request", "reset", "password", "link"},
        {"2fa"},
        {"verify", "email"},
    ),
    Kind.PRICING: ({"compare", "subscription"},),
    Kind.DASHBOARD: (
        {"personal", "access", "token"},
        {"remove", "user"},
        {"billing", "details"},
        {"change", "credit", "card"},
        {"invoice", "list"},
        {"file", "upload", "error"},
        {"no", "data"},
        {"invite", "sent"},
        {"accept", "invite"},
        {"invite", "expired"},
        {"resend", "invite"},
        {"revoke", "invite"},
        {"apikey", "created"},
        {"subscription", "canceled"},
        {"payment", "declined"},
        {"payment", "successful"},
        {"payment", "success"},
        {"payment", "pending"},
        {"invite", "accepted"},
        {"invite", "declined"},
        {"apikey", "revoked"},
        {"apikey", "rotated"},
        {"apikey", "expired"},
        {"subscription", "paused"},
        {"csv", "import", "failed"},
        {"expired", "card"},
        {"invoice", "paid"},
        {"invoice", "unpaid"},
        {"csv", "validation", "error"},
        {"csv", "import", "complete"},
        {"empty", "table"},
        {"loading", "table"},
        {"retry", "upload"},
        {"connect", "integration"},
        {"workspace", "created"},
        {"remove", "member"},
        {"invite", "pending"},
        {"workspace", "switch"},
        {"team", "settings"},
        {"assign", "role"},
        {"change", "permission"},
        {"delete", "workspace"},
        {"new", "workspace"},
        {"new", "project"},
        {"profile", "settings"},
        {"notification", "settings"},
        {"account", "settings"},
        {"workspace", "settings"},
        {"security", "settings"},
        {"privacy", "settings"},
        {"user", "settings"},
        {"email", "preferences"},
        {"search", "results"},
        {"search", "results", "filter"},
        {"transaction", "history"},
        {"payment", "history"},
        {"order", "history"},
        {"seat", "settings"},
        {"billing", "history"},
        {"download", "invoice"},
        {"settings", "subscription"},
        {"pause", "subscription"},
        {"confirm", "cancel"},
        {"trial", "expired"},
        {"add", "payment", "method"},
        {"payment", "failed"},
        {"new", "access", "token"},
        {"copy", "apikey"},
        {"csv", "preview"},
        {"csv", "export"},
        {"table", "filter"},
        {"table", "sort"},
        {"table", "pagination"},
        {"onboarding", "progress"},
        {"billing", "settings"},
        {"payment", "method"},
        {"change", "payment", "method"},
        {"apikey"},
        {"apikey", "creation"},
        {"rotate", "apikey"},
        {"revoke", "apikey"},
        {"csv", "upload"},
        {"column", "mapping"},
        {"csv", "mapping"},
        {"csv", "import"},
        {"spreadsheet", "import"},
        {"emptystate"},
        {"errorstate"},
        {"no", "results"},
        {"invite", "team"},
        {"invite", "member"},
        {"add", "member"},
        {"cancel", "subscription"},
        {"confirm", "cancel", "subscription"},
        {"upgrade", "subscription"},
        {"delete", "account"},
        {"onboarding", "checklist"},
    ),
}
FILLER = set("a an and the for in to my with build design create page ui screen form".split())


# Match adjacent phrases only. Do not treat "no results", "no account"
# or a missing provider tag as proof that an option is unavailable.
# Restrict action negation to explicit failures. "No invite sent" does not
# mean that the invite action itself is unavailable.
BLOCKED_ACTION = re.compile(
    r"\b(?:cannot|can not|unable to|can t|could not|failed to) "
    r"(apikey creation|signin|signup|signout|reset|verify|invite|accept|resend|"
    r"cancel|upgrade|pause|delete|remove|download|upload|export|import|add|"
    r"change|update|copy|rotate|revoke|switch|connect|assign)\b"
)
NEGATED = re.compile(
    r"\b(?:(?:has |have |is |was |could |can |did )?not|no|without|cannot|unable to|"
    r"can t) (?:yet |a |an |the )?(?:be |been )?"
    r"([2-6]_(?:tier|plan)|cta|dual_cta|single_cta|google|github|apple|microsoft|okta|"
    r"sso|email|phone|passkey|"
    r"testimonial|illustration|social_links|username|annual|monthly|toggle|faq|sent|expired|failed|declined|empty|errors?|"
    r"accept|verify|compare|comparison|created|canceled|cancelled|complete|loading|"
    r"locked|changed|successful|success|accepted|revoked|rotated|paused|pending)\b"
)
COUNT_WORDS = dict(zip("two three four five six".split(), "23456", strict=True))
PRICING_COUNTS = {f"{n}_{unit}" for n in COUNT_WORDS.values() for unit in ("tier", "plan")}
COUNT_PHRASE = re.compile(r"\b(two|three|four|five|six|[2-6]) (?:(pricing) )?(tier|plan)s?\b")
CTA_COUNTS = {"single_cta", "dual_cta"}
OPPOSITES = {"unpaid": "paid", "unverified": "verified"}


def exclusions(terms):
    excluded = {
        OPPOSITES.get(t, t.removeprefix("not_"))
        for t in terms
        if t in OPPOSITES or t.startswith("not_")
    }
    if excluded & {"success", "successful"}:
        excluded.update({"success", "successful"})
    if "cta" in excluded or CTA_COUNTS <= terms:
        excluded.update(CTA_COUNTS)
    counts = terms & PRICING_COUNTS
    if len({term[0] for term in counts}) > 1:
        excluded.update(counts)
    return excluded


def plain_text(text):
    # Keep prices and decimal fractions from becoming counts after punctuation removal.
    text = re.sub(
        r"(?:[$€£¥₹]|\b(?:usd|eur|gbp)|\d[.,])\s*([2-6])"
        r"(?=[- ]+(?:pricing[- ]+)?(?:plan|tier)s?\b)",
        r" price\1",
        text.casefold(),
    )
    return " ".join(re.findall(r"[^\W_]+", text))


def tokens(text):
    return normalized_tokens(plain_text(text))


def pricing_count(match):
    count, pricing, unit = match.groups()
    return f"{COUNT_WORDS.get(count, count)}_{unit}" + (" pricing" if pricing else "")


def normalized_tokens(normalized):
    for pattern, label in PATTERNS:
        normalized = pattern.sub(label, normalized)
    # Only collapse credential labels in explicit entry tasks, after verification
    # phrases have been recognized. Keep literal address/number constraints elsewhere.
    if re.search(r"\b(?:sign(?:in|up)|auth_entry)\b", normalized):
        normalized = re.sub(r"\bemail address\b", "email", normalized)
        normalized = re.sub(r"\bphone number\b", "phone", normalized)
    normalized = re.sub(
        rf"\b(cannot|can t|unable to|no|without) continue with ({PROVIDER}|phone|email|passkey)\b",
        r"\1 \2",
        normalized,
    )
    normalized = COUNT_PHRASE.sub(pricing_count, normalized)
    normalized = BLOCKED_ACTION.sub(
        lambda m: (
            "apikey not_creation"
            if m[1] == "apikey creation"
            else "not_" + VARIANTS.get(m[1], m[1])
        ),
        normalized,
    )
    normalized = NEGATED.sub(lambda m: "not_" + VARIANTS.get(m[1], m[1]), normalized)
    terms = set(normalized.split())
    if terms & CTA_COUNTS:
        terms.add("cta")
    return terms


PROVIDERS = ("google", "github", "apple", "microsoft", "okta", "sso")
PROVIDER = "|".join(PROVIDERS)

# Bare "show" and "find" can describe a UI action (show password, find my
# account). Strip them only before a recognizable design subject.
VISUAL_PREFIX = (
    r"(?:(?:warm|minimal(?:ist)?|mobile|desktop|(?:dark|light)(?: mode| theme| themed)?) )*"
)
ENTRY_SUBJECT = r"(?:sign ?in|log ?in|sign ?up|registration)"
VISUAL_SUBJECT = (
    rf"(?:(?:(?:{PROVIDER}) )?{ENTRY_SUBJECT}"
    r"|landing pages?|pricing|hero(?:es)?|footers?|testimonials? sections?|dashboards?"
    r"|(?:[2-6]|two|three|four|five|six) (?:tier|plan) pricing)"
)
REQUEST_START = re.compile(
    r"^(?:(?:can|could|would) you )?(?:please )?"
    r"(?:(?:show|give|find) me (?:some )?|i need |i want to design |i am designing |"
    r"redesign my |find (?=.+ (?:examples|references|designs?)$)|"
    rf"(?:find|show) (?=(?:an? )?(?:[1-9][0-9]? )?{VISUAL_PREFIX}{VISUAL_SUBJECT}\b))"
)
EXAMPLES_OF = re.compile(
    r"^(?:please )?(?:show |find )?(?:[1-9][0-9]? )?"
    r"(?:examples|references|inspiration|screens) (?:of|for) "
)
# Only interpret a leading number as a result count before known screen
# phrases. Keep numeric constraints such as "3 tier pricing" and "6 digit code".
EXAMPLE_COUNT = re.compile(
    rf"^[1-9][0-9]? (?={VISUAL_PREFIX}"
    rf"(?:{ENTRY_SUBJECT}|landing page|pricing(?: page)?|dashboard) (?:examples|references)$)"
)
REQUEST_END = re.compile(r" (?:examples|references|inspiration)$")


def request_subject(text):
    core = REQUEST_START.sub("", text)
    if core != text:
        core = EXAMPLE_COUNT.sub("", core)
    core = EXAMPLES_OF.sub("", core)
    subject = REQUEST_END.sub("", core)
    if subject != text:
        subject = subject.removesuffix(" screens")
    subject = re.sub(rf"\b({ENTRY_SUBJECT}) (?:forms|pages|screens)\b", r"\1", subject)
    return re.sub(r"\b(page|screen) designs$", r"\1", subject)


# Query-only shorthand: a method may be offered at either entry point.
# Never turn "continue with" in supporting copy into proof of a login.
SHARED_ENTRY = re.compile(
    rf"\b(?:continue|authentication) with (?:a |an )?({PROVIDER}|phone|email|passkey)\b"
)
PROVIDER_AUTH = re.compile(rf"\b({PROVIDER}) authentication\b")


THEME_LABEL = re.compile(r"(dark|light)(?: mode| theme| themed)?")
THEME_REQUEST = re.compile(r"\b(dark|light) (?:mode|theme|themed)\b")
BILLING_CONTROL = re.compile(r"\bbilling (?:toggle|switch)\b")
THEME_CONTROL = re.compile(r"\b(toggle|switch|switcher|selector|picker|control)\b")


def task_terms(query):
    """Strip request framing only at task boundaries, never from catalogue evidence."""
    text = plain_text(query)
    core = request_subject(text)
    core = re.sub(r"\btestimonials? sections?\b", "testimonial_section", core)
    core = SHARED_ENTRY.sub(r"auth_entry \1", core)
    core = PROVIDER_AUTH.sub(r"auth_entry \1", core)
    if "pricing" in core.split():
        core = re.sub(r"\b(annual|yearly|monthly) billing option\b", r"\1 billing", core)
    # A theme tag alone cannot prove there is a theme picker.
    # A billing switch on a dark pricing page is not a theme switch.
    # Mask just that phrase for this guard, not for evidence matching.
    controls = BILLING_CONTROL.sub("", core) if "pricing" in core.split() else core
    if not THEME_CONTROL.search(controls):
        core = THEME_REQUEST.sub(r"\1_theme", core)
    terms = normalized_tokens(core) - FILLER
    # A bare request or a viewport alone cannot substantiate a citation.
    if core != text and not terms - VIEWPORTS:
        return normalized_tokens(text) - FILLER
    return terms


CAPTURE_STATES = get_args(State)
STATE_PHRASE = re.compile(r"\b(" + "|".join(CAPTURE_STATES) + r") states?\b")


def requested_states(query, state):
    """Match explicit state phrases to moderation data, never to incidental copy."""
    normalized = " ".join(re.findall(r"[^\W_]+", query.casefold()))
    requested = set(STATE_PHRASE.findall(normalized))
    if state:
        requested.add(state)
    return requested


def with_task_state(designs, query, *, filter_mismatch=False):
    """Join only for explicit state tasks. Keep nonmatches for taste and style pins."""
    required = requested_states(query, "")
    if not required:
        return designs
    valid = Q(site__isnull=False, receipt__state__in=required) & (
        Q(viewport_width__gte=768, receipt__platform="desktop_web")
        | Q(viewport_width__lt=768, receipt__platform__in=["mobile_web", "ios", "android"])
    )
    # Empty string keeps ordinary references on the metadata-only path.
    cases = [When(receipt__isnull=True, then=Value(""))]
    if len(required) == 1:
        cases.append(When(valid, then=F("receipt__state")))
    designs = designs.annotate(task_state=Case(*cases))
    return designs.filter(task_state__isnull=False) if filter_mismatch else designs


def required_state_terms(modifiers):
    state_terms = modifiers & {"emptystate", "errorstate", "state"}
    if "state" in state_terms:
        state_terms.update(modifiers.intersection(CAPTURE_STATES))
    return state_terms


def labels(design):
    return label_terms(
        design.title,
        design.kind,
        (tag.name for tag in design.tags.all()),
        getattr(design, "task_state", ""),
    )


def label_terms(title, kind, tags, state=""):
    result = tokens(title)
    if state:
        result.update(tokens(f"{state} state"))
    themes = set()
    for tag in tags:
        field = plain_text(tag)
        result.update(normalized_tokens(field))
        if match := THEME_LABEL.fullmatch(field):
            themes.add(match[1])
    # Never infer the overall theme from "dark section", body copy or mixed tags.
    if len(themes) == 1:
        result.add(f"{themes.pop()}_theme")
    excluded = exclusions(result)
    for count in (result & PRICING_COUNTS) - excluded:
        unit = count.split("_")[1]
        result.update({unit, unit + "s"})
    direct = {t for t in result if VARIANTS.get(t, t) not in excluded}
    # Preserve individual keywords, but never assemble the phrase from
    # unrelated tags such as social-proof and legal-links.
    if "social_links" in direct:
        direct.update({"social", "links"})
    if kind == Kind.AUTH_FORM and direct & {"signin", "signup"}:
        direct.add("auth_entry")
    return direct


def workflow_terms(terms):
    result = {VARIANTS.get(word, word) for word in terms}
    if {"two", "factor"} <= result:
        result = (result - {"two", "factor"}) | {"2fa"}
    return result


# Do not credit supporting prose for a requested action, provider or state.
STRICT_TERMS = {
    Kind.AUTH_FORM: {
        "auth_entry",
        "signin",
        "signup",
        "google",
        "github",
        "apple",
        "microsoft",
        "okta",
        "expired",
        "sent",
        "verified",
        "invalid",
        "passwordless",
        "failed",
        "successful",
        "setup",
        "enter",
        "success",
        "error",
        "send",
        "resend",
        "code",
    },
    Kind.DASHBOARD: {
        "edit",
        "new",
        "confirm",
        "delete",
        "change",
        "add",
        "remove",
        "upload",
        "download",
        "preview",
        "copy",
        "export",
        "success",
        "error",
    },
    Kind.HERO: {"illustration"},
    Kind.FOOTER: {"social_links"},
    Kind.PRICING: PRICING_COUNTS | {"billing", "toggle", "faq", "monthly", "annual"},
}

VIEWPORTS = {"mobile", "desktop"}


def matches_viewport(terms, design):
    """Match the actual capture, never a mention of another breakpoint."""
    if not terms & VIEWPORTS:
        return True
    captured = "mobile" if design.viewport_width < 768 else "desktop"
    return terms & VIEWPORTS == {captured}


ENTRY_METHODS = {"password", "passwordless", "email", "phone", "username", "passkey"}
SHARED_METHODS = {*PROVIDERS, "auth_entry"}
PASSWORD_SUPPORT = re.compile(
    r"\b(?:(?:forgotten|forgot|lost|reset|recover|change|new|without|no) (?:a |my |your )?"
    r"password|password (?:recovery|reset|help|change))\b"
)


def supports_cta_count(modifiers, fields):
    """Keep count evidence local to a CTA phrase, not unrelated numbers or prose."""
    if "cta" in modifiers and "not_cta" in fields:
        return False
    return (modifiers & CTA_COUNTS) <= fields


def supports_auth_task(task, design, captured):
    return supports_auth_fields(
        task, captured, design.title, (tag.name for tag in design.tags.all())
    )


def supports_auth_fields(task, captured, title, tags):
    """Recovery links and incidental prose do not demonstrate credential entry."""
    if "auth_entry" in task and not (task & SHARED_METHODS) <= captured:
        return False
    if not task & {"signin", "signup", "auth_entry"}:
        return not recovery_entry_only(task, captured)
    methods = task & ENTRY_METHODS
    if not methods <= captured:
        return False
    if "password" not in methods or task & {"reset", "recovery", "new", "changed"}:
        return True
    for field in (title, *tags):
        normalized = " ".join(re.findall(r"[^\W_]+", field.casefold()))
        if "password" in normalized_tokens(PASSWORD_SUPPORT.sub(" ", normalized)):
            return True
    return False


def recovery_entry_only(task, evidence):
    """A login offering a recovery link isn't a capture of the next screen."""
    entries = {"signin", "signup"}
    return (
        "password" in task
        and bool(task & {"recovery", "reset", "new"})
        and not task & entries
        and bool(evidence & entries)
    )


def adjacent_search(query, kind, total, *, sections=False):
    """Suggest a separate query, never additional results or a coverage claim."""
    if total:
        return {}
    raw = task_terms(query)
    widths = raw & VIEWPORTS
    if len(widths) > 1:
        return {}
    if (
        not sections
        and kind in ("", Kind.PRICING)
        and raw - widths - {"toggle", "billing"} == {"monthly", "annual", "pricing"}
    ):
        return {
            "adjacent_search": {
                "q": " ".join([*widths, "pricing billing toggle"]),
                "scope": "Billing controls only. Do not cite as evidence of both periods.",
            }
        }
    if kind not in ("", Kind.AUTH_FORM):
        return {}
    terms = raw - {"auth", "section", "sections"}
    if workflow_terms(terms - widths) not in (
        {"password", "recovery"},
        {"password", "reset"},
    ):
        return {}
    return {
        "adjacent_search": {
            "q": " ".join([*widths, "sign in with password recovery"]),
            "scope": "Entry links only. Do not cite as a recovery or reset screen.",
        }
    }


def testimonial_capture(design, fields):
    # A tag on a full page or login form is not a standalone section.
    return (
        design.kind == Kind.OTHER
        and design.selector.strip().casefold()
        not in {"", "*", "body", "html", "html body", ":root"}
        and any(tag.name in {"testimonial", "testimonials"} for tag in design.tags.all())
        and "testimonial" in fields
    )


@dataclass(frozen=True)
class Intent:
    kind: str
    markers: set[str]
    modifiers: set[str]

    def matches(self, design):
        return bool(self.strength(design))

    def strength(self, design, *, description=False, site_name=""):
        """Description-only style evidence is a browsing fallback, not a citation."""
        modifiers = self.modifiers
        # The section browser already strips these labels. A citation using the
        # same query should not require them as literal tags on that section.
        if self.kind in SECTION_KINDS:
            modifiers = modifiers - {"section", "sections"}
        if self.kind == Kind.AUTH_FORM:
            modifiers = modifiers - {"auth"}
        if self.kind != Kind.UI_LIBRARY:
            if not matches_viewport(modifiers, design):
                return 0
            modifiers = modifiers - VIEWPORTS
        if design.kind != self.kind:
            return 0
        fields = labels(design)
        if not self.supports_evidence(design, fields, modifiers):
            return 0
        fields.update(tokens(design.industry))
        if site_name:
            fields.update(tokens(site_name))
        if modifiers <= fields:
            return 2
        if description and modifiers <= fields | tokens(design.description):
            return 1
        return 0

    def supports_evidence(self, design, fields, modifiers):
        if self.kind == Kind.OTHER and not testimonial_capture(design, fields):
            return False
        required = self.markers | required_state_terms(modifiers)
        return (
            required <= fields | workflow_terms(fields)
            and supports_cta_count(modifiers, fields)
            and supports_auth_task(self.markers | modifiers, design, fields)
        )

    def ranked(self, candidates):
        direct, incidental = [], []
        for design in candidates:
            strength = self.strength(design, description=True)
            if strength:
                design.match_basis = "task_metadata" if strength == 2 else "description"
                (direct if strength == 2 else incidental).append(design)
        return diverse(direct) + diverse(incidental)


def intent_for(query):
    return intent_from_terms(task_terms(query))


def intent_from_terms(terms):
    if "testimonial_section" in terms:
        return Intent(Kind.OTHER, {"testimonial"}, terms - {"testimonial_section"})
    # Keep the workflow route even when one of its markers is negative.
    negative = {t for t in terms if t.startswith("not_")}
    normalized = workflow_terms(terms | exclusions(negative))
    for kind, groups in WORKFLOWS.items():
        markers = set().union(*(group for group in groups if group <= normalized))
        # A state alone must not override a named screen (e.g. sign-in error state).
        if markers and markers <= {"emptystate", "errorstate"} and terms & SCREENS.keys():
            continue
        if markers:
            markers = (markers - exclusions(negative)) | negative
            modifiers = {word for word in terms if VARIANTS.get(word, word) not in markers}
            if "2fa" in markers:
                modifiers -= {"two", "factor"}
            if kind == Kind.DASHBOARD:
                modifiers.discard("dashboard")
            if kind == Kind.PRICING:
                modifiers.discard("pricing")
            markers.update(modifiers & STRICT_TERMS.get(kind, set()))
            return Intent(kind, markers, modifiers - markers)
    for word, kind in SCREENS.items():
        if word in terms or f"not_{word}" in terms:
            required = negative | (terms & STRICT_TERMS.get(kind, set()))
            return Intent(kind, required, terms - {word} - required)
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


def task_matches(designs, task):
    """Use the same conservative local evidence for context and decision review."""
    designs = (d for d in designs if getattr(d, "task_state", "") is not None)
    terms = task_terms(task)
    intent = intent_from_terms(terms)
    if intent:
        return [d for d in designs if intent.matches(d)]
    keywords = terms - VIEWPORTS
    if not keywords:
        return []
    return [
        d
        for d in designs
        if matches_viewport(terms, d) and keywords <= labels(d) | tokens(f"{d.kind} {d.industry}")
    ]
