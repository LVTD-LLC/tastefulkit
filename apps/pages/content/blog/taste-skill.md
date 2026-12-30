---
title: "Taste Skill: What Version 2.5 Does and How to Install It"
description: "Taste Skill 2.5 drops the three dials: it builds company websites from a starter kit and checks them in Chrome. Install steps, requirements, alternatives."
author: TastefulKit
date: 2026-12-16
related:
  - claude-design-skills
  - design-references-ai-coding-agents
  - landing-page-design-ideas
---

Taste Skill is an open-source agent skill by Leonxlnx that stops coding agents from producing the same generic landing page. Its install name is `design-taste-frontend`. On December 16, 2026 its repository showed about 129,800 GitHub stars, and skills.sh showed 907.0K installs.

Most write-ups still describe the old version: three dials called variance, motion and density that you adjust in chat. That is not what you get today. Since version 2.0.0 (October 13, 2026), and again with the 2.5.0 rebuild (November 5, 2026), Taste Skill has been a page-building kit. It deals a palette, fonts and hero layout, builds from a shared starter, and checks the result in headless Chrome before handing it over.

This guide covers version 2.5.1. We read the upstream README, `SKILL.md` and changelog on December 16, 2026. TastefulKit has not runtime-tested the skill; everything below is what the authors document.

## Taste Skill at a glance

| Question | Answer (2.5.1, checked December 16, 2026) |
|---|---|
| Install name | `design-taste-frontend` |
| What it builds | Company and product websites: software, games, hardware, physical products, services and local places |
| Needs | Node 22+ and Chrome, Edge or Chromium; ffmpeg optional |
| API keys | None. Network access only to fetch extra photographs, Google Fonts or brand icons |
| Install routes documented | `npx skills`, Claude Code plugin, Codex plugin, `install.sh` from a clone |
| License | MIT |
| The old dial versions | Moved to `Leonxlnx/taste-skill-classics`, same install names |

## How to install Taste Skill

The README's main route uses the `npx skills` installer:

```bash
npx skills add https://github.com/Leonxlnx/taste-skill --skill "design-taste-frontend"
```

As a Claude Code plugin, run these inside Claude Code. The skill is namespaced under `taste-skill:`, so it does not collide with other skills:

```text
/plugin marketplace add Leonxlnx/taste-skill
/plugin install taste-skill@taste-skill
```

As a Codex plugin, then start a new Codex session:

```bash
codex plugin marketplace add Leonxlnx/taste-skill
codex plugin add taste-skill@taste-skill
```

From a clone, `./install.sh` links the skill into Claude Code (`--codex` for Codex, `--all-agents` for both), so a `git pull` updates it in place.

Check the requirements before your first build. The skill runs its scripts with Node 22 or newer and needs an installed Chrome, Edge or Chromium; set `CHROME_PATH` if the browser is somewhere unusual. ffmpeg is optional and only used for WebP photographs and the phone crop of a hero photograph.

## From three dials to a page kit

If a tutorial tells you to set `DESIGN_VARIANCE` in your prompt, it describes an older release. The changelog shows how the skill changed:

| Version | Date | What it was |
|---|---|---|
| v1 | Original release | Dials, anti-slop rules and a vocabulary of named patterns |
| v2 (experimental) | Default until 2.0.0 | A rewrite that kept `DESIGN_VARIANCE`, `MOTION_INTENSITY` and `VISUAL_DENSITY` and added hard rules |
| 2.0.0 | October 13, 2026 | A new skill under the same install name: dealt design directions, open-collection photographs and a browser inspector |
| 2.1.3 | October 19, 2026 | The classic skills moved to their own repository |
| 2.5.0 | November 5, 2026 | Rebuilt around professional company websites, with one starter system and a checker with over 100 browser checks |
| 2.5.1 | November 7, 2026 | Added a finish gate and motion on every page |

