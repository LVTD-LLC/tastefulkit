---
title: "Best Claude Design Skills for Frontend Work (2026)"
description: "Compare Anthropic's frontend-design, Impeccable, UI UX Pro Max, Vercel's guidelines and more by job, with install counts checked December 2026."
author: TastefulKit
date: 2026-12-14
related:
  - design-references-ai-coding-agents
  - best-react-ui-libraries
  - landing-page-design-ideas
---

Install one skill that shapes the design and one that reviews it. For a new interface, start with Anthropic's **frontend-design**. To improve a UI that already exists, use **Impeccable**. For a rules-and-data design-system recommendation, try **UI UX Pro Max**. Then add a reviewer: **Vercel's Web Design Guidelines** for general interface rules, plus a focused accessibility or motion review when those matter. Avoid installing three aesthetic skills at once; they give your agent competing instructions about the same choices.

This guide covers installable agent skills, the folders built around a `SKILL.md` file that Claude Code loads when a task matches. Many of them also install in Codex, Cursor and other agents. It does not cover design features built into Claude itself.

Every install count below comes from the [TastefulKit AI skills catalogue](/ai-skills/), which records the skills.sh install figure with the date it was checked (December 7–11, 2026 for this list). Install commands were checked against each upstream README or `SKILL.md` on December 14, 2026. Compatibility is what the authors document. The one skill we have run ourselves is frontend-design, in a separate [36-page test](/blog/frontend-design-skill/).

## The shortlist at a glance

| Skill | Best job | skills.sh installs (checked) | Agents documented upstream |
|---|---|---|---|
| [Frontend Design — Anthropic](/ai-skills/c3ce5e5d-929d-4177-aa60-c5c9eb4d8b10/) | A distinctive direction for a new UI | 1,219,056 (Dec 7) | Claude Code |
| [Web Design Guidelines — Vercel](/ai-skills/37c850d2-f73e-4d64-8f1b-7d181604e543/) | Rule-based review of UI files | 960,163 (Dec 9) | Claude Code, Codex, Cursor, OpenCode |
| [UI UX Pro Max](/ai-skills/6db83ae7-7cca-4b24-b678-2735c0d5d13f/) | Design-system recommendations by product type | 505,113 (Dec 11) | Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and more |
| [Impeccable](/ai-skills/f3c86370-8b68-479a-b7fe-c5eebbc37651/) | Critiquing and polishing an existing UI | 469,102 (Dec 8) | Claude Code, Codex, GitHub Copilot, Gemini CLI and more |
| [Review Animations — Emil Kowalski](/ai-skills/dd71a736-a97f-49fd-a87f-a1585511a8b9/) | Motion review | 370,651 (Dec 9) | Claude Code plugin or skills installer |
| [shadcn/ui Skill](/ai-skills/517f0459-b942-49e8-9110-563e168d5ddc/) | Building inside a shadcn/ui project | 175,142 (Dec 7) | Claude Code |
| [Image to UI](/ai-skills/40bd5999-20ad-4700-8fb7-94e8d2f1008a/) | Implementing a mockup and comparing the render | 153,136 (Dec 9) | Claude Code, Cursor, Codex, GitHub Copilot |
| [Accessibility — Web Quality Skills](/ai-skills/fce64fd8-b0f5-49fa-b98f-78e745498224/) | Accessibility review | 78,495 (Dec 7) | Claude Code, Codex, Cursor, OpenCode, Gemini CLI |
| [Tailwind Design System — wshobson](/ai-skills/5b1e706b-1564-4835-a6de-41fa665ceda4/) | Tailwind v4 tokens and variants | 77,912 (Dec 8) | Claude Code, Codex, Cursor and more |

Install counts tell you what developers try. They do not measure quality, and they are not a ranking of results. The order in the sections below follows the job, not the count.

## Why GitHub stars will mislead you here

Most design skills live in shared repositories, and GitHub stars belong to the repository, not to the skill. The catalogue data makes the problem visible:

- Anthropic's frontend-design, Canvas Design and Theme Factory all sit in `anthropics/skills`, which showed about 205,000 stars. Their install counts were 1,219,056, 148,255 and 112,932. Same stars, a tenfold spread in use.
- Tailwind Design System and Visual Design Foundations both come from `wshobson/agents` (43,342 stars). One had 77,912 installs; the other had 15,044.
- Image to UI had 191 repository stars and 153,136 installs.

