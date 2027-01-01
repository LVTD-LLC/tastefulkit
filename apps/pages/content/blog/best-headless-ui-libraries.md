---
title: "8 Best Headless UI Libraries in 2026, Tested on One Field"
description: "We built the same city search field in React Aria, Base UI, Headless UI, Ark UI, Reka UI, Bits UI, Kobalte and Radix, then checked what each one saved."
author: "TastefulKit"
date: 2026-10-13
updated: 2026-12-31
draft: false
related:
  - radix-vs-base-ui
  - best-react-ui-libraries
  - shadcn-alternatives
roundup_items:
  - name: "React Aria"
    path: /ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/
  - name: "Base UI"
    path: /ui-libraries/37a259c9-3a89-4a31-b701-ce22b66bcf46/
  - name: "Radix Primitives"
    path: /ui-libraries/2660004d-908a-4a59-bc17-05b591d2704f/
  - name: "Headless UI"
    path: /ui-libraries/11501345-2581-4748-85c8-c826829aea4e/
  - name: "Ark UI"
    path: /ui-libraries/95d5c77f-770e-4ca1-b921-ae8671f4bdcf/
  - name: "Reka UI"
    path: /ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/
  - name: "Bits UI"
    path: /ui-libraries/5f847b54-9916-4849-bb31-435fd0d48b49/
  - name: "Kobalte"
    path: /ui-libraries/da0b52d3-614b-45a9-bf47-34c3078bb159/
---

A headless UI library gives you the behavior of a control, such as keyboard use and focus, and leaves the design to you. Your framework narrows the choice first:

- **React, with search fields, dates or several languages:** [React Aria](/ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/).
- **React, for a design system of your own:** [Base UI](/ui-libraries/37a259c9-3a89-4a31-b701-ce22b66bcf46/).
- **React, already using Radix:** keep [Radix Primitives](/ui-libraries/2660004d-908a-4a59-bc17-05b591d2704f/), and add Base UI for search fields.
- **React, already using Tailwind's Headless UI:** [Headless UI](/ui-libraries/11501345-2581-4748-85c8-c826829aea4e/) is fine to keep, with the fixes below.
- **Vue:** [Reka UI](/ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/).
- **Svelte:** [Bits UI](/ui-libraries/5f847b54-9916-4849-bb31-435fd0d48b49/), with the fixes below.
- **Solid:** [Kobalte](/ui-libraries/da0b52d3-614b-45a9-bf47-34c3078bb159/).
- **Several frameworks in one company:** [Ark UI](/ui-libraries/95d5c77f-770e-4ca1-b921-ae8671f4bdcf/).

To see how they differ, we built the same field eight times on **December 31, 2026**: a "Location" box where you type to search eight cities and pick one. It is usually called a combobox. It is a good test because it mixes typing, a popup list, the keyboard and a saved value. We used each one with a keyboard in Chromium and read what the form would send.

## What the field saved

The field starts with Paris selected. We typed "zzz", which matches nothing, or emptied the field. Then we pressed Tab to leave and saved the form:

| Library | Type "zzz" | Empty it |
| --- | --- | --- |
| [React Aria](/ui-libraries/7010f654-5d70-41bd-8146-67d5199dfc7d/) | Paris | Empty |
| [Base UI](/ui-libraries/37a259c9-3a89-4a31-b701-ce22b66bcf46/) | Paris | Empty |
| [Kobalte](/ui-libraries/da0b52d3-614b-45a9-bf47-34c3078bb159/) | Paris | Empty |
| [Ark UI](/ui-libraries/95d5c77f-770e-4ca1-b921-ae8671f4bdcf/) | Paris | Paris |
| [Reka UI](/ui-libraries/a43737ff-ef27-4c19-bd3d-645f48dfdcb9/) | Paris | Paris |
| [Radix](/ui-libraries/2660004d-908a-4a59-bc17-05b591d2704f/) + cmdk | Paris | Paris |
| [Headless UI](/ui-libraries/11501345-2581-4748-85c8-c826829aea4e/) | Paris | **Berlin** |
| [Bits UI](/ui-libraries/5f847b54-9916-4849-bb31-435fd0d48b49/) | **Mismatch** | **Mismatch** |

