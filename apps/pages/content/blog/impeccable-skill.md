---
title: "Impeccable Skill: 24 Commands, Install Steps and Free vs Pro"
description: "What the Impeccable design skill does in version 4.13: one /impeccable skill, 24 commands, a 63-rule slop detector, install routes and what Pro adds."
author: TastefulKit
date: 2026-12-17
related:
  - claude-design-skills
  - taste-skill
  - design-references-ai-coding-agents
---

Impeccable is an open-source design skill by Paul Bakaus that gives your coding agent a vocabulary for interface work: commands such as `critique`, `audit`, `polish` and `bolder`, plus a detector that flags common AI-generated design tells. On December 17, 2026 the `pbakaus/impeccable` repository showed about 127,500 GitHub stars, and the [TastefulKit catalogue entry](/ai-skills/f3c86370-8b68-479a-b7fe-c5eebbc37651/) recorded 490,411 skills.sh installs (checked December 16).

Many skill directories still describe an early version: 17 separate commands, or a `/teach-impeccable` setup step. Today it is one skill called `impeccable` with 24 commands under it, and setup is `/impeccable init`.

This guide covers skill release 4.13.19 (December 16, 2026). We read the upstream README, changelog and pricing page on December 17, 2026. TastefulKit has not runtime-tested the skill; everything below is what the project documents.

## Impeccable at a glance

| Question | Answer (4.13.19, checked December 17, 2026) |
|---|---|
| Install command | `npx impeccable install`, run from your project root |
| How you call it | `/impeccable <command> <target>`; `$impeccable` in Codex |
| Commands | 24, grouped as steer, review, finish, iterate live, and plan and set up |
| Detector | 63 deterministic rules, no LLM and no API key |
| Agents documented | Claude Code, Codex CLI, GitHub Copilot, Gemini CLI, Grok Build, OpenCode, Devin, Kiro, Trae and more |
| Account | None for the open-source skill |
| License | Apache 2.0 |
| Strongest on | Interfaces that already exist |

## How to install Impeccable

From your project root:

```bash
npx impeccable install
```

The installer detects your coding tools, asks whether to install for the project or globally, and offers a design hook where your tool supports one. Reload your agent afterwards. `npx impeccable update` refreshes an existing install. For scripted setups, pass `--providers=claude,codex,cursor` and `--scope=project` or `--scope=global`.

Node is needed only to run `npx`. The skill itself uses a self-contained engine binary that ships alongside it or downloads once into `~/.impeccable/bin/`.

Other routes the README documents:

- **Claude Code plugin.** Run `/plugin marketplace add pbakaus/impeccable`, then open `/plugin` and install Impeccable.
- **GitHub Copilot in VS Code.** Install the Impeccable extension from the Visual Studio Marketplace. It installs the skill without the hook.
- **Git submodule.** Pin one version for a team, then run `npx impeccable link`. Linking installs skills, not hooks.
- **Manual copy.** Copy the `skills/impeccable` folder for your tool, for example into `.claude/skills/`. A manual copy skips the hook and subagents.

Two tools need an extra step before the hook runs. In Codex, open `/hooks` and approve the project hook. In Hermes Agent, enable the `impeccable-design-hook` plugin once.

## Your first run

1. Run `/impeccable init` once per project. It reads your code, asks only what it cannot infer about the product, and writes `PRODUCT.md`. Every later command reads that file.
2. If you already have a visual system, run `/impeccable document` to capture it in `DESIGN.md`, so changes stay on-brand.
3. Name a command and a narrow target: `/impeccable critique the pricing cards`.

The README's advice is to keep targets small: one section reviewed closely beats a whole page at a glance. Typing `/impeccable` on its own recommends the next command for your project before running anything. If you use one command often, `/impeccable pin audit` turns it into its own `/audit` shortcut.

## What the 24 commands do

