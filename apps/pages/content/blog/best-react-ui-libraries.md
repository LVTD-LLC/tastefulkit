---
title: "8 Best React UI Libraries in 2026, Tested on One Form"
description: "We built the same form in shadcn/ui, Mantine, MUI, Ant Design, Chakra, HeroUI, Radix Themes and React Aria, then compared size, errors and keyboard use."
author: TastefulKit
date: 2026-10-13
updated: 2026-12-29
draft: false
roundup_items:
  - name: "Mantine"
    path: /ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/
  - name: "shadcn/ui"
    path: /ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/
  - name: "Material UI"
    path: /ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/
  - name: "Ant Design"
    path: /ui-libraries/bd3cb8a6-e9e4-4461-9230-7b3967f62903/
  - name: "React Aria"
    path: /ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/
  - name: "HeroUI"
    path: /ui-libraries/3c8338bc-135f-43da-bb42-816c45c1c2c2/
  - name: "Chakra UI"
    path: /ui-libraries/4693dc1d-550f-47ad-9e5f-c99e11ea59c9/
  - name: "Radix Themes"
    path: /ui-libraries/c819894c-ece5-4ca6-91b5-0e861027f18b/
---

The best React UI library depends on how much of the design and code you want to look after yourself:

- **You want finished components from a package:** [Mantine](/ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/).
- **You want a good starting design you can edit:** [shadcn/ui](/ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/).
- **You want Material Design:** [Material UI](/ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/).
- **You are building an admin tool full of tables and forms:** [Ant Design](/ui-libraries/bd3cb8a6-e9e4-4461-9230-7b3967f62903/).
- **You have your own design and only need the behavior:** [React Aria](/ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/).
- **You want finished components and use Tailwind CSS:** [HeroUI](/ui-libraries/3c8338bc-135f-43da-bb42-816c45c1c2c2/).
- **You like setting styles through component props:** [Chakra UI](/ui-libraries/4693dc1d-550f-47ad-9e5f-c99e11ea59c9/).
- **You want one neat look for a small app:** [Radix Themes](/ui-libraries/c819894c-ece5-4ca6-91b5-0e861027f18b/).

To see how they differ in practice, we built the same screen eight times on **December 29, 2026**: a button that opens an "Edit customer" dialog with an email field, a plan menu, and Cancel and Save buttons. We measured each production build, then used the form with a keyboard in Chromium and saved an invalid email to see what happened.

**Check your React version first.** Mantine 9 and HeroUI 3 require React 19. The other six also work with React 18.

## What the same form costs in each library

| Library | JavaScript | CSS |
| --- | --- | --- |
| [Radix Themes](/ui-libraries/c819894c-ece5-4ca6-91b5-0e861027f18b/) | 49.1 kB | 82.0 kB |
| [Mantine](/ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/) | 54.9 kB | 39.7 kB |
| [React Aria](/ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/) | 58.9 kB | 2.3 kB |
| [shadcn/ui](/ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/) | 62.9 kB | 8.5 kB |
| [Material UI](/ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/) | 64.8 kB | In the JS |
| [HeroUI](/ui-libraries/3c8338bc-135f-43da-bb42-816c45c1c2c2/) | 81.9 kB | 43.6 kB |
| [Chakra UI](/ui-libraries/4693dc1d-550f-47ad-9e5f-c99e11ea59c9/) | 104.9 kB | In the JS |
| [Ant Design](/ui-libraries/bd3cb8a6-e9e4-4461-9230-7b3967f62903/) | 140.2 kB | In the JS |

*Gzipped sizes reported by Vite 8.4.6 with React 19.3.1. JavaScript is what each library added to the same page without it (68.7 kB). CSS is the total. "In the JS" means the library creates its CSS with JavaScript, so it is already counted. React Aria has only a few basic Tailwind styles, so a finished design needs more CSS. Versions: Radix Themes 3.3.0, Mantine 9.9.2, React Aria Components 1.23.0, shadcn/ui 4.24.1 on Base UI, Material UI 9.6.0, HeroUI 3.2.9, Chakra UI 3.38.0 and Ant Design 6.7.5. Font files are not included: shadcn/ui's setup adds the Geist font.*

**This is the cost of a first form, not a whole app.** Components in a library share code, so later screens usually add less than the first.

### Four of them can be made smaller

These changes are all documented, and in our test the dialog looked exactly the same afterwards:

| Library | Loaded only | Saved |
| --- | --- | --- |
| HeroUI | CSS we used | 33.2 kB |
| Mantine | CSS we used | 29.2 kB |
| Radix Themes | 4 color files | 24.6 kB |
| Chakra UI | 5 components | 18.3 kB |

