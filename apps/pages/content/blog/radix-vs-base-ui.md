---
title: "Radix vs Base UI: Bundle Size, Behavior and shadcn/ui"
description: "We built the same six components in Radix and Base UI. Compare bundle size, keyboard behavior and component coverage, and see when switching is worth it."
author: "TastefulKit"
date: 2026-12-24
draft: false
related:
  - shadcn-alternatives
  - best-headless-ui-libraries
  - best-react-ui-libraries
---

Both are good, maintained React libraries that give you working components without styles. The choice depends on where you are starting:

- **Your app already uses Radix:** keep it. It is still getting regular releases, and switching changes how some components behave.
- **You are starting a new shadcn/ui project:** use Base UI. It is the default there, and it has more components.
- **You need a combobox, autocomplete, number field or drawer:** use Base UI. Radix has none of these.
- **You want the least JavaScript:** use Radix. It was smaller for every component we tested.

We built the same six components with [Radix](/ui-libraries/2660004d-908a-4a59-bc17-05b591d2704f/) 1.9.1 and [Base UI](/ui-libraries/37a259c9-3a89-4a31-b701-ce22b66bcf46/) 1.10.0 on December 24, 2026. We measured the production builds, then used each component with a keyboard and mouse in Chromium.

## Radix added less JavaScript

| What we built | Radix | Base UI |
| --- | --- | --- |
| Dialog | 16.2 kB | 20.9 kB |
| Dropdown menu | 31.6 kB | 45.2 kB |
| Select | 32.3 kB | 42.4 kB |
| Popover | 25.7 kB | 35.4 kB |
| Tooltip | 19.7 kB | 28.1 kB |
| Tabs | 8.9 kB | 10.5 kB |
| **All six together** | **42.2 kB** | **65.6 kB** |
| Six via shadcn/ui | 58.9 kB | 83.6 kB |

*Gzipped JavaScript added to an empty React 19.3.1 app (68.2 kB), as reported by Vite 8.4.5. The components share code, so all six together cost less than the sum of the rows.*

A difference of about 23 kB matters on a public landing page. It matters much less in a dashboard that people keep open all day. If you use only one or two components, compare those rows instead of the total.

Base UI installs fewer packages: it added 9 entries to our npm lockfile, and Radix added 70. That affects your install, not what visitors download.

## Six behaviors that change when you switch

The regular dialogs behaved the same. Both focused the text field, kept Tab inside, closed with Escape or an outside click, and returned focus to the button that opened them.

These defaults were different:

| Situation | Radix | Base UI | To get the Radix behavior in Base UI |
| --- | --- | --- | --- |
| Arrow key on tabs | Opens the next tab | Moves focus only. Enter or Space opens the tab | `activateOnFocus` on `Tabs.List` |
| Down arrow on the last menu item | Stays there | Goes back to the first item | `loopFocus={false}` on `Menu.Root` |
| Clicking a checkbox in a menu | Closes the menu | Keeps it open | `closeOnClick` on `Menu.CheckboxItem` |
| Text shown for a selected option | Its label, "United States" | Its value, "us" | `items` on `Select.Root` |
| Opening an alert dialog | Focuses Cancel | Focuses the first button, which was Delete in our test | `initialFocus` on `AlertDialog.Popup` |
| Tooltip text for screen readers | Connected to the button | Not connected | Put the information in the button's label |

We tested the first five fixes, and each one matched Radix. The shadcn/ui versions of the tabs, menu, select and tooltip had the same differences as the plain libraries.

**Check alert dialogs first.** If your Delete button comes before Cancel, someone who presses Enter twice could delete something by accident. Point the first focus at Cancel:

```tsx
const cancelRef = useRef<HTMLButtonElement>(null)

<AlertDialog.Popup initialFocus={cancelRef}>
  <AlertDialog.Title>Delete this project?</AlertDialog.Title>
  <button onClick={deleteProject}>Delete</button>
  <AlertDialog.Close ref={cancelRef}>Cancel</AlertDialog.Close>
</AlertDialog.Popup>
```

**The select is the easiest one to notice.** Pass the labels once, and the button shows them:

```tsx
<Select.Root items={{ us: 'United States', eu: 'Europe' }} defaultValue="us">
```