| Group | Commands | Use them to |
|---|---|---|
| Steer | `bolder`, `quieter`, `distill`, `colorize`, `typeset`, `layout`, `animate`, `delight`, `overdrive` | Push a design in one named direction, such as louder, calmer, simpler or better set type |
| Review | `critique`, `audit` | Get a scored UX review, or a technical report on accessibility, performance, theming and responsive behaviour with findings ranked P0 to P3 |
| Finish | `polish`, `harden`, `clarify`, `adapt`, `optimize`, `onboard` | Final pass, edge cases and errors, clearer copy, screen sizes, loading speed, first-run and empty states |
| Iterate live | `live`, `generate` | Pick an element in the browser and cycle through variants, or produce variants of a named element |
| Plan and set up | `shape`, `init`, `document`, `extract` | Plan UX before code, write `PRODUCT.md` and `DESIGN.md`, and pull repeated patterns into your design system |

That is 23. The 24th, `craft`, is kept as a deprecated alias for a plain build request.

The changelog says a critique run again on the same page shows what changed since the last one (4.13.0, December 1, 2026). Setting `## Platform` in `PRODUCT.md` to `ios`, `android` or `adaptive` switches the design commands to Apple's or Material 3 conventions. The detector, live mode and the edit hook stay web-only.

## The slop detector

The detector checks for the tells the project names in its README: Inter everywhere, purple-to-blue gradients, cards nested in cards, gray text on colored backgrounds. It also flags quality problems such as cramped padding and skipped headings. You can run it three ways:

- **In your agent.** The design hook scans each UI file the agent edits and returns findings before the agent calls the work done. The installer sets it up on Claude Code, Codex, GitHub Copilot, Grok Build, Hermes Agent and Pi.
- **In your terminal or CI.** The CLI needs no agent; examples follow below.
- **In your browser.** A Chrome extension overlays the same findings on any live page.

From the command line:

```bash
npx impeccable detect src/
npx impeccable detect http://localhost:5173
npx impeccable detect --sarif src/ > impeccable.sarif
```

Exit code `2` means findings and `1` means a target could not be scanned. `--sarif` produces a log for GitHub code scanning, `--github` annotates an Actions run and `--gitlab` writes a GitLab Code Quality report. Source files such as JSX get the pattern rules only; contrast and tiny-text rules need a rendered page, so scan your dev server URL too.

To allow a brand font that a rule would flag, the README shows `npx impeccable ignores add-value overused-font Inter --reason "Brand font"`.

## Check these before you install

- **Hooks run outside model approval.** In Claude Code, installed command hooks run even when you deny the model's own commands, so the first edit can download the engine. Review the hook before unattended runs.
- **Telemetry.** When a new design reaches for the impeccable.style catalog of visual directions, the skill asks once before fetching anything. With telemetry on, it records which directions were shown and which you picked. The README says your project name, files, code and `PRODUCT.md` are never sent. Turn it off with `npx impeccable telemetry off` or `DO_NOT_TRACK=1`; `IMPECCABLE_OFFLINE=1` skips all network fetches.
- **Live mode is for local checkouts.** Do not inject it into a deployed site. Applying copy edits runs your `package.json`'s optional `impeccable:manual-edit-validate` script with your permissions, so read it first in an unfamiliar repo.
- **Files in your repo.** Impeccable writes working files under `.impeccable/`. The README lists which belong in Git (such as `config.json` and `design.json`) and gives `.gitignore` entries for the rest.

## Is Impeccable free?

The skill is. The pricing page (checked December 17, 2026) lists the open-source tier at $0 with no account: the full command vocabulary, the CLI and 63 detector rules, design hooks, `DESIGN.md` and live mode on localhost.

Pro costs $20 a month with a 14-day trial that needs a card. The pricing page says it adds 20 more detector rules, "Journeys" in which virtual personas test your live site (50 credits a month), starting foundations for up to three repos, the Loop tool, and private support. A Team plan at $50 per seat is listed as paused. Your agent's model usage is a separate cost in every tier.

## How Impeccable got here