*The table shows what was saved, before our fixes and with the same result in three runs. "Mismatch" means the form saved Paris while the field showed "zzz" or nothing. In React Aria and Kobalte we turned on `allowsEmptyCollection`, which keeps the list open when nothing matches. Radix has no combobox, so we used its popover with [cmdk](https://github.com/pacocoursey/cmdk), a search list many Radix projects use. Its search box is separate from the field, so emptying the box doesn't change the choice.*

**Two results can save the wrong data without anyone noticing:**

- **Headless UI picked a city we never chose.** Emptying the field highlights the first item in the list, and Tab then selects it. Our form saved Berlin.
- **Bits UI showed one thing and saved another.** The text in the box is not tied to the choice, so someone can empty the field and still send Paris.

Ark UI and Reka UI put Paris back when you empty the field. That is safe, but an optional field then needs a clear button or the small change below.

## Fixes we tested

After these changes, we ran the same checks three more times, and each problem was gone.

### Headless UI: stop Tab from filling an empty field

```tsx
const leavingEmpty = useRef(false)

<Combobox
  name="location"
  value={city}
  onChange={(value) => { if (!leavingEmpty.current) setCity(value) }}
  onClose={() => setQuery('')}
>
  <ComboboxInput
    onKeyDown={(event) => {
      leavingEmpty.current = event.key === 'Tab' && event.currentTarget.value === ''
    }}
    onBlur={() => { leavingEmpty.current = false }}
    displayValue={(value) => cities.find((c) => c.value === value)?.label ?? ''}
    onChange={(event) => setQuery(event.target.value)}
  />
  <ComboboxOptions anchor="bottom start" modal={false}>
```

`modal={false}` fixes a second problem. While the list was open, the input lost its name in Chromium's accessibility tree, so "Location" was gone just when someone was using the field. This happened with the `Field` and `Label` setup from the documentation.

An empty field is left out of the form data completely, so check that your server accepts that.

### Bits UI: keep the text and the choice together

```svelte
<Combobox.Root
  type="single"
  name="location"
  bind:value
  onValueChange={(id) => (text = labelOf(id))}
  inputValue={text}
  items={cities}
>
  <Combobox.Input
    oninput={(event) => {
      query = text = event.currentTarget.value
      if (text === '') value = ''
    }}
    onblur={() => (text = labelOf(value))}
  />
```

Here `value`, `text` and `query` are `$state` variables, and `labelOf` returns the city name for an ID. Leaving the field now restores the chosen city, and emptying it clears the choice.

### Ark UI: send the ID, not the label

`name` on Ark UI's combobox belongs to the visible text box. Our form sent `Paris`, while the other seven sent the ID, `par`. After we typed "por" and pressed Escape, it would have sent `por`. Leave out `name` and add your own hidden input:

```tsx
<Combobox.Root
  collection={collection}
  value={value}
  onValueChange={(details) => setValue(details.value)}
  onInputValueChange={(details) => {
    filter(details.inputValue)
    if (details.inputValue === '') setValue([])
  }}
>
  <input type="hidden" name="location" value={value[0] ?? ''} />
```

The `setValue([])` line also lets people empty the field.

### Search that ignores accents

People often type "Zurich" for "Zürich". React Aria, Base UI, Ark UI, Reka UI and Kobalte found Zürich when we typed "zur". Headless UI and Bits UI leave the filter to you, and the simple one in their examples didn't find it. Compare plain letters instead:

```ts
const plain = (text: string) =>
  text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

const matches = cities.filter((city) => plain(city.label).includes(plain(query)))
```

This worked in Headless UI and Bits UI. In cmdk, pass it as a filter that returns 1 or 0: `filter={(label, search) => (plain(label).includes(plain(search)) ? 1 : 0)}`. cmdk's own search is loose in another way: "olso" found Oslo, but "zur" found nothing.

### Base UI and Reka UI: Enter can submit the form

When nothing matched and we pressed Enter, both sent the form with Paris still saved. The other six did not. To prevent it, stop Enter while the list is open and nothing is highlighted:

```ts
function keepOpen(event) {
  const input = event.currentTarget
  const open = input.getAttribute('aria-expanded') === 'true'
  if (event.key === 'Enter' && open && !input.getAttribute('aria-activedescendant')) {
    event.preventDefault()
  }
}
```

Use it as `onKeyDown` in Base UI or `@keydown` in Reka UI.

## How much each one adds

| Library | JavaScript added |
| --- | --- |
| Radix popover + cmdk (React) | 34.3 kB |
| Ark UI (React) | 35.4 kB |
| Base UI (React) | 43.6 kB |
| Headless UI (React) | 45.1 kB |
| React Aria (React) | 57.6 kB |
| Reka UI (Vue) | 36.0 kB |
| Bits UI (Svelte) | 37.1 kB |
| Kobalte (Solid) | 53.6 kB |

*Gzipped JavaScript (level 9) added to the same page with a plain text input, built with Vite 8.4.6. Radix with cmdk is a button that opens a separate search box, so it is not a full match for the others. Those pages were 67.7 kB in React, 24.9 kB in Vue, 14.2 kB in Svelte and 13.8 kB in Solid. Versions: Radix Popover 1.5.1, cmdk 1.1.1, Ark UI 5.40.3, Base UI 1.10.0, Headless UI 2.2.10, React Aria Components 1.23.0, Reka UI 2.13.2, Bits UI 2.24.5 and Kobalte 2.2.0.*

Compare sizes only within one framework. This is also the cost of a first component: later ones share code and usually add less.

## Which library has the part you need?

| You need | Included in |
| --- | --- |
| Search field (combobox) | All except Radix |
| Date picker | React Aria, Ark UI, Reka UI, Bits UI, Kobalte |
| Number field | React Aria, Base UI, Ark UI, Reka UI, Kobalte |
| Toast messages | Radix, React Aria, Base UI, Ark UI, Reka UI, Kobalte |
| Tree view | React Aria, Ark UI, Reka UI |
| Slider | All except Headless UI |

*Checked in the published packages on December 31, 2026.*

## React Aria: the safest choice for difficult fields

[React Aria](https://react-aria.adobe.com/) comes from Adobe. With one setting on, we found nothing to fix. Only Kobalte did as well. Accents matched, unknown text went back to Paris, an empty field stayed empty and Enter didn't send the form by accident. It also updates a hidden message with the number of results, which is meant for screen readers.

**Choose it if** your product has search fields, dates, numbers or more than one language.

**Look elsewhere if** size matters most. It added the most JavaScript of the five React setups.

**Turn on `allowsEmptyCollection`** and add your own "No matches" text with `renderEmptyState`. Without the setting, the list closes when nothing matches, and Enter then sent our form with Paris still saved.

**Watch the date value.** A date picker can show only a day and still send a time. In [our earlier test](https://github.com/LVTD-LLC/tastefulkit/tree/main/docs/examples/headless-date-contract), two React Aria fields both showed `11/5/2026`. One sent `2026-11-05`, and the other sent `2026-11-05T09:30:00-08:00[America/Los_Angeles]`, because it started with an appointment time. Check what your form sends, not only what it shows.

## Base UI: for your own React design system

[Base UI](https://base-ui.com/react/overview/quick-start) gives you small parts to wrap in your own components. New shadcn/ui projects use it by default. Its combobox handled accents, unknown text and an empty field correctly, and it added 14 kB less than React Aria.

**Choose it if** you are starting a React component library and will write the styles yourself.

**Look elsewhere if** you need a date picker, because it doesn't have one.

## Radix Primitives: good, but without a combobox

[Radix Primitives](https://www.radix-ui.com/primitives/docs/overview/introduction) covers dialogs, menus, tabs and more. It has a [Select](https://www.radix-ui.com/primitives/docs/components/select), where typing jumps to an item, but no field that filters a list.

Popover plus cmdk works, with two limits in our test. The first match looked highlighted, but it was not marked as active for screen readers until an arrow key moved to another item. With a single match, it never was. The list also opened on Berlin instead of the chosen city, until we set cmdk's `defaultValue`.

The simpler route is Base UI's combobox next to your Radix components. shadcn/ui does the same: even its [Radix version](https://ui.shadcn.com/docs/components/radix/combobox) of the combobox is built on Base UI.

**Choose it if** your project already uses it. **For a new project,** read [Radix vs Base UI](/blog/radix-vs-base-ui/) first.

## Headless UI: fewer components, and slower to change

[Headless UI](https://headlessui.com/) is made by the Tailwind CSS team. It has the fewest components here, with no date picker, toast, slider or number field.

**Choose it if** you already use it, or a few menus, dialogs and tabs are all you need.

**Look elsewhere if** you use Vue. The Vue package was last released in September 2024, and it is still on version 1. The React package had its last release in April 2026.

## Ark UI: one library for several frameworks

[Ark UI](https://ark-ui.com/) has packages for React, Vue, Svelte and Solid, with the same component names in each. It also has parts that are hard to find elsewhere, such as a signature pad, an image cropper and a product tour. We tested only the React package.

**Choose it if** one team looks after interfaces in more than one framework.

**Look elsewhere if** you have a single app. Then the library made for your framework usually has more examples to follow.

## Reka UI: the default for Vue

[Reka UI](https://reka-ui.com/) used to be called Radix Vue. It covers a lot, including dates, colors and a tree. In our test, the search ignored accents without any setup.

**Choose it if** you use Vue and want your own design.

**Look elsewhere if** you want finished styles. Our [Vue UI library guide](/blog/best-vue-ui-libraries/) covers those.

**To let people empty the field,** keep the value in your own `city` ref and set it to `null` when the text becomes empty:

```vue
<ComboboxRoot v-model="city" name="location">
  <ComboboxInput @update:model-value="(text) => { if (text === '') city = null }" />
```

## Bits UI: the default for Svelte

[Bits UI](https://bits-ui.com/docs/introduction) is what shadcn-svelte is built on. It needs Svelte 5.33 or later. It has a good set of date components, but no toast, number field or tree.

**Choose it if** you use Svelte and will keep each control in one wrapper of your own. That is the right place for the combobox fix above.

**Look elsewhere if** you want finished styles. See our [Svelte UI library guide](/blog/best-svelte-ui-libraries/).

## Kobalte: for Solid

[Kobalte](https://kobalte.dev/docs/core/overview/introduction) matched React Aria in the checks above, but only with `allowsEmptyCollection` on. Without it, the field still showed "zzz" after we left, and the form sent an empty location. With it, the list stays open but blank, so write your own "No matches" message.

**Choose it if** you use Solid 2, which the current version requires.

**Look elsewhere if** you are still on Solid 1. The older 0.13 versions of Kobalte support it.

## Test your own field before you decide

Build one search field with your real data, then try this:

1. **Type a word with an accent,** without the accent.
2. **Type something that isn't in the list** and press Tab. Compare the text on screen with the value your server receives.
3. **Empty the field** and press Tab. Is it really empty?
4. **Press Enter with no match.** The form should not be sent by surprise.
5. **Open the list with a screen reader on.** You should hear the name of the field and the number of results.

If a coding agent writes the component, paste these five checks into its task. To agree on how it should look first, [browse the UI library collection](/ui-libraries/) and collect examples in the [reference brief builder](/tools/reference-brief/).

## Questions

### Is a headless library better than a styled one?

Only if you have a design to build. You will write the styles for every state: hover, focus, error, disabled and empty. If you don't want that work, start with a finished set from our [React UI library guide](/blog/best-react-ui-libraries/).

### Does headless mean it works in any framework?

No. Headless means without styles. Seven of these libraries are tied to particular frameworks, and Ark UI has a separate package for each one it supports. For controls that work anywhere, see our test of [seven framework-agnostic UI libraries](/blog/best-framework-agnostic-ui-libraries/).

### Does a headless library make my app accessible?

Not by itself. In this test, the same kind of field lost its name in one library, and only some of them had a hidden message for screen readers about the results. Test your finished screen, and include people who use screen readers.

### Can I use two headless libraries together?

Yes, and Radix with Base UI's combobox is a common example. Use only one of them for each kind of control, and check that a list from one still works inside a dialog from the other.

## What we didn't test

We tested one field in one desktop browser, without a screen reader, a phone or a slow server. This is not an accessibility audit. The results describe the versions above with the setup we used, so repeat the checks when you upgrade.