If you compare skills, compare per-skill installs, the date they were checked and, above all, the `SKILL.md` itself. Read the instructions before you install anything: a skill can run scripts, call tools and change files in your project.

## Start a new interface: Anthropic's frontend-design

[Frontend Design](/ai-skills/c3ce5e5d-929d-4177-aa60-c5c9eb4d8b10/) is the most installed design skill in the catalogue. Its `SKILL.md` asks the agent to act as the design lead of a studio whose client has already rejected templated proposals. It grounds the design in the product's subject matter, treats typography as the main carrier of personality, and steers away from the default hero of a big number, small label and gradient accent.

Use it for a new landing page or a substantial redesign. Give it the real product, audience and content; with a vague brief, the skill tells the agent to propose a subject and confirm it with you before designing.

In Claude Code (from the `anthropics/skills` README):

```text
/plugin marketplace add anthropics/skills
/plugin install example-skills@anthropic-agent-skills
```

Then ask the agent to use frontend-design for your brief. It is aesthetic guidance. It is not a component library, and it does not certify accessibility. In [our test of frontend-design](/blog/frontend-design-skill/), it changed pages built by Sonnet 5.5 far more than pages built by Opus 5.6.

## Improve a UI you already have: Impeccable

[Impeccable](/ai-skills/f3c86370-8b68-479a-b7fe-c5eebbc37651/) is strongest where frontend-design is weakest: on screens that already exist. Its README describes targeted commands (`critique`, `audit`, `polish` and others), a deterministic detector with 63 rules for common AI-generated tells such as nested cards and gray text on colored backgrounds, and an optional hook that checks UI files the agent edits before it calls the work done.

From your project root (Impeccable README, checked December 14, 2026):

```bash
npx impeccable install
```

Reload your agent, run `/impeccable init` (`$impeccable init` in Codex), then point it at one component, for example `/impeccable critique the pricing cards`. Review what the installer sets up, including the hook, before you accept it.

Choose Impeccable **or** frontend-design as your main aesthetic skill for a given task. Both make opinionated visual choices; running them together on one screen leaves the agent to reconcile two sets of rules. Our [Impeccable guide](/blog/impeccable-skill/) covers all 24 commands, the detector in CI and what the paid Pro plan adds.

## Get a design-system recommendation: UI UX Pro Max

[UI UX Pro Max](/ai-skills/6db83ae7-7cca-4b24-b678-2735c0d5d13f/) works differently. Instead of a single aesthetic stance, it ships searchable guidance and recommends palettes, typography, layout and chart choices for a product type and stack. Its search tool needs Python 3. The catalogue entry covers the open-source repository; the authors also sell a separate premium tier.

In Claude Code (UI UX Pro Max README, checked December 14, 2026):

```text
/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
/plugin install ui-ux-pro-max@ui-ux-pro-max-skill
```

The README also documents a CLI (`npm install -g ui-ux-pro-max-cli`, then `uipro init --ai claude` in your project) and options for other agents. Treat its output as a starting system to check in the real interface, not a finished design.

## Review before you ship

A build skill makes choices. A review skill checks them. Pick reviewers for the risks your interface actually has.

### General interface rules: Vercel's Web Design Guidelines

[Web Design Guidelines](/ai-skills/37c850d2-f73e-4d64-8f1b-7d181604e543/) reviews the files you name against Vercel's Web Interface Guidelines and reports findings as `file:line`. Version 1.1.0 of its `SKILL.md` bundles a rules snapshot pinned to a specific upstream commit and tells the agent not to fetch rules from the network, so reviews are repeatable until you update the snapshot.

```bash
npx skills add vercel-labs/agent-skills
```

Select web-design-guidelines when the installer asks. Code review does not replace checking the page in a browser, with a keyboard and with assistive technology.

### Accessibility: Web Quality Skills

[Accessibility](/ai-skills/fce64fd8-b0f5-49fa-b98f-78e745498224/) from Addy Osmani's `web-quality-skills` combines automated findings with keyboard and screen-reader checks against WCAG 2.2 patterns. It needs browser or audit tools for live evidence. An automated score alone does not establish conformance.

