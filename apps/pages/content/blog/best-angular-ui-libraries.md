---
title: "6 Best Angular UI Libraries in 2026, Tested on One Form"
description: "We built the same form in Angular Material, Taiga UI, spartan, Zard UI, NG-ZORRO and Angular Primitives, then compared size, errors and keyboard use."
author: "TastefulKit"
date: 2026-12-09
updated: 2026-12-28
draft: false
roundup_items:
  - name: "Angular Material"
    path: /ui-libraries/2fc52a1d-3c1e-44f7-8c98-c6aa45768c41/
  - name: "spartan"
    path: /ui-libraries/5370db47-f2c4-42a4-8d1d-a0775c156b0a/
  - name: "Zard UI"
    path: /ui-libraries/9653e884-cee2-44d3-ba16-57c9ca7763ad/
  - name: "Taiga UI"
    path: /ui-libraries/421ac84a-6629-4774-a01d-2f85ef920115/
  - name: "NG-ZORRO"
    path: /ui-libraries/18b70481-ef49-4a7e-9c92-4a35bc1e1007/
  - name: "Angular Primitives"
    path: /ui-libraries/031fc13b-6c95-4498-99a3-a7f44ee49185/
---

The best Angular UI library depends on how much of the design you want to make yourself:

- **You want a complete set of components that keeps up with Angular:** [Angular Material](/ui-libraries/2fc52a1d-3c1e-44f7-8c98-c6aa45768c41/).
- **You want a complete set that doesn't look like Google:** [Taiga UI](/ui-libraries/421ac84a-6629-4774-a01d-2f85ef920115/).
- **You want shadcn-style components you can edit:** [spartan](/ui-libraries/5370db47-f2c4-42a4-8d1d-a0775c156b0a/). [Zard UI](/ui-libraries/9653e884-cee2-44d3-ba16-57c9ca7763ad/) is lighter, but you maintain more of the code.
- **You already use Ant Design:** [NG-ZORRO](/ui-libraries/18b70481-ef49-4a7e-9c92-4a35bc1e1007/). Plan time for its accessibility gaps.
- **You have your own design and only need the behavior:** [Angular Primitives](/ui-libraries/031fc13b-6c95-4498-99a3-a7f44ee49185/).

To see how they differ in practice, we built the same screen six times on **December 28, 2026**: a button that opens an "Edit customer" dialog with an email field, a plan menu, and Cancel and Save buttons. We measured each production build, then used the form with a keyboard in Chromium and saved an invalid email to see what happened.

## What the same form costs in each library

| Library | JavaScript | CSS file |
| --- | --- | --- |
| [Zard UI](/ui-libraries/9653e884-cee2-44d3-ba16-57c9ca7763ad/) | 48.7 kB | 8.6 kB |
| [spartan](/ui-libraries/5370db47-f2c4-42a4-8d1d-a0775c156b0a/) | 65.6 kB | 8.0 kB |
| [Angular Primitives](/ui-libraries/031fc13b-6c95-4498-99a3-a7f44ee49185/) | 67.2 kB | 2.3 kB |
| [Angular Material](/ui-libraries/2fc52a1d-3c1e-44f7-8c98-c6aa45768c41/) | 71.3 kB | 1.5 kB |
| [Taiga UI](/ui-libraries/421ac84a-6629-4774-a01d-2f85ef920115/) | 88.2 kB | 6.3 kB |
| [NG-ZORRO](/ui-libraries/18b70481-ef49-4a7e-9c92-4a35bc1e1007/) | 139.6 kB | 68.2 kB |

*Gzipped sizes with Angular 22.3.4. JavaScript is what each library added to a plain version of the same form without a dialog (55.7 kB). It includes some styles, because Angular puts component styles in the JavaScript file. Angular Primitives has only a few basic Tailwind styles, so a finished design needs more CSS.*

**This is the cost of a first form, not a whole app.** Components in a library share code, so later screens usually add less than the first.

**All six worked without Zone.js,** the older change-tracking library that new Angular projects no longer include.

## What happened when we saved an invalid email

These are the parts we had to add or fix ourselves:

| Library | What you need to add |
| --- | --- |
| Angular Material | Nothing in this test |
| Taiga UI | Nothing in this test |
| spartan | A safe Cancel button |
| Angular Primitives | A safe Cancel button, error styling, error announcement |
| Zard UI | A name for the plan menu, a link from field to error |
| NG-ZORRO | Dialog name, code to show the error on save, a link from field to error, darker error color. Its menu has a problem we couldn't fix |

