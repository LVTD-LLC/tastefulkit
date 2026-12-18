---
version: alpha
name: "TastefulKit"
description: "Default SaaS design system for TastefulKit. Replace these tokens and notes as the product identity matures."
colors:
  primary: "#15803D"
  primary-hover: "#166534"
  primary-soft: "#DCFCE7"
  secondary: "#0F172A"
  secondary-soft: "#E2E8F0"
  accent: "#2563EB"
  neutral: "#F8FAFC"
  surface: "#FFFFFF"
  surface-muted: "#F1F5F9"
  surface-dark: "#020617"
  border: "#E2E8F0"
  border-dark: "#1E293B"
  text: "#0F172A"
  text-muted: "#475569"
  text-inverse: "#FFFFFF"
  success: "#166534"
  warning: "#F59E0B"
  danger: "#DC2626"
typography:
  headline-display:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 60px
    fontWeight: 800
    lineHeight: 1
    letterSpacing: -0.04em
  headline-lg:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 48px
    fontWeight: 800
    lineHeight: 1.05
    letterSpacing: -0.035em
  headline-md:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 30px
    fontWeight: 700
    lineHeight: 1.15
    letterSpacing: -0.025em
  headline-sm:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 24px
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: -0.015em
  body-lg:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 18px
    fontWeight: 400
    lineHeight: 1.65
  body-md:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 16px
    fontWeight: 400
    lineHeight: 1.65
  body-sm:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.55
  label-md:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.3
  label-caps:
    fontFamily: Inter, ui-sans-serif, system-ui, sans-serif
    fontSize: 12px
    fontWeight: 700
    lineHeight: 1
    letterSpacing: 0.08em
  code-sm:
    fontFamily: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace
    fontSize: 13px
    fontWeight: 500
    lineHeight: 1.6
rounded:
  none: 0px
  sm: 6px
  md: 10px
  lg: 14px
  xl: 16px
  full: 9999px
spacing:
  xs: 4px
  sm: 8px
  control: 12px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
  3xl: 64px
  section-y: 96px
  page-x: 24px
  container: 1200px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.text-inverse}"
    typography: "{typography.label-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.control}"
  button-primary-hover:
    backgroundColor: "{colors.primary-hover}"
    textColor: "{colors.text-inverse}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.secondary}"
    typography: "{typography.label-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.control}"
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.text-inverse}"
    typography: "{typography.label-md}"
    rounded: "{rounded.md}"
    padding: "{spacing.control}"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.xl}"
    padding: "{spacing.lg}"
  card-muted:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.text}"
    rounded: "{rounded.xl}"
    padding: "{spacing.lg}"
  app-shell:
    backgroundColor: "{colors.neutral}"
    textColor: "{colors.text}"
  nav:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.none}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "{spacing.control}"
  badge-success:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.success}"
    typography: "{typography.label-caps}"
    rounded: "{rounded.full}"
    padding: "{spacing.sm}"
  badge-warning:
    backgroundColor: "{colors.warning}"
    textColor: "{colors.surface-dark}"
    typography: "{typography.label-caps}"
    rounded: "{rounded.full}"
    padding: "{spacing.sm}"
  badge-neutral:
    backgroundColor: "{colors.secondary-soft}"
    textColor: "{colors.secondary}"
    typography: "{typography.label-caps}"
    rounded: "{rounded.full}"
    padding: "{spacing.sm}"
  link:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.accent}"
    typography: "{typography.body-md}"
  divider-light:
    backgroundColor: "{colors.border}"
    height: 1px
  divider-dark:
    backgroundColor: "{colors.border-dark}"
    height: 1px
  muted-copy:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text-muted}"
    typography: "{typography.body-sm}"
---

# TastefulKit Design System

## Overview

