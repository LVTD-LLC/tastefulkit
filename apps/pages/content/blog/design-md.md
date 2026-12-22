---
title: "DESIGN.md: What It Is, the 0.5.0 Format and How to Lint It"
description: "What a DESIGN.md file contains, what changed up to 0.5.0 (motion, voice, interleaved YAML), how to lint and export it, and what lint found in 72 real guides."
author: TastefulKit
date: 2026-12-18
related:
  - design-references-ai-coding-agents
  - impeccable-skill
  - claude-design-skills
---

DESIGN.md is a Markdown file that describes a visual identity to a coding agent. It has two parts: YAML design tokens that give the agent exact values (colors, type, spacing, corner radii), and prose that explains how to use them. Google Labs publishes the format as an open specification at [google-labs-code/design.md](https://github.com/google-labs-code/design.md) under Apache 2.0, and Google's Stitch documentation has its own "What is DESIGN.md?" page.

Most explainers were written in the spring, when the format had a single front-matter block and eight sections. The current release covers more: motion tokens, a voice and content section, YAML blocks placed inside each section, and links to component files. This guide covers `@google/design.md` 0.5.0, published to npm on December 10, 2026. We read the specification and README and ran the 0.5.0 CLI on December 18, 2026.

We also ran the 0.5.0 linter on 72 DESIGN.md guides published on TastefulKit. The results are [further down](#what-lint-found-in-72-real-designmd-files); they show what lint checks and what it can't.

## DESIGN.md at a glance

| Question | Answer (0.5.0, checked December 18, 2026) |
|---|---|
| What it is | One Markdown file: YAML tokens plus prose rationale |
| Who publishes the spec | Google Labs, `google-labs-code/design.md` on GitHub |
| License | Apache 2.0 |
| Format version | `alpha`; the project says to expect changes |
| CLI | `npx @google/design.md lint DESIGN.md` |
| CLI commands | `lint`, `diff`, `export`, `spec` |
| Lint rules | 11, from errors (broken references) to info notes |
| Export formats | Tailwind v4 CSS, Tailwind v3 JSON, W3C design tokens (DTCG), CSS custom properties |

## What goes in a DESIGN.md file

The tokens are the normative values. The prose tells the agent why they exist and where they apply.

Tokens can sit in one YAML front-matter block between `---` fences at the top of the file. Since 0.5.0 they can also be split into fenced `yaml` blocks inside each section. The schema has these groups:

| Group | Holds | Example value |
|---|---|---|
| `colors` | Any CSS color | `"#1A1C1E"`, `oklch(62% 0.18 250)` |
| `typography` | `fontFamily`, `fontSize`, `fontWeight`, `lineHeight`, `letterSpacing` and more | `fontSize: 3rem` |
| `rounded` | Corner radius scale | `md: 8px` |
| `spacing` | Spacing scale | `md: 16px` |
| `motion` | `duration`, `delay`, `timingFunction` | `duration: 100ms` |
| `components` | Per-component properties that reference other tokens | `backgroundColor: "{colors.primary}"` |

Top-level `name` is expected; `version`, `description` and `omitted` are optional. Groups can be nested, for example `colors.light.surface`, and references use curly braces: `{colors.primary}`.

The prose uses `##` headings. Every section is optional, but the ones you include must follow this order:

1. Overview (also "Brand & Style")
2. Colors
3. Typography
4. Layout (also "Layout & Spacing")
5. Elevation & Depth
6. Shapes
7. Motion & Micro-interaction (also "Motion")
8. Voice & Content Strategy
9. Components
10. Do's and Don'ts

Unknown headings are preserved, not rejected, so you can add your own notes. A duplicate heading or a duplicate top-level YAML key is an error.

## A minimal DESIGN.md example

This example uses the 0.5.0 additions: a motion token and a voice section. The 0.5.0 linter reports no errors or warnings for it, only a token summary.

```markdown
---
version: alpha
name: Harbor
colors:
  primary: "#1F4FD8"
  on-primary: "#FFFFFF"
  ink: "#16181D"
  surface: "#F7F7F5"
typography:
  headline:
    fontFamily: Inter
    fontSize: 48px
    fontWeight: 700
    lineHeight: 1.1
  body:
    fontFamily: Inter
    fontSize: 16px
    lineHeight: 1.5
rounded:
  md: 8px
spacing:
  sm: 8px
  md: 16px
  lg: 32px
motion:
  state-change:
    duration: 100ms
    timingFunction: ease-out
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    padding: 12px
  page:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
---

## Overview

Calm, practical and dense enough for daily work. One blue accent marks actions.

## Colors

- **Primary (#1F4FD8):** actions and links only.
- **Surface (#F7F7F5):** page background.

## Typography

Inter throughout. Headlines are bold and tight; body text stays at 16px.

## Layout

An 8px spacing rhythm. Sections are separated by 32px.

## Motion & Micro-interaction

Hover and press feedback uses `state-change`. Honor `prefers-reduced-motion`.

## Voice & Content Strategy

- **Tone of voice:** plain and direct. No exclamation marks.

## Components

- **Primary button:** blue fill, white label, 8px corners.

## Do's and Don'ts

- Do use the blue only for actions.
- Don't add a second accent color.
```

Harbor is a made-up brand for illustration. The values are not taken from a real site.

## What changed since the first release

If a tutorial doesn't mention motion tokens or the voice section, it was probably written for an earlier version. Dates are npm publish dates.

| Version | Published | Main changes |
|---|---|---|
| 0.1.0 / 0.1.1 | April 21, 2026 | First npm release: `lint`, `diff`, `export` (Tailwind v3 and DTCG) and `spec` |
| 0.2.0 | May 26, 2026 | Tailwind v4 CSS export; CSS Color Module formats such as `oklch()` accepted |
| 0.3.0 | June 15, 2026 | `unknown-key` rule for misspelled top-level keys such as `colours:` |
| 0.4.0 | July 27, 2026 | `omitted` key to declare sections you leave out on purpose; CSS custom properties export; token name collision checks |
| 0.4.1 | November 6, 2026 | Dependency upgrade and DTCG typography fix |
| 0.5.0 | December 10, 2026 | Motion tokens and a Motion & Micro-interaction section; Voice & Content Strategy section; YAML blocks inside sections; grouped tokens in every category; `@path` references to component files |

The format version inside the file is still `alpha`.

## How to lint, diff and export a DESIGN.md

Run the CLI with npx. No install or account is needed:

```bash
npx @google/design.md lint DESIGN.md
npx @google/design.md diff DESIGN.md DESIGN-v2.md
npx @google/design.md export --format css-tailwind DESIGN.md > theme.css
npx @google/design.md spec --rules
```

- **`lint`** prints JSON findings and exits with code 1 only when there are errors. Warnings do not fail it.
- **`diff`** reports added, removed and modified tokens. It exits with code 1 when the newer file has more errors or warnings, which makes it a usable CI check.
- **`export`** writes `css-tailwind` (a Tailwind v4 `@theme` block), `json-tailwind` (Tailwind v3 `theme.extend`), `dtcg` (W3C design tokens) or `css-vars`.
- **`spec`** prints the specification, which you can paste into an agent prompt.

On Windows, the `.md` in the command name can clash with the Markdown file association. The README's workaround is the `designmd` alias: `npx -p @google/design.md designmd lint DESIGN.md`.

The 11 lint rules:

| Rule | Severity | Flags |
|---|---|---|
| `broken-ref` | error | References that don't resolve, unknown component properties, bad `@` references |
| `missing-primary` | warning | Colors defined without a `primary` |
| `contrast-ratio` | warning | Component text and background pairs below WCAG AA (4.5:1) |
| `orphaned-tokens` | warning | Color tokens no component uses |
| `missing-typography` | warning | Colors defined but no typography tokens |
| `section-order` | warning | Sections out of the canonical order |
| `unknown-key` | warning | A top-level key that looks like a typo of a known key |
| `token-like-ignored` | warning | An unknown key holding token-like values that will be dropped |
| `token-summary` | info | Count of tokens per group |
| `missing-sections` | info | No `spacing` or `rounded` tokens |
| `omitted-rules` | info | Unknown or redundant `omitted` entries |

## What lint found in 72 real DESIGN.md files

TastefulKit attaches a DESIGN.md guide to many of its [design references](/explore/), each describing one captured page. On December 18, 2026 we downloaded the guides for the 72 newest references (the first three Explore pages) and ran `@google/design.md` 0.5.0 `lint` on each. These guides follow the July 2026 alpha format, so none use the new motion tokens; motion notes, where present, are prose.

| Result | Files (of 72) |
|---|---|
| Errors | 0 |
| At least one warning | 33 |
| `missing-primary` warning | 27 |
| `orphaned-tokens` warning | 11 |
| Info: no `spacing` or `rounded` tokens | 53 |
| Info: sections declared in `omitted` | 19 |

What these numbers mean:

- **A clean lint means valid structure, not accurate values.** The linter checks references, names and order. It can't tell whether `#0044ff` is the color the site actually uses. Compare the file with the page it describes.
- **`missing-primary` is often a naming choice.** Many of these guides name colors by role (`ink`, `canvas`) instead of `primary`. The warning matters because, according to the linter, an agent without a `primary` will generate its own key colors. If your file has an obvious accent, call it `primary`.
- **`contrast-ratio` only checks complete pairs.** In the [Dovetail reference](/designs/4b4e9d4d-e5a7-4c35-bd55-6aa4f95122e7/), the `action` component has a `backgroundColor` but no `textColor`, so lint has nothing to compare. Give each component both colors if you want the check to run.
- **Omitting a section on purpose is fine.** The [Jitter reference](/designs/28a92046-cefe-4618-ad8a-e209853e08f3/) uses `omitted` to say there is no spacing scale, radius scale or component library to tokenize, with a reason for each. Lint records that as info, not a warning. An honest gap is better than an invented scale.

We also exported the Dovetail guide to Tailwind v4 CSS. The output was a valid `@theme` block, but it wrapped `-apple-system` in quotes. That keyword is normally written unquoted, so check font stacks before pasting exported CSS into a project.

## Where DESIGN.md files come from

- **Write one by hand.** Start with the example above, fill in your real values and run lint.
- **Generate one from your codebase.** The [Impeccable skill](/blog/impeccable-skill/) has a `document` command that writes `DESIGN.md` from an existing visual system.
- **Start from a collection.** VoltAgent's awesome-design-md repository (its homepage is getdesign.md) collects DESIGN.md files based on popular brands' design systems. Treat any such file as a description of someone else's brand, not a licence to use it.
- **Start from a reference.** On TastefulKit, the DESIGN.md sits next to a full screenshot of the page it describes, so you can check the values against the source. [Browse every reference with a DESIGN.md](/design-md/). Anyone can view, copy or download available guides without an account. Over the API or MCP, `get_design` returns the full text and `get_design_tokens` returns a compact palette and type sample. Both need a free account's API key ([MCP docs](/docs/api-reference/mcp/)). Refero, Curated and SaaSFrame also publish DESIGN.md files, some only on paid plans; our [Mobbin alternatives comparison](/blog/mobbin-alternatives/) covers what each one costs.

## How to use a DESIGN.md with a coding agent

1. For your own project's file, put it at the root of the repository so the agent can find it, and say in your prompt or agent instructions that UI work should follow it.
2. Run `lint` and fix every error. Then decide which warnings matter: a missing `primary` usually does, an orphaned token may not.
3. If the file was inferred from someone else's site, label estimated values and replace brand assets, copy and logos with your own. A DESIGN.md is a style description, not permission to reuse a design.
4. Keep the file in version control and run `diff` when it changes, so a token edit doesn't quietly change every screen.
5. Check the result in a browser. A file can pass lint and still produce text that is too small on mobile or a button that fails contrast.

For a wider workflow that combines DESIGN.md with screenshots and searchable references, see [how to give AI coding agents better design references](/blog/design-references-ai-coding-agents/). To find a skill that writes or applies these files, see the [Claude design skills comparison](/blog/claude-design-skills/).
