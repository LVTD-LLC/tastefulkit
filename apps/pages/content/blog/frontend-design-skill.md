---
title: "Claude Frontend Design Skill: Tested on 36 Pages"
description: "We built 36 pages with and without Anthropic's frontend-design skill. It changed Sonnet's pages a lot and Opus's very little. Install steps and results."
author: TastefulKit
date: 2026-12-30
related:
  - claude-design-skills
  - impeccable-skill
  - design-references-ai-coding-agents
---

Anthropic's **frontend-design** skill is a free, 71-line instruction file that tells Claude how to avoid generic-looking interfaces. Whether you need it depends on your model. In our test it clearly changed the pages Claude Sonnet 5.5 built. With Claude Opus 5.6 we found little difference, because the pages without the skill already avoided the usual clichés.

It also has a limit that matters more than the clichés: runs with the same prompt kept landing on the same idea. A specific direction in the prompt got us a different page every time we tried it.

We built 36 pages in Claude Code on December 30, 2026: three prompts, two models, with and without the skill, three runs each. Six more pages tested the direction.

## Install the frontend-design skill

There are two simple routes. We tried both on December 30, 2026, and each installed the same `SKILL.md` that is in Anthropic's `anthropics/skills` repository.

**As a Claude Code plugin.** Inside a session:

```text
/plugin install frontend-design@claude-plugins-official
```

The shell version is `claude plugin install frontend-design@claude-plugins-official`. In a brand-new setup it told us the plugin was not found. Adding the marketplace first fixed it:

```bash
claude plugin marketplace add anthropics/claude-plugins-official
```

**As a file in your project.** This puts the skill in `.claude/skills/frontend-design/`, so you can commit it for your team:

```bash
npx skills add anthropics/skills --skill frontend-design --agent claude-code
```

Then ask for a page as usual, or call the skill by name: `/frontend-design:frontend-design` for the plugin, `/frontend-design` for the project file.

**Call it by name when it matters.** Claude decides for itself whether a request needs the skill. Opus loaded it in all 12 runs where it was installed. Sonnet loaded it in 8 of its 9 main runs, but in only 1 of 3 runs where the prompt already gave a visual direction. Nothing on the finished page tells you it was skipped.

## What the current version says