```bash
npx skills add addyosmani/web-quality-skills
```

### Motion: Review Animations

[Review Animations](/ai-skills/dd71a736-a97f-49fd-a87f-a1585511a8b9/) by Emil Kowalski reviews motion code for easing, duration, transform origin, interruptibility and reduced-motion handling. It is motion-only. Install it with `npx skills@latest add emilkowalski/skills`, or as a Claude Code plugin with `/plugin marketplace add emilkowalski/skills` and `/plugin install emil@emilkowalski`.

## Build inside your component system

If your project already has a component library, a skill that knows it usually beats a general design skill.

- [shadcn/ui Skill](/ai-skills/517f0459-b942-49e8-9110-563e168d5ddc/) reads your `components.json`, aliases and installed components before making changes. Its context step runs the shadcn CLI, and registry additions can modify project files. Install with `npx skills add shadcn-ui/ui --skill shadcn`.
- [Tailwind Design System](/ai-skills/5b1e706b-1564-4835-a6de-41fa665ceda4/) targets Tailwind CSS v4's CSS-first configuration with brand, semantic and component tokens. It is not a drop-in for a v3 setup.

Choosing the library itself is a separate decision. Our guides to [React UI libraries](/blog/best-react-ui-libraries/), [Vue UI libraries](/blog/best-vue-ui-libraries/) and [headless UI libraries](/blog/best-headless-ui-libraries/) compare the options.

## Implement a mockup: Image to UI

[Image to UI](/ai-skills/40bd5999-20ad-4700-8fb7-94e8d2f1008a/) implements a supplied mockup with your project's components, then renders the page and compares it against the reference at the same viewport. Use it with your own or authorized mockups. One image does not specify hover, error or empty states, accessibility behavior or backend logic, so describe those separately.

```bash
npx skills@latest add uizze/uizze --skill image-to-ui
```

## Graphics, not interfaces: Canvas Design and Theme Factory

Two popular Anthropic skills are often installed for UI work they were not written for. [Canvas Design](/ai-skills/e3d3d099-5bd8-4fbe-9d7b-ab5569a33b4c/) produces static artwork as PNG or PDF; it does not write responsive frontend code. [Theme Factory](/ai-skills/68d736b8-6d87-423f-93af-7b4322cee03c/) applies one of ten preset palette-and-font themes, or a custom one, to slides, HTML pages and other artifacts. It styles an existing artifact and does not guarantee accessible contrast. Both install with the same `example-skills` plugin as frontend-design.

## Combinations that work

These pairings follow from what each skill says it does. They are recommendations, not test results.

| Situation | Shape the design | Review it |
|---|---|---|
| New landing page | frontend-design | Web Design Guidelines, then a browser check |
| Existing product UI that looks generic | Impeccable | Accessibility |
| New app, no visual system yet | UI UX Pro Max | Web Design Guidelines |
| shadcn/ui project | shadcn/ui Skill | Web Design Guidelines |
| Component with animation | Your build skill | Review Animations |
| Approved mockup | Image to UI | Accessibility |

Keep one aesthetic skill per task. Add reviewers freely; they check different risks and rarely conflict.

## A skill is not a reference

A skill changes how your agent works. It cannot tell the agent what *your* product should look like. The most common failure with design skills is a well-executed page in a direction nobody chose.

Give the agent a few real references, each with one job: "use this for the headline hierarchy", "this for the pricing comparison layout". Our guide to [giving AI coding agents better design references](/blog/design-references-ai-coding-agents/) walks through turning screenshots into requirements. You can browse [real landing-page references](/explore/) without an account, and with a free account and API key your agent can search them through the [TastefulKit MCP server](/docs/api-reference/mcp/).

## Popular skills not covered here

Taste Skill (`Leonxlnx/taste-skill`, about 129,000 GitHub stars on December 14, 2026) is widely searched but is not yet in the TastefulKit catalogue, so it has no checked catalogue install count. It builds company websites from a starter kit and checks them in headless Chrome; our [Taste Skill guide](/blog/taste-skill/) covers what version 2.5 does, how to install it and when another skill fits better. The catalogue holds more than 300 other design skills, including typography, color, layout and mobile-platform skills. [Browse the full AI skills catalogue](/ai-skills/) and sort by installs or stars.
