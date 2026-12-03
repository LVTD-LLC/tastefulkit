# Product analytics

When configured, PostHog starts automatically for visitors and signed-in users.
There is no opt-in banner. DOM autocapture is disabled, and pageviews are emitted
manually only for the allowlisted marketing, auth, blog, and docs routes in
`apps/core/context_processors.py`.

## Privacy contract

- Never send passwords, form values, API keys, payment identifiers, full URLs,
  query strings, or private route parameters to PostHog.
- Browser events use normalized Django route templates. Referrers are reduced
  to their origin and domain.
- Campaign values are limited to `utm_source`, `utm_medium`, `utm_campaign`,
  `utm_content`, `utm_term`, and `campaign_id`. Advertising click IDs are
  removed.
- Authenticated browser and server events share the profile ID as their
  `distinct_id`. Server events include `event_version`, `environment`,
  `profile_id`, and `current_state`; they do not include email addresses.
- Browser startup clears the retired banner’s SDK opt-out state. Do not label
  these events as an explicitly opted-in cohort.
- Logout resets the PostHog browser identity.



## Attribution

The browser stores sanitized first-touch and latest-touch attribution for up to
180 days. PostHog person properties use `first_touch_*` and
`current_touch_*` names. Untagged internal navigation does not erase the latest
campaign.

## Event contract

Event names are lowercase snake case and describe completed actions. The
starter includes:

- `tastefulkit_signup_completed`
- `tastefulkit_user_logged_in`
- `tastefulkit_account_deleted`
- `tastefulkit_checkout_started` when Stripe is enabled
- `tastefulkit_marketing_cta_clicked` for annotated calls
  to action

For a UI library guide, filter the marketing CTA event to the guide's
`public_content_path`, `cta_location=article_body`, and
`destination=/ui-libraries/:id/` to count clicks directly to a library.
The separate destination `/ui-libraries/` counts clicks into the directory.
Neither measures a click **from** a directory result: the directory cards
have no selection event, and the directory and detail routes are outside
the manual pageview allowlist. Report that step as unmeasured, not zero.
Do not infer the selected library, search text, signup or organic source
from these counts. See [public content measurement](docs/public-content-analytics.md).

Add product-specific activation and retention events in
`apps/core/analytics.py`, and call `track_event()` only after the action has
succeeded. Keep properties bounded and avoid copying model fields wholesale.
Signup, checkout, and account deletion events flush the server SDK queue before
their worker finishes.

## PostHog project setup

- Send browser and server events to the same PostHog project.
- Set `POSTHOG_BROWSER_HOST` to a first-party reverse proxy in production when
  possible. It must forward PostHog ingestion and static asset paths without
  caching ingestion responses.
- Keep `POSTHOG_HOST` on the regional PostHog ingestion endpoint for server
  capture.


- Exclude non-production and staff traffic before using dashboards for product
  or marketing decisions.
- Validate one unique UTM through landing and signup before launching paid
  acquisition.
