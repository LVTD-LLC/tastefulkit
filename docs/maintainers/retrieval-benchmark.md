# Measure public reference coverage

Before sourcing new captures, check what a connected assistant can actually
find. Run from the repository root with an active ordinary account's
`TASTEFULKIT_API_KEY` supplied by your secret manager. Do not pass keys as
arguments or save them in reports.

```sh
uv run python scripts/benchmark_retrieval.py
```

This opt-in check makes 45 sequential read-only searches against the hosted
MCP endpoint and two public revision checks. It does not read account
preferences, fetch images, submit content or change votes. CI runs only
mocked requests. The output contains counts and flags, not response bodies,
signed links or IDs of individual references.

- **Designs** counts all hits, including description fallback. Compare
  `direct_in_sample` with `sample` for the first five results. This measures
  metadata support, not visual correctness.
- **Reviewed screen matches** counts standalone captures and matching steps.
  A capture can appear in more than one journey. **Journeys** counts matching
  flows, including objective matches. A flow alone does not establish that a
  particular step shows the requested UI.
- **Exit 0** means the six positive controls retained direct evidence and no
  routing, version or flow checks failed. Product gaps are allowed.
  **Exit 1 with JSON** means investigate the flags before using the counts.
  **No report** means incomplete. Check authentication, health and revision
  stability before retrying. Catalogue edits can change results even when the
  deployed code is unchanged.

## Baseline and next action

On 2026-12-18 at revision `57e2663`, all 26 sampled results across sign in,
sign up, minimal pricing, warm landing page, dual-CTA hero and three-tier
pricing had direct metadata support. None of the 15 queries found reviewed
product screens or journeys. The nine product tasks also returned no design
hits. An empty result means no match for that query, not proof of an empty
catalogue.

For each task in `no_reviewed_screen`, try alternate wording and inspect
candidate screenshots before assuming a collection gap. Prioritize a cleared
team invite or CSV mapping sequence with a real validation failure and
recovery. Follow [incremental ingestion](product-flows.md) for permissions,
private submission and moderation. Rerun after publication and inspect the
actual steps before claiming coverage. Do not relax matching to fill gaps.