This file is the project-level design source of truth for humans and AI coding agents. It follows the public Google Labs Code [`DESIGN.md`](https://github.com/google-labs-code/design.md) alpha format: YAML design tokens first, then markdown guidance explaining how to apply them.

The default style is intentionally generic for a modern Django SaaS product: clean, trustworthy, accessible, and easy to customize after generation. Treat this as a starting point, not a permanent brand identity. The default register is product UI with marketing surfaces: authenticated screens should feel quiet and task-focused, while landing/pricing pages can be more expressive without becoming decorative.

When the product direction is clearer, update this file before making broad UI changes. Keep the tokens and prose aligned so different agents and tools produce consistent interfaces.

## Brand identity

The approved logo is the reference stack: three ascending, slightly slanted cards
representing a curated collection of real design references. The source vector is
`frontend/static/brand/reference-stack.svg`; the shared `brand_mark.html` component
pairs it with the existing bold, tightly tracked sans-serif TastefulKit wordmark.
Use the ink-colored mark on light surfaces and its white inversion on dark
surfaces. Keep the mark square and preserve the gaps between cards; never stretch
it or add gradients or shadows. The header/footer icon is 36px, with a 10px gap
before the wordmark. Browser/touch icons use the inverse mark on a dark tile.
`frontend/static/brand/social-preview.svg` is the editable source of the PNG
preview used for social sharing. Keep all brand variants consistent with the
reference-stack silhouette.

Arena uses `frontend/static/brand/arena-social-preview.png`, rendered from the
self-contained HTML in `frontend/src/brand/`. Keep its real reference comparison,
dark ink and terracotta palette, bold italic headline, and central VS. readable
at feed size. Its angled matchup composition is specific to this social artwork.

## Social previews

The homepage uses `frontend/src/brand/home-social-preview.html` and its 2× PNG.
Public utility pages and docs use `apps/pages/social_images.py`: warm paper, ink,
terracotta, the reference-stack mark, and a locally bundled Inter font (SIL OFL).
Design cards pair the title with the prepared thumbnail. These derivative images
never replace catalogue assets. Keep text within three measured lines, crop
reference previews from the top, and retain readable branding at feed size.

## Colors

The default palette uses practical SaaS neutrals with one confident primary color.

- **Primary (#15803D):** Main action color for CTAs, selected states, success-adjacent highlights, and the most important conversion path.
- **Secondary (#0F172A):** Deep slate for headlines, app chrome, and high-contrast UI surfaces.
- **Accent (#2563EB):** Secondary action/link color. Use it for navigation emphasis and informational affordances, not the main conversion path.
- **Neutral/Surface (#F8FAFC / #FFFFFF / #F1F5F9):** Light surfaces for pages, cards, forms, dashboards, and marketing sections.
- **Semantic colors:** Green for success, amber for warning, red for destructive or error states.

If your generated project needs a different brand, start by changing `primary`, `primary-hover`, `primary-soft`, and `accent`, then review button, badge, and link components.

Check contrast whenever colors move. Body copy, helper text, labels, placeholders, and disabled-but-readable text must meet WCAG AA contrast on both light and dark surfaces. Gray text on tinted backgrounds often fails; use a darker shade of the surface hue or move closer to `text`.

## Typography

Use a system sans-serif stack for speed, reliability, and low setup friction. Add a brand font later only if it improves the product enough to justify the dependency.

- **Headlines:** Bold with restrained tight tracking for landing pages, docs intros, and major empty states. Keep display tracking at `-0.04em` or looser.
- **Body:** 16px default with generous line height for readable forms, settings pages, docs, and dashboards.
- **Labels:** Medium-weight labels for form controls and action buttons.
- **Caps labels:** Reserve these for real metadata and status badges. Let headings stand on their own instead of adding decorative eyebrows.
- **Code:** Monospace for API examples, environment variables, commands, tokens, and identifiers.

Product UI should use fixed type sizes rather than viewport-fluid typography. Reserve hero-scale type for true public heroes; inside app panels, settings pages, dashboards, modals, and cards, keep headings compact enough that controls and content remain scannable. Use `text-wrap: balance` on headings and `text-wrap: pretty` on prose where supported.

## Layout

Use simple responsive layouts that work well for server-rendered Django pages.

- Keep page content inside a centered max-width container (`1200px`) with `24px` mobile-safe horizontal padding.
- Use generous vertical rhythm on marketing pages and tighter spacing in authenticated app screens.
- Use a single-column public hero by default: one clear promise, one short explanation, and one primary action. Put evidence and product detail in the following section rather than in a competing hero-side card.
- Prefer boring, predictable structure: single column on mobile, 2-column feature areas, and 3-column card groups only when content is truly symmetrical.
- Forms should be narrow enough to scan comfortably. Dashboards can use wider containers, but avoid dense data walls without hierarchy.
- Design empty, loading, error, and success states as first-class UI, not afterthoughts.
- Give fixed-format UI, such as toolbars, icon buttons, counters, tables, and cards, stable dimensions so hover states, labels, and dynamic content do not shift the layout.

## Elevation & Depth

Depth should come from borders, spacing, and subtle shadows.

- Default cards use light backgrounds, clear borders, and rounded corners.
- Use shadows only for overlays, menus, modals, and important hover states.
- Dark surfaces are reserved for headers, footers, code examples, and high-contrast hero sections.
- Avoid heavy glassmorphism, noisy gradients, and decorative effects that make forms or tables harder to read.
- Avoid the ghost-card pattern: a 1px border plus a large soft drop shadow on the same card, button, input, or panel. Pick a clear border or a purposeful elevation.

## Shapes

The default shape language is friendly but restrained.

- Use compact `10px`-`12px` radii for primary actions and navigation CTAs.
- Use `10px`–`16px` radius for inputs, cards, panels, and modal containers.
- Use full-radius badges for status labels.
- Keep radius choices consistent within each screen; inconsistency makes generated products feel stitched together.

## Components

- **Primary button:** Primary background, white text, compact radius, medium-bold label. Use for the single most important action in a section.
- **Secondary button:** White or muted background, slate text, border when needed. Use for navigation, cancel, and lower-priority actions.
- **Danger button:** Red background, white text. Use only for irreversible destructive actions and pair with confirmation UI.
- **Cards:** White/muted surfaces with rounded corners and borders. Keep one clear purpose per card.
- **Forms:** Visible labels, clear helper/error text, high-contrast focus rings, and full-width controls on mobile.
- **Navigation:** Use compact monospaced navigation, a restrained logo mark, clear current-page state, auth/account actions, and accessible native mobile behavior.
- **Page structure:** Prefer border-led sections and whitespace over walls of nested cards. Use cards only when the content is a genuinely independent object.
- **Tables/lists:** Prioritize scanability: sticky or repeated context where needed, muted metadata, and explicit empty states.
- **Docs/code blocks:** Monospace code, copyable commands when possible, and examples that match the generated project structure.

Every interactive component needs default, hover, focus-visible, active or selected when relevant, disabled, loading or pending when relevant, and error states. If a control can submit, delete, copy, save, authenticate, or navigate, design the state after success and failure before shipping it.

## Motion

Motion should communicate state, not decorate page load.

- Keep ordinary transitions around 150ms-250ms.
- Animate opacity and transform before layout properties.
- Do not hide content until JavaScript-triggered reveal animations run.
- Provide reduced-motion behavior with `prefers-reduced-motion`.
- Use skeletons or inline pending states for loading; avoid replacing useful context with a centered spinner.

## Frontend Quality Bar

Before shipping generated-project UI changes:

- Read `.agents/skills/frontend-ui-quality/SKILL.md` for the portable UI quality workflow.
- Check light and dark mode.
- Check mobile and desktop layouts for overflow, clipped menus, text collisions, and cramped buttons.
- Verify form errors, empty states, success messages, destructive confirmations, and disabled states.
- Keep repeated patterns in `frontend/src/styles/index.css` and update this file when changing tokens or component rules.

## Do's and Don'ts

- Do update this file when the brand, UI conventions, or component rules change.
- Do keep YAML tokens and markdown descriptions consistent.
- Do preserve WCAG AA contrast for text, buttons, alerts, and form states.
- Do design for both anonymous marketing pages and authenticated SaaS app screens.
- Do keep guidance agent-neutral: useful to humans and any coding agent.
- Don't hard-code maintainer names, domains, or one project's positioning into reusable UI guidance.
- Don't introduce a new font, color, radius, or shadow style for a single screen without updating the design system.
- Don't make AI-agent instructions vendor-specific; use plain project conventions and file paths.
- Don't let generated pages depend on remote design assets unless the project explicitly adds them.
- Don't use gradient text, colored side stripes, nested cards, repeated decorative card grids, over-rounded panels, or tiny uppercase section labels as default scaffolding.

## TastefulKit library identity

The public catalogue uses warm paper (#f8f7f3), dark ink (#242922), and terracotta (#b34424). Dark mode swaps to deep green-black and light warm text. Use system sans for product UI and Georgia italic for the hero's single “taste” accent. Catalogue screenshots provide the visual interest: no generated mock examples or invented activity counts. Shared rules live in frontend/src/styles/tastefulkit.css. The library grid is three/two/one columns at desktop/tablet/mobile; all controls retain keyboard focus states.

### Theme control

Use a 44px circular, outlined icon button after the navbar account actions
(to the right of Get started for guests). Show a stroked sun in light mode and
a crescent moon in dark mode, with an accessible label describing the switch
action. Reuse the same control in mobile menus, with the warm `--tk-*` palette
and visible keyboard focus.

### Documentation navigation

Docs use the product's monospace navigation and warm `--tk-*` colors: sentence-case
section labels, thin neutral separators, and compact 4px-radius links with a soft
neutral current-page state. Avoid orange pills, shadows, and tracked uppercase
labels. Keep the desktop list sticky and use a native, collapsed "Browse docs"
disclosure below 1024px so article content stays near the top on mobile. Mark the
current link with `aria-current="page"` and preserve keyboard focus indicators.

## Project sharing review

Use the single-column brief editor with compact section headings and rule-separated notes. Label the stored sharing state in words. Keep private screenshots out of the review, including thumbnails.

## Private screenshot comparisons

Private screenshot comparisons use two equal columns, stacked at 640px and below. Preserve each preview’s aspect ratio and zoom only within the clipped frame. Label the viewed area separately from the saved note and pair every swatch with a text value.
The first panel is a private upload. For a pinned second panel, identify the public reference and capture width, omit swatches and hide outdated notes until reviewed.

The opt-in change map preserves the 3×3 region layout at all widths. Pair each region name with a numeric percentage, not a color-only heat scale. Keep size mismatches explicit and never stretch previews to compare them.

## Voting arena and rankings

Continue the catalogue's warm `--tk-*` palette, compact buttons, and restrained
10px image corners. Compare two equal-width screenshot panels on desktop and
stack them on narrow screens. Use the same preview height for both candidates,
with eager, high-priority thumbnails first and full screenshots decoded at low
priority after both previews settle. Keep the preview visible until its full image
is ready (or if loading fails); no-JS visitors can still vote from thumbnails.
Full reference pages remain accessible independently of voting. Never show global
scores beside a live comparison. Rankings use compact ordered rows with thumbnails,
visible sample counts, provisional labels, and distinct Global / For you tabs.
Personal-fit scores are relative, never percentages. Reset is an explicit,
confirmed action. All screens support keyboard input, no-JS forms, and dark mode.

### Blog reading layout

Repository-managed blog pages use a single readable column (900px outer maximum),
the existing warm `--tk-*` palette, and border-separated editorial entries instead
of screenshotless cards. Titles use fixed 44px desktop / 34px mobile sizes; body
copy uses 18px / 17px with generous line height. A native collapsed table-of-contents
disclosure works without JavaScript. Links are underlined, heading anchors clear
the sticky header, and tables/code overflow within labeled, keyboard-focusable regions inside the
article, not the viewport.
Shared blog rules live in `frontend/src/styles/tastefulkit.css`.

Design detail screenshots shrink-wrap to their natural proportions, capped at 800px wide and the available width. Cap height at 800px or 75vh, whichever is smaller, with keyboard-accessible scrolling for tall images. Never upscale small assets. Catalogue thumbnails use centered scale-down fitting inside consistent card frames: show the whole image without cropping or distortion. Related references use the existing catalogue cards below the preview.

### UI library directory

UI library pages reuse the catalogue's screenshot grid and adaptive scrollable
preview. Keep framework labels and editorial notes readable; show pricing plans
as border-separated rows, with billing cadence, source and verification date.
Do not imply an unknown price is free. Library voting has its own collection tab.

Discovery navigation uses two separate underlined tab rows: section first, content type second. Each row scrolls horizontally on narrow screens without widening the page; active states and keyboard focus remain visible in both themes.

The shared header places Arena, Explore and How to Use beside the brand, with account and theme controls on the right. Explore groups Designs, UI libraries and AI skills above a separator, then Docs and Blog. Account disclosure contains Settings and CSRF-protected logout. On narrow screens the brand sits above the controls; long usernames truncate. Native disclosures preserve no-JS access; Escape and outside clicks dismiss enhanced menus.

The How to Use guide uses one readable column and three border-separated sections. On mobile, brand/account controls occupy the first row and main navigation the second.

### Motion previews

Keep screenshot fallback images in every catalogue card. Optional clips use the
same frame without cropping, with a keyboard-accessible Play/Pause action outside
the card link. Load clips on demand; autoplay no more than two visible clips and
never autoplay under reduced-motion/data-saver preferences. Detail pages provide
Motion/Screenshot toggle buttons and native playback controls; both assets remain
accessible without JavaScript. Use existing neutral palette and focus treatments.

### Navbar traffic

Show the cached PostHog count as muted, tabular-numeric text: `N views · 24h`.
The accessible label spells out the rolling 24-hour window. Keep the counter
inline before account actions on wide screens and in its own centered row on
narrow screens; never crowd the existing navigation or account controls.
Missing or stale analytics renders no counter, while a measured zero remains visible.

### Newsletter signup

Use one border-led section below homepage references and design/UI-library details,
with the existing warm palette and a visible email label. Stack the field/button
on small screens. Explain weekly content, email confirmation and unsubscribe;
never precheck consent or capture form contents in analytics. The shared component
works without JavaScript and links to a dedicated recoverable validation/error page.

Project notes use a keyboard-accessible radio grid over the uncropped screenshot.
The whole-image option is the default. Keep the region labels accessible and
show both per-note consent and current brief sharing status.

Private screenshots reuse the region picker. Pair each palette swatch with
its hex text and make clear that the estimate covers the entire image.