The guides are here: [HeroUI](https://heroui.com/en/docs/react/releases/v3-0-0#selective-imports), [Mantine](https://mantine.dev/styles/css-files-list/), [Radix Themes](https://www.radix-ui.com/themes/docs/theme/color) and [Chakra UI](https://chakra-ui.com/guides/component-bundle-optimization). You then have to keep the list up to date: a CSS file for each new component in HeroUI and Mantine, a color file in Radix Themes, and a component style in Chakra UI.

Chakra's guide needs one correction. When we copied its example, the dialog lost its colors and layout, because the example leaves out the theme's basic values. This version worked:

```tsx
import { createSystem, defaultBaseConfig } from "@chakra-ui/react"
import {
  animationStyles, breakpoints, globalCss, keyframes, layerStyles,
  semanticTokens, textStyles, tokens,
  buttonRecipe, inputRecipe,
  dialogSlotRecipe, fieldSlotRecipe, selectSlotRecipe,
} from "@chakra-ui/react/theme"

const system = createSystem(defaultBaseConfig, {
  preflight: true,
  globalCss,
  theme: {
    animationStyles, breakpoints, keyframes, layerStyles,
    semanticTokens, textStyles, tokens,
    recipes: { button: buttonRecipe, input: inputRecipe },
    slotRecipes: {
      dialog: dialogSlotRecipe,
      field: fieldSlotRecipe,
      select: selectSlotRecipe,
    },
  },
})
```

## What happened when we saved an invalid email

All eight gave the dialog, the email field and the plan menu a name. All eight closed the dialog with Escape, returned focus to the button that opened it, and let us change the plan with the keyboard. These are the parts we had to add ourselves:

| Library | What you need to add |
| --- | --- |
| Chakra UI | Darker error color |
| Material UI | Error announcement |
| shadcn/ui | Error connection |
| Radix Themes | Error connection, error announcement |
| React Aria | Error announcement, a fix for the blocked Save button |
| Ant Design | Error announcement, darker error color, first focus |
| HeroUI | Error announcement, darker error color, a fix for the blocked Save button |
| Mantine | Error announcement, darker error color, first focus, close button name |

*"Connection" means the field points to its error message. "Announcement" means the message is marked so that a screen reader should read it when it appears. In shadcn/ui and Radix Themes we also set `aria-invalid` on the field ourselves. We checked the HTML and keyboard behavior three times per library, with the same result each time. We did not test with a screen reader.*

You can fix most of this once, in a shared field component. For the wording and placement of the message itself, see [error message design](/blog/error-message-design/).

### HeroUI and React Aria: don't let an old error block Save

In our first version, one invalid email locked the form. We corrected the address and pressed Save, and nothing happened.

HeroUI's fields are built on React Aria. By default, a field marked `isInvalid` [stops the browser from submitting the form](https://react-aria.adobe.com/forms). Our code only checked the email again on submit, so the old error never went away. Either clear the error while the person types, or turn off the blocking:

```tsx
<TextField validationBehavior="aria" isInvalid={!!error}
  value={email} onChange={setEmail}>
  <Label>Email</Label>
  <Input />
  <FieldError><span role="alert">{error}</span></FieldError>
</TextField>
```

We tested both fixes in both libraries, and both worked. The `span` is there because `FieldError` ignored `role="alert"` when we set it directly. In HeroUI, also add `className="text-red-700"` to `FieldError` for the [darker color](#check-the-error-color).

### Mantine and Ant Design: put the first focus in the form

Both opened the dialog with the focus on the close button in the corner, so a keyboard user has to move past it first. In Mantine that button also had no name. This fixed both, along with the error:

```tsx
<Modal opened={open} onClose={close} title="Edit customer"
  closeButtonProps={{ "aria-label": "Close" }}>
  <TextInput data-autofocus label="Email" error={error}
    errorProps={{ role: "alert", c: "red.9" }} />
</Modal>
```

HeroUI, React Aria and Material UI focus the dialog itself. In HeroUI the next stop is the close button, so you may want to change that too.

In Ant Design, add `autoFocus` to the `Input`. For the announcement, pass the message as an element: `message: <span role="alert">Enter a complete email address.</span>`.

### shadcn/ui and Radix Themes: connect the error to its field

shadcn/ui's `FieldError` is already marked as an alert, so it only needs the connection:

```tsx
<Input id="email" aria-invalid={!!error} aria-describedby="email-error" />
{error && <FieldError id="email-error">{error}</FieldError>}
```

Radix Themes has no error component. Use the same attributes with `<Text id="email-error" role="alert" color="red">`.

### Check the error color

On white, the default error text has a contrast of 3.3:1 in Mantine and Ant Design, 3.6:1 in HeroUI and 3.8:1 in Chakra UI. Accessibility guidelines ask for at least 4.5:1 for text this size. These colors passed. In Ant Design, set yours as the `colorError` theme token:

| Library | Color | Contrast |
| --- | --- | --- |
| Mantine | `red.9` | 5.5:1 |
| Ant Design | `#cf1322` | 5.6:1 |
| HeroUI | `text-red-700` | 6.4:1 |
| Chakra UI | `red.700` | 8.4:1 |

## Which library has the component you need?

| You need | Ready-made in |
| --- | --- |
| Date picker | [Mantine](https://mantine.dev/dates/date-picker-input/), [MUI X](https://mui.com/x/react-date-pickers/), [Ant Design](https://ant.design/components/date-picker/), [Chakra UI](https://chakra-ui.com/docs/components/date-picker), [HeroUI](https://heroui.com/en/docs/react/components/date-picker), [React Aria](https://react-aria.adobe.com/DatePicker). shadcn/ui has a [recipe](https://ui.shadcn.com/docs/components/base/date-picker) |
| Searchable menu (combobox) | [Mantine](https://mantine.dev/core/select/), [Material UI](https://mui.com/material-ui/react-autocomplete/), [Ant Design](https://ant.design/components/select/), [Chakra UI](https://chakra-ui.com/docs/components/combobox), [HeroUI](https://heroui.com/en/docs/react/components/combo-box), [React Aria](https://react-aria.adobe.com/ComboBox), [shadcn/ui](https://ui.shadcn.com/docs/components/base/combobox) |
| Data table with sorting | [Ant Design](https://ant.design/components/table/), [MUI X](https://mui.com/x/react-data-grid/). [HeroUI](https://heroui.com/en/docs/react/components/table) and [React Aria](https://react-aria.adobe.com/Table) have sortable headers, but you sort the rows. shadcn/ui has a [guide](https://ui.shadcn.com/docs/components/base/data-table) using TanStack Table |
| Tree view | [Mantine](https://mantine.dev/core/tree/), [MUI X](https://mui.com/x/react-tree-view/), [Ant Design](https://ant.design/components/tree/), [Chakra UI](https://chakra-ui.com/docs/components/tree-view), [React Aria](https://react-aria.adobe.com/Tree) |
| Toast messages | [Mantine](https://mantine.dev/x/notifications/), [Material UI](https://mui.com/material-ui/react-snackbar/), [Ant Design](https://ant.design/components/message/), [Chakra UI](https://chakra-ui.com/docs/components/toast), [HeroUI](https://heroui.com/en/docs/react/components/toast), [shadcn/ui](https://ui.shadcn.com/docs/components/base/toast). React Aria's [toast](https://react-aria.adobe.com/Toast) is still marked unstable |

*Checked against the released packages and official documentation on December 29, 2026. Radix Themes has none of these five. MUI X, Mantine's date pickers and Mantine's notifications are separate packages.*

## Mantine: a finished set you don't maintain

[Mantine](https://mantine.dev/) is a normal npm package with a wide range of components, plus separate packages for dates, notifications, charts and forms. An upgrade updates all of them at once.

**Choose it if** you are building a product with many kinds of forms and settings, and you are happy with its look or small changes to it.

**Look elsewhere if** your app isn't on React 19.2 yet, because Mantine 9 requires it. It also needed the most fixes in our form, although each one was a single property.

## shadcn/ui: component files you own

[shadcn/ui](https://ui.shadcn.com/docs) copies styled components into your project, where you can change anything. The behavior comes from a package you update normally. New projects use Base UI for that, and you can choose Radix or React Aria instead.

**Choose it if** you expect to change the design, or a coding agent will write much of the interface and needs files it can read.

**Look elsewhere if** you want design updates to arrive with a package upgrade. Our form needed seven component files and about 710 lines, all of which are now ours to maintain. We compare other options in our [shadcn/ui alternatives guide](/blog/shadcn-alternatives/).

## Material UI: Material Design with a wide range of components

[Material UI](https://mui.com/material-ui/getting-started/) follows Google's Material Design. It works with React 17, 18 and 19. Our form needed only one fix, the error announcement.

**Choose it if** Material Design suits your product.

**Look elsewhere if** you would spend your time hiding the Material look. Also check the price of what you need: the date pickers, data grid and tree view are in MUI X, where some features need a [paid license](https://mui.com/x/introduction/licensing/). If you already use it and want to leave, start with our [Material UI alternatives](/blog/material-ui-alternatives/).

## Ant Design: tables and forms for admin tools

[Ant Design](https://ant.design/) includes sorting tables, trees, date pickers and a form component that handles validation. That component kept the values and the error for us. In the other seven we wrote that part ourselves, although some of them offer validation tools too.

**Choose it if** most of your screens are tables, filters and long forms that staff use every day.

**Look elsewhere if** the first load has to be small. It added the most JavaScript in our test, 140.2 kB.

## React Aria: behavior for your own design

[React Aria](https://react-aria.adobe.com/) comes from Adobe. It handles keyboard use, focus, dates and languages, and leaves the appearance to you.

**Choose it if** you already have a design system, or you need date fields that work in many languages and calendars.

**Look elsewhere if** nobody on your team wants to design hover, focus, error and disabled states. [Radix Primitives](/ui-libraries/2660004d-908a-4a59-bc17-05b591d2704f/) and Base UI are the other common choices for this. We tested those two in our [Radix vs Base UI comparison](/blog/radix-vs-base-ui/), and our [headless UI library guide](/blog/best-headless-ui-libraries/) tests a search field in eight unstyled libraries.

## HeroUI: finished components on Tailwind

[HeroUI](https://heroui.com/en/docs/react/getting-started) puts a finished design on top of React Aria. It was called NextUI before.

**Choose it if** you use Tailwind and want components that look complete on the first day.

**Look elsewhere if** you are on React 18 or Tailwind 3. HeroUI 3 requires React 19 and Tailwind 4. Many older tutorials are written for NextUI or HeroUI 2, so check the version before you copy code.

## Chakra UI: styling through props

[Chakra UI](https://chakra-ui.com/docs/get-started/installation) lets you write spacing, color and layout as component properties, such as `mt="4"`. Its form needed only one fix, the error color.

**Choose it if** your team likes that way of styling and wants a wide set of components.

**Look elsewhere if** you want your styles in plain CSS files. Chakra creates them in the browser with Emotion, which is part of the reason for its 104.9 kB.

## Radix Themes: one look for a small app

[Radix Themes](https://www.radix-ui.com/themes/docs/overview/getting-started) gives you a set of styled components with a few settings for color, corners and size. It is not the same product as Radix Primitives, which has no styles.

**Choose it if** your app is small and you like the look as it is.

**Look elsewhere if** you expect the app to grow. It has no date picker, searchable menu, tree or toast. Its last release was in January 2026, and the public repository had no commits after April 11 when we checked.

## How to choose between your last two

1. **Pick your hardest screen,** such as a long form with errors or a table with filters. Homepage demos won't show you the problems.
2. **Build it in both libraries.** Use a long name, a missing value and an error from your server.
3. **Try it without a mouse.** Trigger the error, correct it and save again. Then close the dialog and check where the focus goes.
4. **Count your workarounds.** The library that needs fewer of them will be easier to live with.

To compare how they look first, [browse the UI library collection](/ui-libraries/) and save what you want to keep in the [reference brief builder](/tools/reference-brief/). A screenshot shows the style, but it does not prove that a library passes these checks.

If an AI agent will write the code, our [guide to design references for coding agents](/blog/design-references-ai-coding-agents/) explains what to give it. Using another framework? We ran a similar test for [Vue](/blog/best-vue-ui-libraries/), [Svelte](/blog/best-svelte-ui-libraries/) and [Angular UI libraries](/blog/best-angular-ui-libraries/).

## Questions

### Which React UI library is the smallest?

In our test, Radix Themes added the least JavaScript (49.1 kB) but the most CSS. Counting both, React Aria was the smallest at 61.2 kB, before you add your own design. Among the finished designs, Material UI came to 64.8 kB, and Mantine to 65.4 kB once we imported only the CSS we used.

### Mantine or shadcn/ui?

Choose Mantine if you want updates to arrive through npm. Choose shadcn/ui if you want to edit the components themselves. In our form the JavaScript was close: 54.9 kB for Mantine and 62.9 kB for shadcn/ui. We also built the same data table in both and in Material UI: see [Mantine vs shadcn/ui vs MUI](/blog/mantine-vs-shadcn-vs-mui/).

### Which React UI library is the most accessible?

We can only answer for this form. Material UI, Chakra UI and shadcn/ui each needed one fix. A full answer needs your own screens and people who use screen readers.

### Can I use two of them together?

You can, but use one for the common controls such as buttons, fields and dialogs. Add a second only for something the first doesn't have, such as a data grid. Then check that a menu from one still works inside a dialog from the other.