The earlier skills still install under their old names from [Leonxlnx/taste-skill-classics](https://github.com/Leonxlnx/taste-skill-classics): `design-taste-frontend-v1`, `design-taste-frontend-v2-experimental`, `high-end-visual-design`, `minimalist-ui`, `industrial-brutalist-ui`, `gpt-taste` and `stitch-design-taste`. The image-generation skills (`imagegen-frontend-web`, `imagegen-frontend-mobile`, `brandkit`, `image-to-code`) moved to `Leonxlnx/imagegen-skills`. `redesign-existing-projects` is now part of the main skill, and `full-output-enforcement` was removed.

## How a Taste Skill 2.5 build runs

You ask your agent to build or redesign a company site. The agent then follows the skill's run:

1. **Classify the business.** Every page is one of six kinds: `software`, `gaming`, `tech` (hardware), `product`, `service` or `place`. The kind decides almost everything that follows.
2. **Arm the finish gate** with the kind, what is sold and the one main action, such as "Book a room" or "Start a free trial".
3. **Write all the copy first.** The headline names the category and the buyer, the first screen carries one hard fact, and buttons are a verb and an object.
4. **Plan the page as screens.** Each section is one or two screens tall at 1440×900.
5. **Deal, don't choose.** Scripts deal the palette, the Google Fonts pairing and one of eleven hero layouts, keeping a history so pages differ.
6. **Build from the starter**, with real photographs, real brand icons and, for software, the product's own UI as live HTML.
7. **Check in a real browser.** The checker renders the page at 1440, 1024, 820, 768 and 390 pixels. It catches empty visuals, contrast drops, misaligned columns, placeholder text and invented street numbers.
8. **Pass the gate.** `gate.mjs` holds the finish until no fixable failure is left, for three rounds at most. In Claude Code it also runs as a Stop hook.

## The rules it enforces

The `SKILL.md` lists nine house rules that override everything else. A few will shape your page:

- **No captions** under images, renders or visuals. Photo credits go in one footer line.
- **One section per screen**, with the hero alone on the first screen.
- **Equal left and right content edges.**
- **Effects only for technical subjects.** Shader backgrounds and scroll scenes are dealt only for software, gaming and tech pages, within four live WebGL contexts. A café, shop or studio gets photographs, type and flat colour.
- **Addresses without house numbers**, no phone number in a real format and contact addresses on `.example` stand-ins.
- **No violet or lavender** in the page's own design.
- **No invented reviews, quotes, customers or figures**, and no copying of a reference site's code, copy, pictures or signature effect.

## What it costs to run

Taste Skill is free under the MIT license, but a build is not small. When 2.0.0 shipped, its changelog estimated a full run with the look-and-fix loop at roughly 30 to 45 minutes and a few hundred thousand tokens, mostly spent finding or drawing pictures. The changelog gives no updated estimate for 2.5.

The checks also need a local browser. Every checking script launches headless Chrome, so a sandbox without a browser cannot complete the gate. The skill reports that state instead of passing the page.

## When Taste Skill fits, and when another skill fits better

Taste Skill is the most prescriptive of the popular design skills. That is its value and its limit.

| Your job | Better pick |
|---|---|
| A new marketing or company website from a brief | **Taste Skill** |
| A distinctive direction without scripts or a browser dependency | [Anthropic's frontend-design](/ai-skills/c3ce5e5d-929d-4177-aa60-c5c9eb4d8b10/), a single `SKILL.md` |
| Critiquing and polishing a product UI you already have | [Impeccable](/ai-skills/f3c86370-8b68-479a-b7fe-c5eebbc37651/) |
| A design-system recommendation for a new app | [UI UX Pro Max](/ai-skills/6db83ae7-7cca-4b24-b678-2735c0d5d13f/) |
| A rule-based review of finished UI code | [Vercel's Web Design Guidelines](/ai-skills/37c850d2-f73e-4d64-8f1b-7d181604e543/) |
| The old dial-driven behaviour | `design-taste-frontend-v2-experimental` from taste-skill-classics |

Where the alternatives win:

- **Dashboards and app screens.** Version 2.5 targets company websites and replaced the 2.1.x pipeline that included app screens. For the inside of a product, Impeccable or frontend-design is the closer fit.
- **Your own design system.** Taste Skill deals its palette, fonts and hero on purpose. If you already have tokens and a brand, a skill that works inside your system will fight you less. Taste Skill does accept a client's own colours through `start.mjs brand`, but the layout rules still apply.
- **Light setups.** frontend-design is one instruction file; see [what it changed in our 36-page test](/blog/frontend-design-skill/). Taste Skill expects Node 22, a local Chromium browser and a long agent session.

Use one aesthetic skill per task. Installing Taste Skill next to frontend-design or Impeccable gives your agent competing instructions about the same choices. Our [comparison of Claude design skills by job](/blog/claude-design-skills/) covers the build-and-review pairings in more detail.

## Where design references fit

Taste Skill deliberately decides the look through its own deals, and it forbids copying a reference site. References still help, just earlier in the process: settling what the client actually sells, what similar companies put on the first screen and which real material (photographs, product screens, prices) the page needs.

Our guide to [giving AI coding agents better design references](/blog/design-references-ai-coding-agents/) shows how to turn screenshots into written requirements rather than copies. You can browse [real landing-page references](/explore/) without an account. With a free account and an API key, your agent can search them through the [TastefulKit MCP server](/docs/api-reference/mcp/).

## Questions about Taste Skill

### Is Taste Skill free?

Yes. The repository is MIT-licensed and the skill needs no API keys. Your agent's model usage is the real cost.

### Is Taste Skill the same as design-taste-frontend?

Yes. `design-taste-frontend` is the install name of the main skill in `Leonxlnx/taste-skill`, and it did not change when version 2 replaced the dial-driven skill.

### Which agents does it support?

The README documents the `npx skills` installer, a Claude Code plugin, a Codex plugin and a linking script for both. The 2.5.1 changelog says Codex and Antigravity can run the finish gate from their own hook files.

### What is TasteCode?

The Taste Skill README introduces TasteCode as Taste Skill in a desktop app with a design agent built in, described as free and open source. This guide covers only the skill.

Looking for more skills? [Browse the AI skills catalogue](/ai-skills/) and sort by installs or stars.
