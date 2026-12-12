---
title: "PrimeNG, PrimeReact and PrimeVue License in 2026: Is Prime Still Free?"
description: "PrimeNG 22, PrimeReact 11 and PrimeVue 5 left MIT for the PrimeUI License. Who still uses them free, the last MIT versions, and MIT alternatives."
author: "TastefulKit"
date: 2026-12-12
draft: false
related:
  - vuetify-vs-primevue-vs-nuxt-ui
  - best-angular-ui-libraries
  - material-ui-alternatives
roundup_items:
  - name: "Angular Material"
    path: /ui-libraries/2fc52a1d-3c1e-44f7-8c98-c6aa45768c41/
  - name: "NG-ZORRO"
    path: /ui-libraries/18b70481-ef49-4a7e-9c92-4a35bc1e1007/
  - name: "Mantine"
    path: /ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/
  - name: "Ant Design"
    path: /ui-libraries/bd3cb8a6-e9e4-4461-9230-7b3967f62903/
  - name: "Vuetify"
    path: /ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/
  - name: "Nuxt UI"
    path: /ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/
---

**PrimeNG, PrimeReact and PrimeVue are no longer MIT-licensed.** On **July 15, 2026**, PrimeTek published PrimeNG 22.0.0, PrimeReact 11.0.0 and PrimeVue 5.0.0 under one new license, the PrimeUI License. Every release since then uses it, up to the current PrimeNG 22.1.6, PrimeReact 11.2.4 and PrimeVue 5.0.6 (all published November 27, 2026).

The short answer to "is Prime still free?":

- **Free** if you are an individual developer or student, or an organization that meets every Community License condition: fewer than 5 developers in total, fewer than 10 employees, under $1 million annual revenue, never more than $3 million in outside funding, and not a public-sector, government-funded or educational body.
- **Paid** for every other organization, under a per-developer Commercial License.
- **Still MIT** if you stay on PrimeNG 21, PrimeReact 10 or PrimeVue 4. Those versions keep their original license.

We downloaded the published npm packages on **December 12, 2026**, read the license file inside each one, and read PrimeUI's [Community](https://primeui.dev/licenses/community) and [Commercial](https://primeui.dev/licenses/commercial) license pages the same day. This page summarizes what those documents say. It is not legal advice; read the terms yourself, and ask PrimeTek directly about any case your organization depends on.

## The license change at a glance

| Library | Last MIT line (npm tag) | Framework range of that MIT release | First PrimeUI-licensed release | Latest release, Dec 12, 2026 |
| --- | --- | --- | --- | --- |
| PrimeNG | 21.1.10 (`v21-stable`), Sep 9, 2026 | Angular `^21.0.7` | 22.0.0, Jul 15, 2026 | 22.1.6, requires Angular `^22.1.0` |
| PrimeReact | 10.9.9 (`v10-stable`), Aug 27, 2026 | React 17, 18 or 19 | 11.0.0, Jul 15, 2026 | 11.2.4, requires React 19 or later |
| PrimeVue | 4.5.5 (`v4-stable`), Apr 8, 2026 | Vue `^3.5.0` | 5.0.0, Jul 15, 2026 | 5.0.6, requires Vue `^3.5.0` |

*Source: npm registry metadata and published package files, read December 12, 2026. The PrimeVue 4 range is declared by its `@primevue/core` dependency.*

Three details in that table matter more than they first appear:

- **The MIT lines kept getting releases after the switch.** PrimeReact 10.9.9 and PrimeNG 21.1.10 were published in August and September 2026, after the PrimeUI versions launched. The license pages we read do not promise how long that continues.
- **PrimeNG's `package.json` license field is misleading on older versions.** PrimeNG has declared `SEE LICENSE IN LICENSE.md` since version 18. Up to 21.x, that file says the community versions are MIT and that only the paid `-lts` builds use a commercial license. From 22.0.0 the file is the PrimeUI License. Check the file, not just the field.
- **The public GitHub repositories stop at the MIT line.** On December 12, 2026 the `package.json` on the default branch of each primefaces repository read 21.1.10, 10.9.9 and 4.5.5. The Community License page says the new versions "are distributed as compiled packages", and the license forbids reverse-engineering them.

## What the PrimeUI License requires

The same license file ships in all three packages, and all three depend on a new package, `@primeui/license-manager`, either directly or through `@primereact/core`. Two licenses apply, chosen by eligibility.

**Community License (free).** Individuals qualify with no further conditions. An organization qualifies only if it meets all five conditions listed above, and the developer count includes every developer in the organization, not just those using PrimeUI. It covers up to 4 developer seats, includes the same core library features as the paid license, and must be renewed every 12 months by reconfirming eligibility, with a 30-day grace period. It does not include PrimeUI Pro components, PrimeBlocks, Theme Designer or Premium Support.