*A "link from field to error" lets screen readers read the message together with the field. "Announcement" means the message is marked so that a screen reader should read it when it appears. We checked the HTML and keyboard behavior three times per library. We did not test with a screen reader.*

With those fixes in place, all six closed with Escape, returned focus to the button that opened the dialog, and let us change the plan with the keyboard. All six also closed when we clicked outside the dialog, so turn that off if people could lose a long entry.

### spartan and Angular Primitives: stop Enter from pressing Cancel

In our first version of both, pressing Enter in the email field closed the dialog. Nothing was saved and no error appeared.

We had copied the Cancel button from each library's dialog example, which doesn't set a `type`. That is fine in their examples, which have no form. Inside a form, the browser treats it as a submit button, and Enter activates the first one it finds. Here, that was Cancel. Set the type yourself:

```html
<!-- spartan -->
<button type="button" hlmBtn variant="outline" hlmDialogClose>Cancel</button>

<!-- Angular Primitives -->
<button type="button" ngpButton (click)="close()">Cancel</button>
```

Angular Material sets the type for you when you use `matDialogClose`. The Zard UI and Taiga UI examples already include it.

Angular Primitives also leaves the error message unstyled and doesn't mark it to be announced. Add your own color and `role="alert"`:

```html
<p ngpError ngpErrorValidator="email" role="alert" class="text-sm text-red-700">
  Enter a complete email address.
</p>
```

### Zard UI: name the menu and link the error

A label next to `z-select` appears on screen but doesn't name the menu. To assistive technology such as screen readers, the button inside is called "Team", its current value, with no mention of "Plan". The component file is in your project, so you can fix it there. In `select.component.ts`, add the `zAriaLabel` line and replace the existing `triggerAriaLabel` with this version:

```ts
readonly zAriaLabel = input('');

protected readonly triggerAriaLabel = computed(() =>
  [this.zAriaLabel(), this.selectedLabels().join(', ') || this.zPlaceholder()]
    .filter(Boolean)
    .join(', '),
);
```

Then use `<z-select id="plan" zAriaLabel="Plan">`, which gives the name "Plan, Team".

For the error, give `z-field-error` an `id`, and point the input's `aria-describedby` to it while the error is showing.

### NG-ZORRO: show the error, name the dialog, and check the menu

**The error didn't appear at first.** Calling `markAllAsTouched()` on save was enough in the other libraries, but NG-ZORRO showed nothing. Mark the field as changed and check it again:

```ts
this.email.markAsDirty();
this.email.updateValueAndValidity({ onlySelf: true });
```

**The dialog has no name.** `nzTitle` appears on screen but isn't connected to the dialog, so a screen reader can't tell people what opened. We found no setting for it in version 22.2.1. This worked:

```html
<nz-modal #modal nzTitle="Edit customer" (nzAfterOpen)="nameDialog(modal)">
```

```ts
nameDialog(modal: NzModalComponent) {
  modal.getElement()
    ?.closest('[role=dialog]')
    ?.setAttribute('aria-label', 'Edit customer');
}
```

**The error needs a link and a darker color.** Set `aria-invalid` and `aria-describedby` on the field yourself. The default error text has a contrast of only 3.3:1 on white. Accessibility guidelines ask for at least 4.5:1 for text this size.

**The plan menu is harder to fix.** `nz-select` works with the arrow keys, but its HTML never says that it is a menu, whether it is open, or which option is active. If your product has to meet accessibility rules, test this component with a screen reader before you choose NG-ZORRO.

## Two setup problems to know about

**NG-ZORRO's default styles can stop your production build.** `ng add ng-zorro-antd` adds the styles for every component. That took our small form to 1.24 MB before the files are compressed for download, and new Angular projects stop the build with an error above 1 MB. List only the components you use in `angular.json` instead:

```json
"styles": [
  "node_modules/ng-zorro-antd/style/index.min.css",
  "node_modules/ng-zorro-antd/button/style/index.min.css",
  "node_modules/ng-zorro-antd/form/style/index.min.css",
  "node_modules/ng-zorro-antd/input/style/index.min.css",
  "node_modules/ng-zorro-antd/modal/style/index.min.css",
  "node_modules/ng-zorro-antd/select/style/index.min.css",
  "src/styles.css"
]
```