For tooltips, Base UI treats the popup as [a visual label only](https://base-ui.com/react/components/tooltip). Give an icon button its own `aria-label`, and move anything essential into visible text or a popover.

## Base UI has more components

| | Only in Base UI | Only in Radix |
| --- | --- | --- |
| Choosing and typing | Combobox, Autocomplete, Listbox, Number Field, Checkbox Group | None |
| Overlays | Drawer | None |
| Display and helpers | Meter | Aspect Ratio, Label, Visually Hidden, Accessible Icon |

*The main differences in what each package exports, in the versions we tested. Low-level utilities are left out.*

The Radix-only items are small helpers that you can usually replace with a line of HTML or CSS. The Base UI-only items are harder to build yourself, especially a combobox.

Both have fields for passwords and one-time codes. In Radix, their import names still start with `unstable_`.

## The code is similar, with two main differences

Here is the same menu in both libraries.

**Radix**

```tsx
<DropdownMenu.Root>
  <DropdownMenu.Trigger asChild>
    <Button>Actions</Button>
  </DropdownMenu.Trigger>
  <DropdownMenu.Portal>
    <DropdownMenu.Content side="bottom" align="start">
      <DropdownMenu.Item onSelect={rename}>Rename</DropdownMenu.Item>
    </DropdownMenu.Content>
  </DropdownMenu.Portal>
</DropdownMenu.Root>
```

**Base UI**

```tsx
<Menu.Root>
  <Menu.Trigger render={<Button />}>Actions</Menu.Trigger>
  <Menu.Portal>
    <Menu.Positioner side="bottom" align="start">
      <Menu.Popup>
        <Menu.Item onClick={rename}>Rename</Menu.Item>
      </Menu.Popup>
    </Menu.Positioner>
  </Menu.Portal>
</Menu.Root>
```

- **Using your own button:** Radix uses `asChild`. Base UI uses `render`.
- **Placing a popup:** Radix puts `side` and `align` on the content. Base UI puts them on a separate `Positioner` around it.

Your CSS may need changes too. Radix marks an open element with `data-state="open"`, and Base UI uses `data-open`.

## Is Radix deprecated?

No. The `radix-ui` package had eight stable releases between October 1 and December 17, 2026. The [release notes](https://www.radix-ui.com/primitives/docs/overview/releases) for December include new options for popups and sliders as well as fixes.

The question comes up because shadcn/ui [made Base UI its default in July 2026](https://ui.shadcn.com/docs/changelog/2026-07-base-ui-default). The same announcement says Radix is not being deprecated there, and that you don't need to migrate.

## Is Base UI stable?

Yes. Version 1.0 came out on December 11, 2025, and version 1.10 on December 18, 2026. Its [team](https://base-ui.com/react/overview/about) describes it as coming from the creators of Radix, Material UI and Floating UI.

It supports React 17 and newer. Radix also supports React 16.8.

## Radix vs shadcn/ui: you can use both

They do different jobs. Radix and Base UI provide behavior, such as focus, keyboard control and positioning. shadcn/ui adds Tailwind CSS styles on top and copies the finished component files into your project.

So the real choice is which library shadcn/ui should use underneath. Base UI is the default. To use Radix instead:

```bash
npx shadcn@latest init -b radix
```

Use Radix or Base UI without shadcn/ui when you plan to write all the styles yourself. If shadcn/ui itself is what you want to replace, see our [shadcn/ui alternatives](/blog/shadcn-alternatives/).

## Should you migrate from Radix to Base UI?

Migrate when Base UI has a component you need, not just because it is newer. The JavaScript for our six components would have grown, not shrunk.

Both can run in the same app, so you can move one component at a time. Try not to stop halfway for long. With two of our six components on Base UI and four on Radix, the page added 81.2 kB, more than using either library alone.

shadcn/ui offers [a migration skill for coding agents](https://ui.shadcn.com/docs/changelog/2026-07-base-ui-default). It works one component at a time and reports behavior changes for you to review. After each component:

1. Open it with the keyboard and check where focus starts.
2. Use the arrow keys past the last item.
3. Check that selected values show their labels.
4. Close it with Escape and with an outside click.

## Tell your coding agent which one you use

The two libraries look alike, so an agent can easily mix them up. Add a short note to your `AGENTS.md` or `CLAUDE.md`. This one is for Base UI:

```md
## UI components
- This project uses Base UI (@base-ui/react), not Radix.
- Use the render prop, not asChild.
- Put side and align on Positioner, not Popup.
- Pass items to Select.Root so labels are shown.
- In alert dialogs, set initialFocus to Cancel.
- Do not add radix-ui or @radix-ui/* packages.
```

Neither library decides how your interface looks. Our guide to [design references for coding agents](/blog/design-references-ai-coding-agents/) covers that part of the brief. To compare more libraries of this kind, including React Aria and Ark UI, read the [headless UI comparison](/blog/best-headless-ui-libraries/), which tests the same search field in eight of them.

## What we didn't test

We used one browser and simple components, without a screen reader. This isn't an accessibility audit or a speed test. Bundle sizes change between versions, so build your own hardest screen before you commit to either library.