Many descriptions of this skill are out of date. The first version told Claude to pick an extreme style and never use fonts such as Inter or Arial. Anthropic rewrote it on June 9, 2026 and updated it again on September 3. On December 30, [Anthropic's own plugin page](https://claude.com/plugins/frontend-design) still described the older approach, with "bold aesthetic choices" and layered effects.

| Topic | First version (2025) | Current version (September 2026) |
|---|---|---|
| Style | Commit to a bold, extreme direction | Start from the subject, its materials and its audience |
| Fonts | Bans Inter, Roboto, Arial and system fonts | Choose deliberately; one family or two; no banned list |
| Motion | Staggered reveals and surprising hovers | Sparingly; one planned moment, or a response to the user |
| Decoration | Gradients, noise, grain, custom cursors | "Spend your boldness in one place" and keep the rest quiet |
| Process | Think, then code | Plan colors, type and layout, check the plan against the brief, then code |
| Copy | Not covered | A section on buttons, errors and empty screens |

You can read the [current file](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) in a few minutes. Its most useful part is a list of what AI-made pages look like right now: cream backgrounds with a serif headline and a clay accent, near-black with one bright accent, newspaper columns, identical rounded cards, all-caps labels, middle dots between details and arrows on every button.

We checked our test pages for most of that list. We did not count newspaper layouts or rounded cards.

## Sonnet 5.5: the skill made a clear difference

<figure>
<img src="/static/blog/frontend-design-skill/sonnet-without-with.webp" width="1296" height="1288" loading="lazy" decoding="async" style="width:100%;height:auto" alt="Six page screenshots in two columns. Without the skill: cream backgrounds, rounded cards and small headlines. With the skill: larger headlines, cooler backgrounds, a tilted invoice, a piano keyboard and an order detail panel.">
<figcaption>The first run of each prompt on Sonnet 5.5: an invoicing app, a piano tuner and a nursery's order screen.</figcaption>
</figure>

Pages out of nine that had each trait, plus the typical time and cost of one page:

| Sonnet 5.5 | Without | With |
|---|---|---|
| Cream background | 7 of 9 | 1 of 9 |
| All-caps labels | 5 of 9 | 1 of 9 |
| Middle dots | 6 of 9 | 1 of 9 |
| Low-contrast text | 5 of 9 | 1 of 9 |
| Web font | 0 of 9 | 4 of 9 |
| Median time | 36 s | 61 s |
| Median cost | $0.10 | $0.17 |

The cost is what Claude Code reports at API prices.

In the "With" column, the cream background, all-caps labels and middle dots all come from one page: the order screen where Sonnet never loaded the skill.

The marketing pages gained the most. Without the skill, all three piano pages were a dark or teal banner above two white cards. With it, all three had a keyboard you can play. On the order screens, the difference was smaller: two runs gained a serif heading and calmer colors, but the layouts stayed close to a standard admin table or list.

The skill did not make pages error-free. On a phone, two of the playable keyboards had black keys narrower than the 24 pixels WCAG 2.2 asks for.

## Opus 5.6: little left to fix

None of the 18 Opus pages had a cream background, all-caps labels, middle dots or arrows on buttons, with or without the skill. One page without the skill highlighted a number in its headline, another habit the skill warns about. An automated accessibility check found no contrast errors on either side.

| Opus 5.6 | Without | With |
|---|---|---|
| Any cliché | 1 of 9 | 0 of 9 |
| Low-contrast text | 0 of 9 | 0 of 9 |
| Web font | 2 of 9 | 3 of 9 |
| Median time | 103 s | 96 s |
| Median cost | $0.42 | $0.42 |

We can't tell whether that comes from the model or from instructions built into Claude Code. For you the result is the same: on Opus, don't expect the skill to transform a page.

[Halit Sever's six-page test](https://www.halit.org/posts/claude-code-frontend-design-skill), also on Opus 5.6, found no all-caps labels, dots or arrows either way. It did find a clearer font difference: web fonts on three of three pages with the skill and none without.

## The skill does not make your page unique

Here are all six Opus pages for the piano tuner.

<figure>
<img src="/static/blog/frontend-design-skill/opus-piano-six.webp" width="1296" height="1288" loading="lazy" decoding="async" style="width:100%;height:auto" alt="Six piano tuner homepages in deep red or golden yellow. Every one has a large plain headline and wavy string lines in the first screen.">
<figcaption>Six separate runs on Opus 5.6. Left: without the skill. Right: with it.</figcaption>
</figure>

Every page is deep red or golden yellow, and every page has a slider that lets you tune a wobbling string by ear. It is a lovely idea once. It came up six times out of six, three of them without the skill. The Opus invoicing pages were alike too: all six opened with a big headline and a sample invoice on pink, yellow or navy.

The skill moved Sonnet to new ideas, but those runs matched each other as well:

- All three piano pages had a playable keyboard.
- All three invoicing pages had a slightly tilted sample invoice next to the headline.

So the skill didn't cause the sameness, and it didn't cure it. The same model reading the same brief tends to land on the same obvious idea. If a competitor gives Claude a brief like yours, expect a similar page.

## How to get a different page: give a direction

We ran the piano prompt six more times with the skill installed, three on each model, and added three sentences:

```text
Direction: open with the price and the booking form side by side, with no demo
or interactive toy. Use a white background, dark green text and a large serif
headline. Set the services as a plain price list.
```

All six pages followed it: price and form side by side, white page, dark green text, serif headline, no toy. That includes the two Sonnet pages where the skill never loaded, so the direction did this work, not the skill. The skill is written to allow it: it says the brief's own words "always win".

Those six pages also look alike, because we gave them all the same direction. The difference is that the idea was ours, not the model's first guess.

To write your own, decide four things before you open Claude:

1. **What comes first.** Name the content of the first screen: a price, a form, a product view, a photo.
2. **What to leave out.** Ours was the interactive toy.
3. **Color and type.** Name the background, the text color and the kind of headline.
4. **How the main content is set.** A price list, a table, a set of steps, one long page.

If you can't name them, look at real pages first. Pick two or three from the [TastefulKit library](/explore/), which you can browse without an account, and write down one thing to borrow from each. Our guide to [giving AI coding agents better design references](/blog/design-references-ai-coding-agents/) shows how to turn a screenshot into instructions like the ones above. If your product already has a visual system, put it in a [DESIGN.md file](/blog/design-md/) instead.

## Should you install it?

| Your situation | Our advice |
|---|---|
| Sonnet, new marketing page | Install it and call it by name |
| Opus, new page | Optional; spend the effort on a direction |
| App screen or dashboard | Small gain in our test; your component library matters more |
| Existing page to improve | Not tested here; [Impeccable](/blog/impeccable-skill/) has commands for that job |
| Company site with a strict build process | Compare [Taste Skill](/blog/taste-skill/) |

Use one style skill at a time. Two of them give Claude competing instructions about the same choices. Our [comparison of Claude design skills](/blog/claude-design-skills/) covers which reviewers to add afterwards.

## How we tested

- **Setup:** Claude Code 2.1.337 on Linux with our own settings, plugins and MCP servers turned off. The models were `claude-opus-5-6` and `claude-sonnet-5-5`. This Claude Code version printed a warning that it did not recognize the Opus model name.
- **Prompts:** a landing page for an invoicing app, a one-page site for a piano tuner and an order screen for a plant nursery. Each prompt was one short paragraph asking for a single HTML file. Nobody corrected anything between the prompt and the result.
- **Skill:** the September 3, 2026 version, as a project file. We did not call it by name. The order screen that skipped it still counts as "with".
- **Checks:** a script opened each page in Chromium 161 at 1440 and 390 pixels wide, counted the clichés and ran axe-core 4.14.1. We also looked at every first screen. "Cream" means the page's base background is very close to the `#F4F1EA` named in the skill. "All-caps labels" means any visible all-caps text of four letters or more. Every web font came from Google Fonts. Build time is the whole Claude Code run.
- **Phones:** none of the 42 pages scrolled sideways at 390 pixels.

The limits: three runs per combination is a small sample, and other prompts could behave differently. Claude could only read and write files, so it could not take the screenshots the skill recommends. We tested new HTML pages only, not React projects or redesigns. The screenshots come from a Linux machine, so fonts such as Gill Sans were replaced. Counting clichés does not measure taste, and we did not test whether visitors prefer either version.

## Questions about frontend-design

### Is the frontend-design skill free?

Yes. It is published under the Apache 2.0 license. It adds some usage: on Sonnet the median page cost $0.17 instead of $0.10 at API prices.

### Is it already included in Claude Code?

It was not in our test setup. The list of built-in skills in version 2.1.337 did not include frontend-design until we added it. That list does have a skill called `design`. Claude did not use it in any of our runs.

### Does it work with React or Tailwind?

The file contains design guidance, not framework code, so nothing in it is tied to plain HTML. We only tested plain HTML pages.

### Does it check accessibility?

No. It asks for visible keyboard focus, reduced motion support and mobile layouts, but it doesn't test them. Check the finished page in a browser, with a keyboard and with an accessibility tool.

You can see the skill's install count and source in the [TastefulKit catalogue entry](/ai-skills/c3ce5e5d-929d-4177-aa60-c5c9eb4d8b10/), or [browse all AI design skills](/ai-skills/).