Our build passed at 868 kB, the compressed CSS fell from 68.2 kB to 20.7 kB, and the form looked identical. You have to add a line each time you use a new component. NG-ZORRO describes this in its [setup guide](https://ng.ant.design/docs/getting-started/en).

**Angular Material and Taiga UI load fonts from Google.** With the default setup, our Material form requested Roboto and our Taiga form requested Manrope from `fonts.gstatic.com`. If your privacy rules don't allow that, remove the font links from `index.html` for Material, or `taiga-ui-fonts.css` from `angular.json` for Taiga UI, and host a font yourself. Both stopped the requests in our test.

## Which Angular versions does each library support?

| Library | Latest | Works with |
| --- | --- | --- |
| Angular Material | 22.3.5 | 22, 23 |
| Taiga UI | 5.38.0 | 19 or later |
| spartan | 1.11.3 | 21, 22 |
| Angular Primitives | 0.132.0 | 21, 22 |
| NG-ZORRO | 22.2.1 | 22 |
| Zard UI | 1.13.1 | Not stated |

*"Works with" is the Angular versions each package accepts on npm, checked December 28, 2026. Angular 23 was not out yet. Zard UI copies code into your project, so its package doesn't state a range.*

**Still on Angular 21?** Use Angular Material 21.2.14 or NG-ZORRO 21.3.3. That Material version also accepts Angular 22, so you can upgrade Angular first and Material later. The current versions of Taiga UI, spartan and Angular Primitives accept Angular 21 as they are. We only ran Zard UI on Angular 22.

A range is what the authors declare, not proof that it works. "19 or later" includes versions that don't exist yet, so try your own app before a major upgrade. Angular's [release schedule](https://angular.dev/reference/releases) shows how long each version is supported.

## Which library has the component you need?

| You need | Ready-made in |
| --- | --- |
| Tabs | All six |
| Date picker | [Material](https://material.angular.dev/components/datepicker/overview), [Taiga](https://taiga-ui.dev/components/input-date), [spartan](https://www.spartan.ng/components/date-picker), [Zard](https://zardui.com/docs/components/date-picker), [NG-ZORRO](https://ng.ant.design/components/date-picker/en), [Primitives](https://angularprimitives.com/primitives/date-picker) (unstyled) |
| Searchable menu | [Material](https://material.angular.dev/components/autocomplete/overview), [Taiga](https://taiga-ui.dev/components/combo-box), [spartan](https://www.spartan.ng/components/combobox), [Zard](https://zardui.com/docs/components/combobox), [NG-ZORRO](https://ng.ant.design/components/select/en), [Primitives](https://angularprimitives.com/primitives/combobox) (unstyled) |
| Data table with sorting | [Material](https://material.angular.dev/components/table/overview), [Taiga](https://taiga-ui.dev/components/table) (extra package), [NG-ZORRO](https://ng.ant.design/components/table/en). [spartan](https://www.spartan.ng/components/data-table) and [Zard](https://zardui.com/docs/components/data-table) have guides using TanStack Table |
| Tree view | [Material](https://material.angular.dev/components/tree/overview), [Taiga](https://taiga-ui.dev/components/tree), [NG-ZORRO](https://ng.ant.design/components/tree/en) |
| Toast messages | [Material](https://material.angular.dev/components/snack-bar/overview), [Taiga](https://taiga-ui.dev/components/toast), [spartan](https://www.spartan.ng/components/sonner), [Zard](https://zardui.com/docs/components/toast), [NG-ZORRO](https://ng.ant.design/components/message/en), [Primitives](https://angularprimitives.com/primitives/toast) (unstyled) |

*Checked against the released packages and official documentation on December 28, 2026.*

## Angular Material: the safe default

[Angular Material](https://material.angular.dev/) is made by the Angular team and released alongside Angular. It covers forms, tables, navigation and dialogs, and needed no fixes in our form test.

**Choose it if** you want broad coverage and upgrades that arrive with the framework.

**Look elsewhere if** your brand needs to look nothing like Google. You can change the colors, fonts and density, but the shapes and motion follow Material Design.

## Taiga UI: a complete set with its own look

[Taiga UI](https://taiga-ui.dev/) has form fields, navigation, tables and layouts, split into packages you add as needed. It was the only other library that needed no fixes.

**Choose it if** you are building a product with many forms and want a finished design that isn't Material. It also accepts the widest range of Angular versions here.

**Look elsewhere if** you want to start small. There is a lot to learn, and it added 88.2 kB for our first form.

## spartan: copied styles, packaged behavior

[spartan](https://www.spartan.ng/documentation/installation) follows shadcn/ui. The styles are copied into your project, while the behavior comes from a package called `@spartan-ng/brain` that you can update. It needs Tailwind CSS 4.

**Choose it if** you want to edit how components look and still get behavior fixes through npm. It linked our error to the field and marked it to be announced without extra work.

**Look elsewhere if** you don't use Tailwind, or want design updates to arrive with a package upgrade. Our form added 52 files and about 1,370 lines to the project.

## Zard UI: all of the code is yours

[Zard UI](https://zardui.com/docs/installation/angular) also follows shadcn/ui, but copies the behavior too. It added the least JavaScript in our test.

**Choose it if** you want full control and are happy to maintain the components.

**Look elsewhere if** nobody on your team will look after them. Our form added 59 files and about 4,520 lines, and you have to bring in later fixes yourself. Install it with `zard-cli`. The older `@ngzard/ui` package on npm is deprecated.

## NG-ZORRO: Ant Design for Angular

[NG-ZORRO](https://ng.ant.design/docs/introduce/en) brings the Ant Design system to Angular, with strong coverage of tables, trees and date pickers.

**Choose it if** your designs already use Ant Design, or you are building an internal tool full of data.

**Look elsewhere if** accessibility or page weight is a firm requirement. It was the largest in our test and needed the most fixes. React examples for `antd` won't work in it.

## Angular Primitives: behavior without a design

[Angular Primitives](https://angularprimitives.com/) handles focus, keyboard use and accessibility roles, and leaves the appearance to you. It linked our error to its field automatically.

**Choose it if** you already have a design system, or your controls need to look unlike anything off the shelf.

**Look elsewhere if** nobody on your team wants to design hover, focus, error and disabled states. It is also still below version 1.0, so read the release notes before each upgrade. Our [headless UI library comparison](/blog/best-headless-ui-libraries/) covers this approach in other frameworks.

## Other Angular libraries to know

We did not run these in the form test.

- **PrimeNG** has one of the largest component sets, but it is no longer MIT licensed. Since version 22, it is free only for individuals, students and small organizations that meet its limits. Our [PrimeNG license guide](/blog/primeng-primereact-primevue-license/) explains who qualifies.
- **[Angular Aria](https://angular.dev/guide/aria/overview)** is the Angular team's own set of unstyled components, such as menus, tabs, trees and comboboxes. Compare it with Angular Primitives.
- **[ng-bootstrap](/ui-libraries/0b8abde9-e197-431a-8bbf-c5838bef4708/)** has Bootstrap 5 components written for Angular. Version 21.0.0 needs Angular 22.
- **[Clarity](/ui-libraries/55c182cd-5cdb-470d-bccb-0133f0bb8a15/)** is made for dense enterprise screens. Version 19 needs Angular 22, and 18.6.0 also accepts Angular 21.1 or later.
- **[AG Grid](/ui-libraries/48648eb7-025e-4515-b744-77054a9d80e7/)** is a data grid, not a full component set. Its Community edition is MIT, and Enterprise features need a paid license.
- **[AgnosUI](/ui-libraries/c3768569-be56-4a9d-b1f5-51b494b12070/)** shares the same components across Angular, React and Svelte.

## How to choose between your last two

1. **Pick your hardest screen,** such as a long form with errors or a table with filters. Homepage demos won't show you the problems.
2. **Build it in both libraries.** Use a long name, a missing value and an error from your server.
3. **Try it without a mouse.** Press Enter in a field, trigger the error, close the dialog, and check where the focus goes.
4. **Count your workarounds.** The library that needs fewer of them will be easier to live with.

To compare how they look first, [browse the UI library collection](/ui-libraries/) and save what you want to keep in the [reference brief builder](/tools/reference-brief/). A screenshot shows the style, but it does not prove that a library passes these checks.

If an AI agent will write the code, our [guide to design references for coding agents](/blog/design-references-ai-coding-agents/) explains what to give it. Using another framework? We ran the same test for [Vue](/blog/best-vue-ui-libraries/) and [Svelte](/blog/best-svelte-ui-libraries/), and we also compare [React UI libraries](/blog/best-react-ui-libraries/).

## Questions

### Is there a shadcn/ui for Angular?

There is no official version. spartan and Zard UI are the two closest, and both use Tailwind CSS 4. With spartan, you own the styles and the behavior comes from a package. With Zard UI, you own both. React examples from shadcn/ui won't work in either.

### Which Angular UI library is the most accessible?

We can only answer for this form. Angular Material and Taiga UI were the only two that needed no fixes. A full answer needs your own screens and people who use screen readers.

### Which one is best for dashboards?

Start with Angular Material, Taiga UI or NG-ZORRO, because all three come with a sortable table and a tree view. For very large tables, look at a dedicated grid such as AG Grid as well.

### Do I need the Angular CDK?

You don't have to choose it separately. All six use this toolkit from the Angular team for things like dialogs and menus, so it ends up in your project either way.