**Commercial License (paid).** For every organization that does not qualify. It is licensed per developer, is perpetual for the versions released during your update period, and includes one year of updates; renewal is optional. Larger organizations can ask for an annual Site License instead of counting seats. Prices are on PrimeUI's [pricing page](https://primeui.dev/pricing).

Both licenses work the same way in practice:

- **You need a license key.** The license file says verification is offline, with no telemetry, and "a missing, invalid, or expired key may cause the software to display a license notice."
- **Seats follow who writes code against the components.** Back-end developers, QA, designers and DevOps who never touch PrimeUI code do not need a seat. CI pipelines and build servers do not need one either.
- **Internal wrappers do not avoid seats.** If you build a design system on top of PrimeNG, PrimeReact or PrimeVue, developers who build apps on that layer still need seats.
- **Redistribution needs a separate OEM License.** If your product lets customers build with the components, such as a low-code platform or SDK, neither standard license covers it.

### Where the package file and the full terms disagree

The short license file inside the npm package says "individuals, students, non-profits, and non-commercial open source projects also qualify" for the Community License. The full Community terms, last updated August 26, 2026, say otherwise on both points: non-profits must meet the same size, revenue and funding criteria as anyone else, and "PrimeUI does not include a separate open source program." Open-source projects are pointed to the MIT versions instead (PrimeNG 21, PrimeVue 4, PrimeReact 10 and earlier).

The package file directs readers to those full terms, so plan around the stricter reading. If your eligibility depends on non-profit or open-source status, get PrimeTek's answer in writing before you upgrade.

## Which situation are you in?

### You qualify for the Community License

Upgrading costs nothing today. Register for a key, add it to your build, and put the renewal date in your calendar. Also set a reminder to recheck eligibility when anything changes: hiring a 5th developer anywhere in the organization, reaching 10 employees, passing $1 million in revenue, raising more than $3 million, or taking public funding. The terms say there is no retroactive charge when you cross a threshold, but you then need a Commercial License to keep using the software.

### You do not qualify, and you rely on Prime components

Price the Commercial License for the developers who actually write code against the components, and compare it with the engineering time to replace them. The comparison is often closest for data-heavy screens, because few free libraries package the same depth. The published PrimeNG 22.1.6 package includes Table, TreeTable, TreeSelect, OrganizationChart and a rich-text Editor.

**If you use PrimeReact, check your components before you plan any upgrade.** PrimeReact 11 is restructured on new `@primereact/core` and `@primereact/headless` packages. The published 11.2.4 package has no TreeTable, TreeSelect or Editor folders, while 10.9.9 has all three. Moving to 11 can mean replacing components, not just changing a license.

### You want to stay on the MIT versions

This is a legitimate choice, but its runway differs by framework:

