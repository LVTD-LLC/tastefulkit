# Incremental product flow ingestion (maintainers only)

Check the [retrieval benchmark](retrieval-benchmark.md) before choosing a task.

Scout: follow the [screenshot review](design-ingestion.md#screenshot-review)
for each state. Keep the evidence private. For recordings require ownership,
a license covering redistribution or explicit permission.
Never scrape a competitor library, impersonate users, use production accounts,
bypass access controls or include secrets, personal data or customer records.
Use synthetic data in the approved demo. Do not invent missing transitions.

1. Choose one task and platform. Capture the ordered states, including real errors
   or alternatives where observed. Use a disposable demo tenant. Confirm every
   individual screen is cleared for **public** display before submitting it.
   Moderation limits discovery; storage and indexing are not a private vault.
2. Follow [prepared design ingestion](design-ingestion.md) to prepare assets,
   but use the **screen capture** endpoint below for new states. Keep the same
   canonical site. Capture each state as observed, even when URL, selector and
   viewport are identical. Never change a selector or add URL parameters just
   to force uniqueness. Use existing published design IDs where appropriate.
   For motion include the permitted MP4 and notes. Review each new screen in
   Django admin → Designs (search by capture key), confirm the site, inspect
   the files, check consent and publish only cleared screens.
3. Save the returned IDs and a stable lowercase hyphenated key per task, variant
   and platform. Submit the full sequence to the private superuser-only endpoint
   below. No URLs or assets are fetched. Do not put keys in command arguments
   or logs. Example for an authorized staging run only, using existing IDs:

```python
import os
import httpx

payload = {
    "key": "demo-team-invite-desktop",
    "title": "Invite a teammate",
    "objective": "Send an invitation from the team screen",
    "platform": "desktop_web",
    "rights_basis": "owned",
    "steps": [
        {"design_id": os.environ["TEAM_ID"], "pattern": "Team invite",
         "state": "empty", "action": "Choose Invite and enter a demo address"},
        {"design_id": os.environ["SENT_ID"], "pattern": "Invitation receipt",
         "state": "success", "action": "Return to the team list",
         "alternative": "Invite another teammate"},
    ],
}
response = httpx.post(
    "https://staging.example.org/api/v1/flows", json=payload, timeout=20,
    headers={"Authorization": "Bearer " + os.environ["ADMIN_KEY"]},
)
response.raise_for_status()
print(response.json())  # id, revision, published only
```

- Send 2–24 distinct published, ready visual IDs. Width must be at least 768
  for desktop_web and below 768 for mobile_web, ios or android. Platform is
  contributor-attested; do not label a responsive website as native.
- Rights basis: `owned`, `licensed`, `permission` or `no_prohibition_found`.
  The last value records a completed review of still screenshots only, never
  an unchecked source or an affirmative grant. Title and pattern: 1–160 characters.
  Objective, action and optional alternative: 1–400. State: default, empty,
  loading, error, success, confirmation or disabled. Use plain text without controls.
- Keep a private ledger of key, IDs, payload digest, revision and review status.
  On timeout check the submission below before any retry. New keys return
  201 (draft, revision 1).
  Identical retries return 200 without changing moderation. Changes require
  expected_revision equal to the current revision, increment it and return to
  draft. A stale or conflicting submission returns 409: stop for review. Fix
  422 inputs; never retry 401 with another identity automatically.
- In Django admin open Product flows, verify provenance and all linked captures
  in order against the objective, then check Published. Uncheck to withdraw.
  Missing, hidden, replaced or reassigned captures suppress the entire sequence.
  After a replacement resubmit with the reviewed revision and review again.
  Verify with search_product_flows and get_product_flow. No seed data or
  scheduled collector is installed by this change.

## Submit a screen before assembling the flow

Use only the hidden superuser endpoint `POST /api/v1/screen-captures`. Do **not**
use the general design POST for new flow captures: it publishes on creation.
Send the same multipart fields, plus the required `site`, visual `kind` and
`capture` fields **inside payload**. Use public, stable URLs without queries,
fragments, private identifiers or credentials. Review image metadata as well as pixels.
Never submit real API keys, billing records, inbox data or other users' content.

Example: in an authorized staging environment, start from a complete,
pre-reviewed local bundle for one state (not a template with made-up vectors).
Do not print request data, response bodies, asset links or keys.

```python
import json
import os
from pathlib import Path

import httpx

payload = json.loads(Path("payload.json").read_text())
payload.update(
    kind="dashboard",
    site={"name": "Demo", "url": "https://example.org/"},
    capture={
        "key": "demo-team-desktop-empty-v1",
        "platform": "desktop_web",
        "state": "empty",
        "rights_basis": "owned",
    },
)
response = httpx.post(
    "https://staging.example.org/api/v1/screen-captures",
    headers={"Authorization": "Bearer " + os.environ["ADMIN_KEY"]},
    data={"payload": json.dumps(payload)},
    files={
        "screenshot": ("screen.png", Path("screen.png").read_bytes(), "image/png"),
        "thumbnail": ("thumb.png", Path("thumb.png").read_bytes(), "image/png"),
        "design_md": ("DESIGN.md", Path("DESIGN.md").read_bytes(), "text/markdown"),
    },
    timeout=60,
)
response.raise_for_status()
receipt = response.json()  # id + current published boolean
```

- Choose a globally unique, stable key (1–100 lowercase letters/digits, single
  hyphens between groups) per product, task, platform, state and version.
  A new key returns 201 with published=false. Replaying the same normalized
  metadata and files returns 200 with current visibility, never republishes
  withdrawn screens and never reindexes. Preserve timestamps and file bytes.
- After timeout or 503, retry the same bundle. A changed bundle under the same
  key returns 409. Stop and inspect the private ledger. If genuinely replacing
  a capture, use a new versioned key, approve the new screen and resubmit the
  flow with the previous revision. Never set replace_existing. Withdraw obsolete
  references explicitly after reviewing their other uses.
- A flow can only use published captures. State, platform and rights basis must
  agree with each keyed receipt. Repeating identical screenshot bytes under
  different keys does not constitute a transition. Review for near-duplicates,
  missing actions and ordering manually as well.

## Offline preflight before submission

Use a local development checkout with local settings and no production credentials.
Keep each **trusted** bundle outside the repo in a private directory with
`payload.json` (final UTF-8 JSON after the update above, ≤128 KiB),
`screen.png`, `thumb.png`, `DESIGN.md` and optional `motion.mp4` paired with
motion_notes. Use regular files, not symlinks. Pass 1–24 directories in order:

```sh
DJANGO_SETTINGS_MODULE=tastefulkit.local_settings uv run --offline --no-sync python manage.py preflight_screens /private/01 /private/02
```

The command runs the screen schema, URL structure, guide, image and video
validators without DNS, database access or upload. Multiple bundles must share
site origin, platform and rights basis, with distinct keys and distinct decoded
screenshots. Changing PNG compression or adding metadata does not make a new
state. Preflight compares exact RGBA pixels after orientation, not perceptual
similarity. This local check does not alter byte-sensitive server receipts.
Preflight also rejects detected text, comments, EXIF, XMP and Photoshop
metadata in screenshots and thumbnails. Export clean copies locally, apply
orientation before stripping tags, inspect both images and rerun before the
first submission. Never change files for a retry under an existing key.
This is a local guard, not a sanitizer: it cannot detect every metadata
format or check video metadata. Review all files manually.

Success returns JSON with `offline: true` and ordered `digests` matching the
server's normalized capture receipts. Keep them private for retry comparisons.
On a nonzero exit, fix the indicated screen and rerun the entire set. No partial
receipt list is emitted. This does **not** check DNS, existing keys, permissions,
sensitive content, near-duplicates or actual transitions. Review manually;
submission via the private API and moderation are still required.

### Check an ordered plan before uploading

For a new sequence of 2–24 staged screens, pass `--plan /private/plan.json`
before the directories. Use a regular UTF-8 JSON file (≤128 KiB). For example:

```json
{
  "key": "demo-team-invite-desktop",
  "title": "Invite a teammate",
  "objective": "Send an invitation from the team screen",
  "platform": "desktop_web",
  "rights_basis": "owned",
  "steps": [
    {"capture_key": "demo-team-empty", "pattern": "Team invite",
     "state": "empty", "action": "Choose Invite and enter a demo address"},
    {"capture_key": "demo-team-sent", "pattern": "Invitation receipt",
     "state": "success", "action": "Return to the team list",
     "alternative": "Invite another teammate"}
  ]
}
```

Use the flow submission fields (including optional `expected_revision`), but
replace each `design_id` with the exact `capture_key` from that folder's
`payload.json` → `capture.key`. Order, state, platform and rights must agree.
By default output stays digest-only; the plan is not part of a capture's fingerprint.
Review the plan text separately and rerun after changes. Only after moderation,
use the resolver below to replace each `capture_key` with a verified `design_id`.
Never submit the plan to the draft endpoint. Current revision, visibility
and the actual site links are checked server-side, not inferred locally.

### Predict screen matches locally

Before submission, check a **public** benchmark phrase of up to 300 characters.
Don't put secrets or private text in command arguments.

```sh
DJANGO_SETTINGS_MODULE=tastefulkit.local_settings uv run --offline --no-sync python manage.py preflight_screens --task "team invite" --plan /private/plan.json /private/01 /private/02
```

This adds `screen_matches` to the normal digest report without changing any
digest. For example, `{"standalone": [], "steps": [1]}` means only the first
planned step has enough metadata for this screen query. Positions start at
1 in directory order. Without a plan only `standalone` is returned. Both
lists can include the same position; public search prefers a matching step.

The prediction uses the supplied site name, capture metadata, normalized tags,
viewport, state and, for steps, the pattern and action. The overall objective
and optional alternatives do not count as evidence for individual screens.
An empty list is a valid result. Check whether the task is actually visible,
not whether you can add keywords. Never invent labels or steps to get a hit.
This is not a content review or a guarantee of placement. Existing site names,
publication, revisions and filters can change results. Verify the moderated
screens with `search_product_screens` after publication.

## Incremental collection checklist

Choose one missing task per run, verify the existing inventory first, and
record **missing** rather than submitting an unobserved state. Suggested paths
in authorized disposable demos only:

- Empty dashboard → add first record → populated table; capture filters and a
  zero-result search separately from the account's initial empty state.
- Team invite → invalid synthetic address → corrected confirmation. Disable delivery.
- API key form → validation → masked success. Use a simulator that generates no secrets.
- Billing settings → cancellation options → confirmation dialog. No live charges or cancellation.
- CSV import → field mapping → validation error → corrected preview. Synthetic rows only.
- Onboarding → choices → first usable screen; document skip only if observed.

Keep a private per-run inventory of review evidence, versioned keys, IDs,
review decisions and genuine gaps. Do not mix platform variants or submit slides
of the same screenshot. This checklist does not authorize collection or publication.

Published, ready screen captures with a site can be found independently via
the Screens tab and search_product_screens before a journey is approved.
Only state and platform from the receipt are public. A matching flow step
takes precedence over a duplicate standalone listing. Hiding a flow does not
withdraw independently published screens; moderate each design separately.

## Reconcile a batch before retrying

After a timeout or between scheduled runs, compare the ledger against the
hidden superuser-only `POST /api/v1/screen-captures/check` endpoint. Use the
original submitting identity and an approved host. This is a read, not an
upload. It checks the original bundle receipt, not today's asset bytes.

```python
# keys: capture keys from the same ordered payloads used for preflight
# preflight: parsed JSON from a successful preflight_screens run
entries = [
    {"key": key, "digest": digest}
    for key, digest in zip(keys, preflight["digests"], strict=True)
]
response = httpx.post(
    "https://staging.example.org/api/v1/screen-captures/check",
    headers={"Authorization": "Bearer " + os.environ["ADMIN_KEY"]},
    json={"entries": entries},
    timeout=20,
)
response.raise_for_status()
checks = list(zip(entries, response.json(), strict=True))
```

Send 1–24 unique keys and lowercase SHA-256 digests in the body, never in
the URL. Keep inputs and results private. Results are in request order:

- **missing**: no current receipt. Check the ledger for withdrawals or
  deletions before retrying the original approved bundle. Not permission to publish.
- **conflict**: different bundle or submitter. Stop and ask a maintainer.
  Neither this nor missing returns a design ID.
- **withheld**: exact receipt with ID, but not currently discoverable as a
  standalone screen. Check moderation, site, platform and capture readiness.
  Do not auto-republish.
- **ready**: exact receipt with ID, discoverable as a standalone screen.
  Verify the sequence manually. The flow endpoint rechecks eligibility,
  state, site, rights and platform at submission.

Never log request or response bodies. Handle 401 and 422 as above. If the
check fails, do not interpret a missing response as a missing receipt.

## Resolve an ordered plan without creating a draft

After all screens are ready, use the same superuser identity, reviewed plan
and ordered ledger entries from preflight. This hidden endpoint checks the
original receipt digests, not the current bytes. It does not reserve a key,
check the flow revision, create a draft or publish anything.

```python
response = httpx.post(
    "https://staging.example.org/api/v1/flows/resolve",
    headers={"Authorization": "Bearer " + os.environ["ADMIN_KEY"]},
    json={"plan": plan, "entries": entries},
    timeout=20,
)
response.raise_for_status()
candidate = response.json()
```

A 200 response is a complete candidate for the separate private flow POST.
Review every action and ID against the ledger first. Preserve the reviewed
`expected_revision`; submission rechecks current visibility and conflicts.
A 409 means at least one receipt is unavailable, belongs to another submitter
or has a different digest. Reconcile with the batch check; never guess IDs.
A 422 means invalid input, incorrect ledger order or incompatible captures
(e.g. different sites). Neither failure returns a partial mapping.

## Check a flow after a timeout

Use the hidden superuser-only `POST /api/v1/flows/check` with the original
submitter and the **exact JSON submitted to the draft endpoint**, not the
plan. This operation never creates or updates a flow. Do not retry a write
just to discover its status: it could create a previously withdrawn draft.

```python
response = httpx.post(
    "https://staging.example.org/api/v1/flows/check",
    headers={"Authorization": "Bearer " + os.environ["ADMIN_KEY"]},
    json=candidate,
    timeout=20,
)
```

- **200**: the current manifest matches. Record the returned ID, revision and
  publication flag privately. This confirms content, not whether a specific
  request arrived. As with identical retries, `expected_revision` is a write
  precondition, not part of the content. Check unexpected revisions manually.
- **404**: no current flow at this key. Check for withdrawals before deciding
  whether another submission is authorized.
- **409**: different submitter or manifest, including replaced screenshots.
  Stop for review; do not increment the revision automatically.
- **422**: invalid input or captures no longer eligible. Capture validation
  precedes key lookup. Review the screens before retrying.
- **401** or network failure: status unknown. Never switch identities or
  assume the original write failed. Keep request and response bodies private.

## Delegated publication

When expressly authorized to perform final review, the same active superuser can
publish via a separate private POST instead of Django admin. Only fresh screen
creation and new flow drafts (including a changed revision) return a private
`X-Review-Version` header. Keep it with the private receipt. It is not returned
on duplicate submission or reconciliation.

- Inspect the held captures by ID with admin detail. Compare actual file hashes,
  guide, site, metadata and review evidence to the reviewed local files.
  POST `/api/v1/screen-captures/publish` with `entries`: the original key/digest
  pairs plus each returned `id` and `review_version`. Approval is atomic for
  the batch. Confirm ready status and public detail for every screen.
- Resolve, inspect, submit and check the draft as above. Verify the order,
  actions, source and every linked screen. POST `/api/v1/flows/publish` with
  `id`, `revision`, `review_version` and the submitted `manifest`. Confirm the
  published flag, then verify actual public flow detail and search.
- No implicit approval on upload or replay. Stop on missing versions, a change,
  withdrawal or conflict. Reconcile uncertain requests by reading, not retrying.
  Do not mint another key or edit a manifest to override moderation.