| Version | Date | What changed |
|---|---|---|
| 1.x | February 28 – March 18, 2026 | First release: 17 design commands for Cursor, Claude Code, Gemini CLI and Codex CLI |
| 2.0 | April 8, 2026 | The core skill, until then called `frontend-design`, was renamed `impeccable` |
| 3.0 | April 10, 2026 | 18 separate skills folded into one `/impeccable` skill with 23 commands; live mode arrived as an alpha |
| 3.5.0 | May 28, 2026 | `/impeccable teach` renamed `/impeccable init` (the old name still works) |
| CLI 4.0.0 | September 4, 2026 | `npx impeccable` runs the self-contained engine binary |
| 4.13.19 | December 16, 2026 | Current release when we checked, with single-element measurements through `detect --element` |

If a tutorial tells you to run `/audit` or `/polish` as top-level commands, it predates 3.0. Use `/impeccable audit`, or pin the command to get the short form back.

## When Impeccable fits, and when another skill fits better

| Your job | Better pick |
|---|---|
| Critiquing and polishing a product UI you already have | **Impeccable** |
| Catching AI-design tells in CI or code review | **Impeccable's detector** |
| A distinctive new interface from a brief, with no scripts | [Anthropic's frontend-design](/ai-skills/c3ce5e5d-929d-4177-aa60-c5c9eb4d8b10/), a single `SKILL.md` |
| A new marketing or company website built from a starter kit | [Taste Skill](/blog/taste-skill/) |
| A design-system recommendation for a new app | [UI UX Pro Max](/ai-skills/6db83ae7-7cca-4b24-b678-2735c0d5d13f/) |
| A rule-based review of finished UI code | [Vercel's Web Design Guidelines](/ai-skills/37c850d2-f73e-4d64-8f1b-7d181604e543/) |

Where the alternatives win:

- **Setup weight.** frontend-design is one instruction file. Impeccable adds an installer, an engine binary, hooks and project files. Impeccable's own README notes that it started from Anthropic's frontend-design skill.
- **Blank-slate websites.** Impeccable builds new pages, but its README calls that the harder mode and says it is strongest on existing interfaces. Taste Skill is built for new company websites.
- **No network at all.** frontend-design needs no downloads. Impeccable's engine downloads on first use unless it ships with your install, and the direction catalog is fetched for new designs unless you go offline.

Pick one main aesthetic skill per task. Running Impeccable and frontend-design or Taste Skill on the same screen gives your agent competing instructions about the same choices. A reviewer such as Vercel's guidelines can sit alongside any of them. Our [comparison of Claude design skills by job](/blog/claude-design-skills/) covers the build-and-review pairings.

## Where design references fit

Impeccable's `init` asks who the product is for and what it needs to do. References make those answers concrete: what similar products put on the first screen, how dense their pricing tables are, which tone their copy takes. Write those observations into `PRODUCT.md` as requirements rather than asking the agent to copy a page.

Our guide to [giving AI coding agents better design references](/blog/design-references-ai-coding-agents/) shows how to turn screenshots into written requirements. You can browse [real landing-page references](/explore/) without an account. With a free account and an API key, your agent can search them through the [TastefulKit MCP server](/docs/api-reference/mcp/).

## Questions about Impeccable

### Is Impeccable the same as frontend-design?

No. Impeccable started from Anthropic's frontend-design skill, and its own core skill was called `frontend-design` until version 2.0 in April 2026. Anthropic's frontend-design is still a separate skill in `anthropics/skills`; we [tested it on 36 pages](/blog/frontend-design-skill/).

### What happened to /teach-impeccable?

Setup is now `/impeccable init`. The 3.5.0 changelog renamed `teach` to `init` and kept the old name as an alias.

### Which agents does it support?

The README lists Claude Code, Grok Build, Codex CLI, GitHub Copilot, Devin, Replit Agent, Gemini CLI, OpenCode, Google Antigravity, Kiro, Trae, Rovo Dev, Qoder, Mistral Vibe, Pi, Hermes Agent, DeepSeek Harness, Veto and Muse. The design hook is available on a subset of them.

### Does Impeccable send my code anywhere?

The README says your project name, files, code and `PRODUCT.md` are never sent. With telemetry on, it records which visual directions were shown and which one you picked. You can turn telemetry off or run fully offline.

Looking for more skills? [Browse the AI skills catalogue](/ai-skills/) and sort by installs or stars.
