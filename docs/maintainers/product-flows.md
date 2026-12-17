# Incremental product flow ingestion (maintainers only)

Scout: collect only an owned demo, explicitly permitted recording or licensed
sequence with redistribution rights. Record permission evidence privately.
Never scrape a competitor library, impersonate users, use production accounts,
bypass access controls or include secrets, personal data or customer records.
Use synthetic data in the approved demo. Do not invent missing transitions.

1. Choose one task and platform. Capture the ordered states, including real errors
   or alternatives where observed. Use a disposable demo tenant. Confirm every
   individual screen is cleared for **public** display before submitting it:
   individual design ingestion publishes immediately, independent of flow review.
2. Follow [prepared design ingestion](design-ingestion.md) for each unique screen,
   with the same canonical site. Reuse an existing ID when appropriate. Distinct
   states on the same URL need distinct real capture selectors or stable public
   demo routes. If the fingerprint would collide, stop rather than overwrite a
   different state. For motion include the permitted MP4 and notes there.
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
- Rights basis: owned, licensed or permission. Title and pattern: 1–160 characters.
  Objective, action and optional alternative: 1–400. State: default, empty,
  loading, error, success, confirmation or disabled. Use plain text without controls.
- Keep a private ledger of key, IDs, payload digest, revision and review status.
  On timeout replay identical input. New keys return 201 (draft, revision 1).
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