- **PrimeNG 21 is tied to Angular 21.** Its peer range is `^21.0.7`, and Angular 22 has been out since June 3, 2026. According to [Angular's release page](https://angular.dev/reference/releases), Angular 21's long-term support ends around June 2027. After that, staying on MIT PrimeNG means staying on an unsupported Angular, or migrating away.
- **PrimeReact 10 accepts React 17 through 19.** React 19 is still the current major (19.3.1 on npm), so there is no framework pressure yet. The pressure will come with the next React major.
- **PrimeVue 4 accepts Vue `^3.5.0`.** Vue 3.5 is still current (3.5.47), so the same applies. Note that the last PrimeVue 4 release is from April 2026, earlier than the other two MIT lines.

Pin the major version in `package.json` (for example `"primeng": "~21.1.10"` or `"^21.1.10"`) so a routine update does not move you to the PrimeUI-licensed release.

### You are leaving Prime

Choose by framework, and test your most demanding screen before committing. Every alternative below was MIT or Apache-2.0 on npm on December 12, 2026.

## MIT alternatives to PrimeNG

- **[Angular Material](/ui-libraries/2fc52a1d-3c1e-44f7-8c98-c6aa45768c41/)** (`@angular/material` 22.3.3, MIT). The Angular team's own suite, released in step with Angular itself, so it never blocks a framework upgrade. It has a data table and tree but no tree table, and a Material Design look you will need to theme if your brand differs.
- **[NG-ZORRO](/ui-libraries/18b70481-ef49-4a7e-9c92-4a35bc1e1007/)** (`ng-zorro-antd` 22.2.1, MIT). Ant Design for Angular, and the closest match to PrimeNG's breadth for dense enterprise screens: the published package includes a table, tree, tree view and tree select.
- **[spartan](/ui-libraries/5370db47-f2c4-42a4-8d1d-a0775c156b0a/)** and **[Taiga UI](/ui-libraries/421ac84a-6629-4774-a01d-2f85ef920115/)** for teams who want Tailwind-styled source in their project (spartan) or a large modular system (Taiga UI, Apache-2.0).

Our [Angular UI library guide](/blog/best-angular-ui-libraries/) has a dated table of the Angular versions each of these accepts.

## MIT alternatives to PrimeReact

- **[Mantine](/ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/)** (`@mantine/core` 9.9.1, MIT). A complete suite with forms, date inputs, notifications and hooks, without a strong house style to fight.
- **[Ant Design](/ui-libraries/bd3cb8a6-e9e4-4461-9230-7b3967f62903/)** (`antd` 6.7.3, MIT). The closest to PrimeReact for data-dense admin screens, with table, tree, tree select and form components in one package.
- **[shadcn/ui](/ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/)** (CLI 4.24.1, MIT) when you would rather own component source in your repository than depend on any vendor's release schedule.

The [Material UI alternatives guide](/blog/material-ui-alternatives/) compares these and three more by styling engine and React range.

## MIT alternatives to PrimeVue

- **[Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/)** (4.4.0, MIT). A complete Material Design system for teams that want one opinionated suite.
- **[Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/)** (`@nuxt/ui` 4.13.2, MIT). Tailwind-native components on Reka UI; the former paid Pro components are now included free.
- **[Element Plus](/ui-libraries/4565a7ec-b1ae-456e-83db-cda5d5fd10ed/)** (2.14.9, MIT). A broad desktop-oriented suite with tree select and a virtualized table.

For a full head-to-head, read [Vuetify vs PrimeVue vs Nuxt UI](/blog/vuetify-vs-primevue-vs-nuxt-ui/).

## If the data table was the reason you chose Prime

Many teams adopted Prime for its DataTable. You can replace that piece separately from the rest of the suite:

- **[AG Grid](/ui-libraries/48648eb7-025e-4515-b744-77054a9d80e7/)** Community (`ag-grid-community` 37.0.0, MIT) works with Angular, React and Vue. Some advanced grid features are only in its paid Enterprise edition, so check the feature list against your needs.
- **[TanStack Table](https://tanstack.com/table)** (9.3.x, MIT, with Angular, React and Vue adapters) is headless: it handles sorting, filtering, grouping and pagination logic, and you render the markup with your own components.

## Where Prime still wins

Leaving is not automatically the right call. Prime has three advantages none of the alternatives above fully replace:

- **One component model across three frameworks.** PrimeNG, PrimeReact and PrimeVue share the `@primeuix` styling packages and design tokens. An organization that builds in Angular, React and Vue can keep one visual language and one set of conventions. No other option here covers all three.
- **Depth in one package.** PrimeNG and PrimeVue each ship a tree table, tree select, organization chart, pick list and rich-text editor alongside the basics. Replacing them can mean combining several libraries.
- **Free for small teams.** For individuals and organizations that qualify, the Community License includes the same core features as the paid license, with no royalties and unlimited applications.

## Questions

### Is PrimeNG free?

PrimeNG 21 and earlier community versions are MIT-licensed and free for any use. PrimeNG 22, released July 15, 2026, is free only under the Community License, for individuals and for organizations that meet all of its size, revenue, funding and sector conditions. Other organizations need a paid Commercial License.

### Is PrimeReact still open source?

The versions published on npm under the PrimeUI License are not open source: they are compiled packages whose license forbids reverse-engineering and redistribution. PrimeReact 10 and earlier remain MIT-licensed, and the public GitHub repository's default branch was at 10.9.9 on December 12, 2026.

### Can I keep using PrimeVue 4 for free?

Yes. PrimeVue 4.5.5 and earlier are MIT-licensed, and upgrading Prime does not change the license of versions you already use. Pin the version so your package manager does not move you to PrimeVue 5.

### Does every developer on my team need a PrimeUI seat?

No. Only developers who write, modify or maintain code that uses the components need a seat, including developers building on an internal wrapper around them. CI servers, designers, QA and back-end developers who never touch that code do not. For Community eligibility, however, every developer in the organization counts toward the limit of fewer than 5.

### Will my app break without a license key?

The license file says a missing, invalid or expired key "may cause the software to display a license notice." Verification runs offline, so it does not depend on a network connection. Do not ship a PrimeUI-licensed release without a key.

## Compare the look before you switch

A license decision decides what you can use; it does not tell you what your product should look like. [Browse the UI library collection](/ui-libraries/) to see the alternatives above on real pages before you commit, and if an AI coding agent will do the migration, give it both a visual reference and version-specific documentation, as described in our [guide to design references for AI coding agents](/blog/design-references-ai-coding-agents/).
