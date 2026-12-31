---
title: "6 Best Vue UI Libraries in 2026, Tested on One Form"
description: "We built the same form in Nuxt UI, Vuetify, Element Plus, Naive UI, shadcn-vue and Reka UI, then compared bundle size, form errors and keyboard use."
author: "TastefulKit"
date: 2026-10-13
updated: 2026-12-25
draft: false
roundup_items:
  - name: "Nuxt UI"
    path: /ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/
  - name: "Vuetify"
    path: /ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/
  - name: "Element Plus"
    path: /ui-libraries/4565a7ec-b1ae-456e-83db-cda5d5fd10ed/
  - name: "Naive UI"
    path: /ui-libraries/d5bdabb5-0af2-4c80-9a24-079a7f3ede3c/
  - name: "shadcn-vue"
    path: /ui-libraries/0ec02d9e-28d3-43f5-8e72-32d328321d75/
  - name: "Reka UI"
    path: /ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/
---

The best Vue UI library depends on how much of the design you want to make yourself:

- **You use Tailwind CSS and want finished components:** [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/). It works in plain Vue as well as Nuxt.
- **You want one complete design system without Tailwind:** [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/).
- **You are building an admin tool full of forms and tables:** [Element Plus](/ui-libraries/4565a7ec-b1ae-456e-83db-cda5d5fd10ed/).
- **You want to set your theme in TypeScript:** [Naive UI](/ui-libraries/d5bdabb5-0af2-4c80-9a24-079a7f3ede3c/).
- **You want to edit the component code:** [shadcn-vue](/ui-libraries/0ec02d9e-28d3-43f5-8e72-32d328321d75/).
- **You have your own design and only need the behavior:** [Reka UI](/ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/).

To see how they differ in practice, we built the same screen six times on **December 25, 2026**: a button that opens an "Edit customer" dialog with an email field, a plan menu, and Cancel and Save buttons. We measured each production build, then used the form with a keyboard in Chromium and saved an invalid email to see what happened.

## What the same form costs in each library

| Library | JavaScript | CSS |
| --- | --- | --- |
| [Reka UI](/ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/) | 36.7 kB | 2.0 kB |
| [shadcn-vue](/ui-libraries/0ec02d9e-28d3-43f5-8e72-32d328321d75/) | 54.1 kB | 7.6 kB |
| [Element Plus](/ui-libraries/4565a7ec-b1ae-456e-83db-cda5d5fd10ed/) | 78.2 kB | 10.0 kB |
| [Vuetify](/ui-libraries/587e6e40-a780-4fbb-b5ee-11536517a74a/) | 95.7 kB | 43.5 kB |
| [Nuxt UI](/ui-libraries/db651335-4e35-4614-a821-a1b39293bdc7/) | 96.1 kB | 27.3 kB |
| [Naive UI](/ui-libraries/d5bdabb5-0af2-4c80-9a24-079a7f3ede3c/) | 98.6 kB | 0 kB |

*Gzipped sizes reported by Vite 8.4.6 with Vue 3.5.48. JavaScript is what each library added to the same page without it (25.0 kB). CSS is the total. Naive UI keeps its styles in the JavaScript. Nuxt UI is measured without Vue Router; with the router from its setup guide it added 106.2 kB. Element Plus uses its recommended on-demand import. Reka UI has only a few basic Tailwind styles, so a finished design needs more CSS. Versions: Reka UI 2.13.0, shadcn-vue 2.9.0, Element Plus 2.14.10, Vuetify 4.4.2, Nuxt UI 4.13.3 and Naive UI 2.45.3.*

**This is the cost of a first form, not a whole app.** The components in a library share code, so later screens usually add less than the first. The differences matter most on public pages that people open once on a phone.

Two settings changed these numbers a lot:

