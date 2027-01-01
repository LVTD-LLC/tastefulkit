---
title: "Vuetify vs PrimeVue vs Nuxt UI in 2026: Tested on One Table"
description: "We built the same customer table in Vuetify, PrimeVue and Nuxt UI, then compared size, sorting, search and select all. PrimeVue 5 also needs a license."
author: "TastefulKit"
date: 2026-12-11
updated: 2027-01-01
draft: false
related:
  - best-vue-ui-libraries
  - best-headless-ui-libraries
  - design-references-ai-coding-agents
roundup_items:
  - name: "Nuxt UI"
    path: /ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/
  - name: "Vuetify"
    path: /ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/
---

- **Choose [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/)** if you use Tailwind CSS and don't mind writing more code for a data table. It is MIT-licensed and works in plain Vue as well as Nuxt.
- **Choose [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/)** if you want a finished table and a complete Material Design system without Tailwind. It is also MIT-licensed.
- **Choose [PrimeVue](https://primevue.dev/)** if you want a ready-made tree table or tree select, and its license works for you. PrimeVue 5 is free only for individuals and small organizations that qualify. PrimeVue 4 is still MIT-licensed.

Data tables are a common reason to pick one of these three, so we built the same one in each on **December 27, 2026**: 120 customers, ten per page, with search, sortable columns and a checkbox on every row. Then we ran the same scripted mouse and keyboard checks on each one in Chromium.

**We tested PrimeVue 4.5.5, not PrimeVue 5**, because version 5 requires a license key. PrimeTek's [migration guide](https://primevue.dev/migration/v5/) says existing apps should upgrade without code changes, although it also lists old components that are now gone, such as Dropdown and Calendar. If you use version 5, repeat the checks below.

## What the same table costs in each library

| Library | JavaScript | CSS |
| --- | --- | --- |
| [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/) | 107.0 kB | 44.3 kB |
| [PrimeVue 4](https://primevue.dev/) | 122.6 kB | 0 kB |
| [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/) | 106.7 kB | 26.8 kB |

*Gzipped production builds with Vite 8.4.6 and Vue 3.5.48. JavaScript is what each library added to a plain version of the page (25.6 kB). CSS is the total. PrimeVue keeps its styles in the JavaScript. Versions: Vuetify 4.4.2 with SVG icons, PrimeVue 4.5.5 with the Aura theme, and Nuxt UI 4.13.3 without Vue Router.*

**Size won't decide this one.** The three are close, and later screens usually add less because components share code. You can shrink Vuetify's CSS from 44.3 kB to 18.2 kB by importing `vuetify/styles/core` if you don't use its color palette or utility classes, such as `d-flex` and `mt-4`.

**The amount of code is a bigger difference.** Our page took 30 lines with Vuetify, 35 with PrimeVue and 69 with Nuxt UI, not counting blank lines. Vuetify and PrimeVue come with sorting, checkboxes and page buttons, so you mostly list your columns. Nuxt UI gives you a styled table on top of [TanStack Table](https://tanstack.com/table/v8). You write the sort buttons and checkboxes yourself and connect a separate pagination component. That is more work, but you control every part.

## Where the tables behaved differently

| Library | Select all | After search |
| --- | --- | --- |
| [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/) | 10 rows | Page 1 |
| [PrimeVue 4](https://primevue.dev/) | 120 rows | Page 2 |
| [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/) | 10 rows | Page 1 |

*Select all: how many of the 120 rows it picked. After search: the page shown when we searched from page 3. Default settings, or the code from the library's own examples. The results were the same in three runs.*

### "Select all" can mean ten rows or all of them

In PrimeVue, the checkbox in the header selected **all 120 customers**, including the 110 on other pages. During a search it selected every match. In Vuetify and Nuxt UI it selected only the ten on screen. If the next button is "Delete" or "Send email", that difference matters. Show the number of selected rows next to the action, whichever library you use.

You can change what the checkbox does:

- **Vuetify:** add `select-strategy="filtered"` to select every row that matches the search. The value `all` selected all 120 rows even when a search was showing only 12 of them.
- **Nuxt UI:** use TanStack's `toggleAllRowsSelected`, `getIsAllRowsSelected` and `getIsSomeRowsSelected` in place of the versions with `Page` in the name. This also selects every match.
- **PrimeVue:** version 4.5.5 has no setting for "this page only". Control the checkbox yourself with the `selectAll` property, starting at `false`, and the `select-all-change` event.

### PrimeVue can hide the first search results

We went to page 3 and searched for "grace", which matches 12 customers. Vuetify and Nuxt UI went back to page 1. PrimeVue showed page 2 of the results, with only the last two matches on it. Someone could easily think there were only two results.

To fix it, go back to the first row whenever the search changes. Here `filters` is the object you already pass to the table:

```ts
import { ref, watch } from 'vue'

const first = ref(0)
watch(() => filters.value.global.value, () => {
  first.value = 0
})
```

Then add `v-model:first="first"` to the `DataTable`. With that change, the search started on page 1.

### Keyboard and screen reader details

- **Nuxt UI** puts a real button in each sortable header, because its example tells you to. Enter and Space both work.
- **PrimeVue** makes the header itself focusable, and both keys work. Its default checkbox labels are confusing: an unticked row is called "Row Unselected". You can change `selectRow`, `unselectRow`, `selectAll` and `unselectAll` in the `locale.aria` settings.
- **Vuetify** also makes the header focusable, but only Enter sorts. `aria-sort` appears only after a column is sorted.

PrimeVue and Vuetify don't tell screen readers that the header is a button. And in all three, the row checkboxes don't say which customer they belong to. In Nuxt UI you can put the name in the label you write, and in Vuetify you can replace the checkbox through the `item.data-table-select` slot. The automated checker axe-core reported nothing on any of the three pages, so don't rely on it to catch these details. We didn't test with a screen reader.

## Two setup problems to avoid

**Vuetify needs an icon set, even for checkboxes.** Without one, the build worked and showed no error, but the checkboxes were invisible. Vuetify's [icon guide](https://vuetifyjs.com/en/features/icon-fonts/) recommends SVG icons for production. Installing `@mdi/js` and setting them up added 3.3 kB.

**Nuxt UI may download your icons from another server.** In a plain Vue app, installing `@iconify-json/lucide` builds in the icons Nuxt UI uses itself. The sort icon we added was still requested from `api.iconify.design`. Turning on scanning in `vite.config.ts` stopped the request:

```ts
ui({
  icon: { clientBundle: { scan: true } }
})
```

By default, scanning skips `.ts` and `.js` files. It only finds icon names written out in full, from collections you have installed. Nuxt UI's [icon guide](https://ui.nuxt.com/docs/getting-started/integrations/icons/vue) covers the other cases.

## What changed in PrimeVue 5

PrimeVue 5.0.0 came out on **July 15, 2026** under the PrimeUI License instead of MIT, and it needs a license key. There are two main options:

- **Community License (free).** Individuals and students qualify. An organization must have fewer than 5 developers in total, fewer than 10 employees, under $1 million in yearly revenue and no more than $3 million in outside funding. Public-sector, government-funded and educational organizations don't qualify. You confirm that you still qualify every 12 months.
- **Commercial License (paid).** You pay once per developer and get one year of updates. On January 1, 2027 the [pricing page](https://primeui.dev/pricing) still showed the launch price of $599 per developer, marked as ending December 31, 2026. The regular price is $799, so plan for that. Another year of updates was $399 per developer. Larger teams can ask for a quote on a yearly site license.

**Two different counts matter.** To see if you qualify for the free license, count every developer in the organization, even those who never touch PrimeVue. For paid licenses, count only the people who write or maintain code that uses it, including code built on your own wrapper around it.

**A missing or invalid key shows a license notice**, and the Commercial terms say that includes deployed apps. The key is checked offline.

The full rules are in the [Community](https://primeui.dev/licenses/community) and [Commercial](https://primeui.dev/licenses/commercial) terms, and our [PrimeUI license guide](/blog/primeng-primereact-primevue-license/) goes through them in more detail. This is not legal advice.

**You can stay on PrimeVue 4.** It is MIT-licensed, and PrimeTek points open-source projects to it. Its latest release, 4.5.5, is from April 8, 2026, so think about how long you want to depend on it.

## Versions, licenses and components

- **[Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/) 4.4.2:** MIT license. Material Design, without Tailwind.
- **[PrimeVue](https://primevue.dev/) 5.0.6:** PrimeUI License (version 4 is MIT). Four themes, or an unstyled mode.
- **[Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/) 4.13.3:** MIT license. Needs Tailwind CSS 4.

They all have a data table and a tree view. These components are harder to find:

- **Tree table:** ready-made only in PrimeVue. Nuxt UI's table can show nested rows with its `get-sub-rows` setting, but you write the expand buttons.
- **Tree select:** only in PrimeVue.
- **Rich-text editor:** in Nuxt UI, and in PrimeVue 5 for now.

*Versions and licenses are from npm on December 27, 2026. Components are from the published Vuetify and Nuxt UI packages, and from PrimeVue 5.0.6.*

**Don't choose PrimeVue 5 for its rich-text editor.** It still works, but PrimeTek has [deprecated it](https://primevue.dev/migration/v5/) and plans to remove it in version 6. The replacement is a separate PrimeUI PRO editor, which the Community License doesn't include. Nuxt UI's editor is free.

Looking for a different component? Our Vue UI library guide has a [table of which library includes what](/blog/best-vue-ui-libraries/#need-one-vue-component-check-which-library-ships-it).

## Vuetify vs PrimeVue

**Pick Vuetify** if you like Material Design, or if PrimeVue's license is a problem. Any company can use it without a key. The layout, grid and components follow one system, which helps a team without a designer keep screens consistent.

**Pick PrimeVue** if you need its tree table or tree select, or a look that isn't Material Design. Its Aura, Lara and Nora themes are a shorter route than restyling Vuetify.

If you would have to pay for PrimeVue, compare the price with the time it would take to build the missing component on Vuetify.

## Nuxt UI vs Vuetify

**Pick Nuxt UI** if you already use Tailwind CSS. You style it with the same classes as the rest of your app. The components that used to be sold as Nuxt UI Pro are now included for free.

**Pick Vuetify** if you don't want Tailwind, or if you have many tables to build and want less code in each one.

## Nuxt UI vs PrimeVue

**Pick Nuxt UI** if its components cover your hardest screen. You avoid the license question.

**Pick PrimeVue** if you want a table that works with little code, or a ready-made tree table. It also has an `unstyled` mode, so you can keep its behavior and add your own Tailwind classes. If you also build in React or Angular, PrimeReact and PrimeNG are part of the same family and license.

## Where shadcn-vue fits

[shadcn-vue](/ui-libraries/0ec02d9e-28d3-43f5-8e72-32d328321d75/) uses Reka UI and Tailwind, like Nuxt UI. The difference is who looks after the code. shadcn-vue copies component files into your project, so you can change anything but have to maintain them. Nuxt UI stays a package that you update. Our [Vue UI library guide](/blog/best-vue-ui-libraries/) compares both on the same form.

## How to decide in an afternoon

1. **Check the license.** If PrimeVue 5 would be paid for you, get the price approved, use version 4 or drop it.
2. **Check the styling.** No Tailwind means no Nuxt UI. No Material Design makes Vuetify a poor fit.
3. **Build your hardest table.** Use your own data, then try "select all", a search from the last page, and sorting with the keyboard.
4. **Compare how they look.** Open the [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/) and [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/) references and PrimeVue's own demos, and note what you want to keep in the [reference brief builder](/tools/reference-brief/).

## Questions

### Is PrimeVue still free?

PrimeVue 4 is free for any use under the MIT license. PrimeVue 5 is free for individuals and for organizations that meet every condition of the Community License. Everyone else has to pay.

### Is Vuetify still free?

Yes. Vuetify 4.4.2 is MIT-licensed.

### Is Nuxt UI only for Nuxt?

No. We used it in a plain Vue app with Vite for this test. It also supports Inertia.

### Can I use PrimeVue with Tailwind CSS?

Yes. Turn on `unstyled` mode and pass your own classes to each part of a component.