- **Element Plus:** import components on demand. When we registered the whole library instead, the added JavaScript grew from 78.2 kB to 291.4 kB and the CSS from 10.0 kB to 48.7 kB. The [quick start](https://element-plus.org/en-US/guide/quickstart.html) shows both setups.
- **Vuetify:** import `vuetify/styles/core` instead of `vuetify/styles` if you don't use its color palette or utility classes, such as `d-flex` and `mt-4`. Our CSS fell from 43.5 kB to 17.7 kB and the form looked almost the same. Vuetify explains this in its [style entry points guide](https://vuetifyjs.com/en/styles/entry-points/).

## What happened when we saved an invalid email

Every library kept keyboard focus inside the dialog, closed it with Escape, and let us change the plan with the arrow keys. The differences were in the details that people using a screen reader depend on:

| Library | What you need to add |
| --- | --- |
| Vuetify | Dialog name, focus return |
| Nuxt UI | Error announcement, darker error color |
| Element Plus | Error connection, darker error color |
| shadcn-vue | Field labels, error connection |
| Naive UI | Dialog name, field labels, error connection, error announcement |
| Reka UI | Field labels and everything about the error message |

Anything not listed worked by default. Vuetify and Nuxt UI were the only two that connected the error message to the field for us.

*"Announcement" means the message is marked as an alert, so a screen reader should read it when it appears. "Connection" means the field points to its message. We checked the HTML and keyboard behavior three times per library, with the same result each time. We did not test with a screen reader.*

None of this rules a library out. You can fix most of it once, in a shared form component:

**Element Plus and Nuxt UI:** choose a darker error color. On white, the default has a contrast of 2.9:1 in Element Plus and 3.8:1 in Nuxt UI. Accessibility guidelines ask for at least 4.5:1 for text this size.

**Element Plus, Naive UI and shadcn-vue:** connect the error message to the field. Give the message an `id`, then put that `id` in the field's `aria-describedby`.

**Naive UI:** connect each label to its field yourself. This gave the email field a name in our test:

```vue
<n-form-item label="Email" :label-props="{ for: 'email' }">
  <n-input v-model:value="email" :input-props="{ id: 'email' }" />
</n-form-item>
```

Its select menu is harder to fix. It worked with the keyboard, but nothing in its HTML told assistive technology that it was a menu or which option was selected. If accessibility is a requirement for your product, test that component before you choose Naive UI.

**Vuetify:** give the dialog a name, and open it with the `activator` slot. When we opened it from a separate button, closing it did not return focus to that button. This version did:

```vue
<v-dialog v-model="open" aria-labelledby="edit-title">
  <template #activator="{ props }">
    <v-btn v-bind="props">Edit customer</v-btn>
  </template>
  <v-card>
    <v-card-title id="edit-title">Edit customer</v-card-title>
  </v-card>
</v-dialog>
```

Naive UI's dialog had no name either. Adding `aria-label` to `n-modal` fixed it.

## Two setup problems to know about

**TypeScript 7 breaks shadcn-vue builds with Vue 3.5.48.** Our first build failed with "No fs option provided to `compileScript`". Vue 3.5.48 can't read imported prop types with TypeScript 7, and shadcn-vue's component files use them. Installing TypeScript 6.0.3 fixed it. Vue [merged a fix](https://github.com/vuejs/core/pull/16756) on December 24, so a later release should remove the problem. If you start from Vite's Vue template, you already get TypeScript 6.

**Two libraries contact another server by default.** Nuxt UI in a plain Vue app downloaded its icons from `api.iconify.design` when we opened the dialog. Run `npm install @iconify-json/lucide` to build them into your app instead, as its [icon guide](https://ui.nuxt.com/docs/getting-started/integrations/icons/vue) recommends. That added about 2 kB and stopped the request. If you add icons of your own, turn on icon scanning too, as shown in our [table test](/blog/vuetify-vs-primevue-vs-nuxt-ui/#two-setup-problems-to-avoid). shadcn-vue's default setup loads the Geist font from Google Fonts through the first line of your CSS file. Host the font yourself if your privacy rules require it.

## Need one Vue component? Check which library ships it

Every library here has tabs, dialogs and date pickers. Data tables, toolbars, menu bars and tree views are where they differ. A dash means the library has no dedicated component for it.

| You need | Nuxt UI | Vuetify | Element Plus | Naive UI | shadcn-vue | Reka UI |
| --- | --- | --- | --- | --- | --- | --- |
| Tabs | [Tabs](https://ui.nuxt.com/docs/components/tabs) | [Tabs](https://vuetifyjs.com/en/components/tabs/) | [Tabs](https://element-plus.org/en-US/component/tabs.html) | [Tabs](https://github.com/tusen-ai/naive-ui/tree/main/src/tabs) | [Tabs](https://www.shadcn-vue.com/docs/components/tabs) | [Tabs](https://reka-ui.com/docs/components/tabs) |
| Tree view | [Tree](https://ui.nuxt.com/docs/components/tree) | [Treeview](https://vuetifyjs.com/en/components/treeview/) | [Tree](https://element-plus.org/en-US/component/tree.html) | [Tree](https://github.com/tusen-ai/naive-ui/tree/main/src/tree) | — (see notes) | [Tree](https://reka-ui.com/docs/components/tree) |
| Data table | [Table](https://ui.nuxt.com/docs/components/table) | [Data table](https://vuetifyjs.com/en/components/data-tables/basics/) | [Table](https://element-plus.org/en-US/component/table.html) | [Data Table](https://github.com/tusen-ai/naive-ui/tree/main/src/data-table) | [Data Table](https://www.shadcn-vue.com/docs/components/data-table) | — |
| Date picker | [InputDate](https://ui.nuxt.com/docs/components/input-date) | [Date picker](https://vuetifyjs.com/en/components/date-pickers/) | [DatePicker](https://element-plus.org/en-US/component/date-picker.html) | [Date Picker](https://github.com/tusen-ai/naive-ui/tree/main/src/date-picker) | [Date Picker](https://www.shadcn-vue.com/docs/components/date-picker) | [Date Picker](https://reka-ui.com/docs/components/date-picker) |
| Dialog | [Modal](https://ui.nuxt.com/docs/components/modal) | [Dialog](https://vuetifyjs.com/en/components/dialogs/) | [Dialog](https://element-plus.org/en-US/component/dialog.html) | [Modal](https://github.com/tusen-ai/naive-ui/tree/main/src/modal) | [Dialog](https://www.shadcn-vue.com/docs/components/dialog) | [Dialog](https://reka-ui.com/docs/components/dialog) |
| Toolbar | [DashboardToolbar](https://ui.nuxt.com/docs/components/dashboard-toolbar) | [Toolbar](https://vuetifyjs.com/en/components/toolbars/), [App bar](https://vuetifyjs.com/en/components/app-bars/) | — | — | — | [Toolbar](https://reka-ui.com/docs/components/toolbar) |
| Menu bar (File, Edit, View) | — | — | — | — | [Menubar](https://www.shadcn-vue.com/docs/components/menubar) | [Menubar](https://reka-ui.com/docs/components/menubar) |
| Tag input | [InputTags](https://ui.nuxt.com/docs/components/input-tags) | [Combobox](https://vuetifyjs.com/en/components/combobox/) with chips | [InputTag](https://element-plus.org/en-US/component/input-tag.html) | [Dynamic Tags](https://github.com/tusen-ai/naive-ui/tree/main/src/dynamic-tags) | [Tags Input](https://www.shadcn-vue.com/docs/components/tags-input) | [Tags Input](https://reka-ui.com/docs/components/tags-input) |

*Checked against each library's official documentation on December 7, 2026, and against the released packages again on December 25.*

- **Toolbars mean different things.** Vuetify's Toolbar and App bar are styled bars you place in a layout. Nuxt UI's DashboardToolbar sits under its dashboard navbar, and its separate EditorToolbar belongs to the rich-text Editor. Reka UI's Toolbar is an unstyled container for grouping controls such as buttons, toggle groups or dropdown menus; you supply the appearance.
- **Menu bars are rarer than menus.** Nuxt UI, Element Plus and Naive UI offer navigation menus, and Vuetify offers dropdown menus with an app bar. None of the four documents an application-style menu bar, so shadcn-vue and Reka UI are the direct starting points for that pattern.
- **Data tables vary in assembly.** Nuxt UI's Table and shadcn-vue's Data Table are both built on TanStack Table; shadcn-vue's version is a guide you assemble from its Table component rather than one packaged component. Reka UI has no table primitive.
- **Trees.** Element Plus also ships a virtualized tree (`tree-v2` in its source) alongside Tree. shadcn-vue's only tree is the File Tree in its AI Elements set, which shows the files an AI agent changed.
- **Check maturity labels.** Reka UI's documentation marks its Tree and Date Picker as Alpha. Read the current status before building a core screen on either.

## Nuxt UI: a natural first look for coordinated Vue screens

[Nuxt UI](https://ui.nuxt.com/) gives you more than 125 styled components built on Reka UI and Tailwind CSS. It is free and MIT-licensed, including the parts that used to be sold as Nuxt UI Pro. Follow the [plain Vue guide](https://ui.nuxt.com/docs/getting-started/installation/vue) or the Nuxt guide, not a mix of both.

**Choose it if** your project uses Tailwind CSS and you want navigation, forms and dashboards that already look like one product.

**Look elsewhere if** you don't want Tailwind in your project.

If your app displays Markdown written by users or AI with Comark or MDC, use Nuxt UI **4.12.2 or later**. That version contains the complete fix described in the [release notes](https://ui.nuxt.com/docs/releases/v4.12.2).

## Vuetify: one design system for the whole app

[Vuetify](https://vuetifyjs.com/en/getting-started/installation/) is based on Material Design and includes layout, spacing, typography and a very wide set of components. It was the only library in our test that both connected the error to the field and announced it, without extra work.

**Choose it if** you don't have a designer and want consistent screens without Tailwind.

**Look elsewhere if** your brand needs to look nothing like Material Design. Check that any tutorial you follow covers Vuetify 4, because older ones use different styles and setup.

Deciding between Vuetify, PrimeVue and Nuxt UI? We [built the same data table in all three](/blog/vuetify-vs-primevue-vs-nuxt-ui/).

## Element Plus: forms and tables for internal tools

[Element Plus](https://element-plus.org/en-US/) has a compact, neutral look that suits admin panels. With on-demand imports it was the smallest of the four libraries that come fully styled as a package.

**Choose it if** most of your screens are forms, filters and tables that staff use every day.

**Look elsewhere if** you want a distinctive public-facing design. It is also not a simple upgrade from Element UI, the older library for Vue 2.

## Naive UI: themes written in TypeScript

[Naive UI](https://github.com/tusen-ai/naive-ui) has more than 90 components and needs no CSS import. You change its look with a typed theme object, so your editor can suggest and check the names.

**Choose it if** your team prefers settings in code to stylesheets, and your users don't depend on assistive technology.

**Look elsewhere if** you have accessibility requirements. It needed the most work in our form test.

## shadcn-vue: component files you own

[shadcn-vue](https://www.shadcn-vue.com/docs/introduction) copies components into your project, so you can change anything. Our form needed 42 files and about 1,000 lines, all of which are now ours to maintain.

**Choose it if** you want a good starting design and expect to change it.

**Look elsewhere if** you want updates to arrive with a package upgrade. Here you compare and merge changes yourself.

## Reka UI: behavior without a design

[Reka UI](https://reka-ui.com/docs/overview/introduction) handles focus, keyboard use and accessibility roles, and leaves the appearance to you. Nuxt UI and shadcn-vue are both built on it. It used to be called Radix Vue.

**Choose it if** you already have a design system, or your controls need to look unlike anything off the shelf.

**Look elsewhere if** nobody on your team wants to design hover, focus, error and disabled states.

If you like Reka UI but want a starting theme, look at [HareUI](/ui-libraries/99dbfb95-4a03-4536-995c-fdabdfedff3c/), which gives it a HeroUI-style appearance. Our [headless UI library comparison](/blog/best-headless-ui-libraries/) tests a search field in Reka UI and seven other unstyled options.

## What about PrimeVue and Quasar?

Both are popular, and we did not include them in this test.

**[PrimeVue](https://primevue.dev/)** has a wide set of data components, including a dedicated tree table. Since version 5 it is no longer MIT-licensed: it is free for individuals and small organizations that qualify, and paid for everyone else. Read our [PrimeVue license comparison](/blog/vuetify-vs-primevue-vs-nuxt-ui/#what-changed-in-primevue-5) before you choose it.

**[Quasar](https://quasar.dev/)** is a full framework, not only a component library. Consider it if you want a website, mobile app and desktop app from one Vue codebase.

## For Nuxt SSR, check identity before styling

If your server renders the page first, each field and tab needs the same ID on the server and in the browser. When they differ, labels can point to the wrong element.

With current versions this usually works without extra setup. On October 31, 2026, we tested two groups of Reka UI tabs in Nuxt 4.6.3 with Vue 3.5.44 and Reka UI 2.11.0. The IDs matched in development and production, and each group responded to the keyboard separately.

Prerendered Nuxt pages can still get mismatched IDs. Reka UI's [server rendering guide](https://reka-ui.com/docs/guides/server-side-rendering) shows the fix, which is to pass Nuxt's `useId` to `ConfigProvider`. We did not test prerendered pages or dialogs. If you use either, load the page, check the browser console for hydration warnings, and try the form with a keyboard.

## How to choose between your last two

1. **Pick your hardest screen,** such as a long form with errors or a table with filters. Homepage demos won't show you the problems.
2. **Build it in both libraries.** Use a long name, a missing value and an error from your server.
3. **Try it without a mouse.** Open the dialog, trigger the error, close it, and check where the focus goes.
4. **Count your workarounds.** The library that needs fewer of them will be easier to live with.

To compare how they look first, [browse the UI library collection](/ui-libraries/) and save what you want to keep in the [reference brief builder](/tools/reference-brief/). A screenshot shows the style, but it does not prove that a library passes these checks.

If an AI agent will write the code, our [guide to design references for coding agents](/blog/design-references-ai-coding-agents/) explains what to give it. Using another framework? We ran the same kind of test for [React](/blog/best-react-ui-libraries/), [Svelte](/blog/best-svelte-ui-libraries/) and [Angular UI libraries](/blog/best-angular-ui-libraries/).

## Questions

### Is Nuxt UI only for Nuxt?

No. It has an official setup for plain Vue with Vite, and we used that setup in this test.

### Which Vue UI library is the smallest?

Reka UI added the least JavaScript in our test, 36.7 kB for a dialog, a text field and a select menu. You write all the styles yourself. shadcn-vue, which gives you starting styles to edit, added 54.1 kB. Among the four libraries that come fully styled as a package, Element Plus was the smallest at 78.2 kB.

### Which Vue UI library is the most accessible?

We can only answer for this form. Vuetify and Nuxt UI connected the error message to the field without extra work, and Vuetify also announced it and had the strongest contrast. A full answer needs your own screens and people who use screen readers.
