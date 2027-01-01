---
title: "7 Framework-Agnostic UI Libraries, Tested in Plain HTML"
description: "We built one page in Bootstrap, Bulma, UIkit, Basecoat, Oat, Web Awesome and Flowbite, then tested it without JavaScript and after an htmx update."
author: "TastefulKit"
date: 2026-10-13
updated: 2027-01-01
draft: false
related:
  - shadcn-alternatives
  - best-headless-ui-libraries
  - design-references-ai-coding-agents
roundup_items:
  - name: "Basecoat"
    path: /ui-libraries/b64cde4a-c071-4530-bfe4-3e701fc0b398/
  - name: "Oat"
    path: /ui-libraries/4e130820-5001-493b-83d4-b7bfff2d9e76/
  - name: "Web Awesome"
    path: /ui-libraries/083ff7e7-eb02-4161-9e40-1b9032a38360/
  - name: "Bootstrap"
    path: /ui-libraries/b1d52efe-d8fa-4bfd-8684-224fdff896ab/
  - name: "Flowbite"
    path: /ui-libraries/46c50b21-51a0-4b19-add4-b41716c0b2b8/
  - name: "UIkit"
    path: /ui-libraries/4fc3de78-6506-4fa4-9b38-bafd1fe0829a/
  - name: "Bulma"
    path: /ui-libraries/9e34d7d0-8515-4f7d-b9aa-f2000ccf74c6/
---

A framework-agnostic UI library gives you styled buttons, forms, menus and dialogs without React, Vue or Svelte. You write HTML, and your server can be Django, Rails, Laravel, PHP or anything else.

- **A modern look on server-rendered pages:** [Basecoat](/ui-libraries/b64cde4a-c071-4530-bfe4-3e701fc0b398/). It is our first choice for most new projects.
- **A small internal tool:** [Oat](/ui-libraries/4e130820-5001-493b-83d4-b7bfff2d9e76/), the smallest one here.
- **The same components in several frameworks:** [Web Awesome](/ui-libraries/083ff7e7-eb02-4161-9e40-1b9032a38360/), the successor to Shoelace.
- **Conventions most developers already know:** [Bootstrap](/ui-libraries/b1d52efe-d8fa-4bfd-8684-224fdff896ab/).
- **A site that already uses Tailwind CSS:** [Flowbite](/ui-libraries/46c50b21-51a0-4b19-add4-b41716c0b2b8/), with the fix below if you use htmx.
- **Many page effects in one package:** [UIkit](/ui-libraries/4fc3de78-6506-4fa4-9b38-bafd1fe0829a/), also with a fix for htmx.
- **Styles only, no JavaScript:** [Bulma](/ui-libraries/9e34d7d0-8515-4f7d-b9aa-f2000ccf74c6/).

On **January 1, 2027** we built the same support ticket page in all seven. It has a form, an "Actions" menu and a "Delete ticket" button that opens a dialog. We checked two things these pages often meet: JavaScript that hasn't loaded, and a part of the page replaced by the server. For the second one we used [htmx](https://htmx.org/), a small library that puts new HTML from your server into the page.

## What still worked

| Library | Without JavaScript | After an htmx update |
| --- | --- | --- |
| [Basecoat](/ui-libraries/b64cde4a-c071-4530-bfe4-3e701fc0b398/) | Form | Everything |
| [Oat](/ui-libraries/4e130820-5001-493b-83d4-b7bfff2d9e76/) | Form, menu and dialog | Everything |
| [Web Awesome](/ui-libraries/083ff7e7-eb02-4161-9e40-1b9032a38360/) | **Nothing** | Everything |
| [Bootstrap](/ui-libraries/b1d52efe-d8fa-4bfd-8684-224fdff896ab/) | Form | Everything, but **stuck if the dialog was open** |
| [UIkit](/ui-libraries/4fc3de78-6506-4fa4-9b38-bafd1fe0829a/) | Form | All but the **blocked Delete button** |
| [Flowbite](/ui-libraries/46c50b21-51a0-4b19-add4-b41716c0b2b8/) | Form | Only the form |
| [Bulma](/ui-libraries/9e34d7d0-8515-4f7d-b9aa-f2000ccf74c6/) | Form | Form (it has no menu or dialog code) |

*Each library used the markup from its own documentation, with the form, menu and dialog inside the part that htmx 2.0.11 replaced. We ran every check three times in Chromium 161 with the same results. "Form" means it could be filled in and sent.*

If you use htmx, Turbo or your own `fetch` code, the last column matters most. Basecoat, Oat and Web Awesome needed no extra work, even when the update arrived while the dialog was open.

## Fixes we tested

After each change, we ran the same checks three more times.

### Bootstrap: keep dialogs outside the part you replace

If the server replaced the ticket while the dialog was open, the dialog was gone but its backdrop, the dark layer behind it, stayed. The page didn't scroll, buttons couldn't be clicked and Escape didn't help. This can happen on a page that refreshes itself every few seconds.

Put the dialog next to the replaced part, not inside it:

```html
<button hx-get="/tickets/42" hx-target="#ticket">Reload</button>

<div id="ticket">
  <!-- form, menu and the "Delete ticket" button -->
</div>

<div class="modal fade" id="delete-dialog" tabindex="-1">
  <!-- dialog content -->
</div>
```

The dialog then stays open during the update and closes normally.

### UIkit: stop htmx from removing its classes

After an update, the "Delete ticket" button could not be clicked. UIkit adds a `uk-modal` class that takes the closed dialog out of the page. A moment later htmx finishes its own update and sets the `class` back to what the server sent. The dialog is then transparent, but it still takes up space and lies on top of the button.

The best fix is the same as for Bootstrap: move the dialog outside the replaced part. That solved everything in our test. If you can't move it, add this to your page's `<head>`:

```html
<meta name="htmx-config" content='{"attributesToSettle":[]}'>
```

This fixes only the blocked button. If an update arrives while the dialog is open, the old dialog stays until you close it, and after that our button didn't open the new one. The setting also turns off a feature htmx uses for CSS transitions, so check your animations.

### Flowbite: start it again after each update

Flowbite connects its menus and dialogs once, when the page loads. HTML that arrives later does nothing until you call it again. If the dialog was open during the update, its backdrop also stayed on the page until we pressed Escape. Add this line:

```html
<script>
  document.addEventListener('htmx:afterSwap', () => initFlowbite())
</script>
```

With this line, the menu and dialog worked after one update and after five. A second menu outside the replaced part kept working too.

One problem was left. After an update with the dialog open, the page couldn't scroll until we opened and closed a dialog again. Replacing Flowbite's dialog with the browser's own `<dialog>` solved that, and it also took the keyboard focus correctly:

```html
<button type="button" commandfor="delete-dialog" command="show-modal">Delete ticket</button>

<dialog id="delete-dialog" aria-labelledby="delete-title"
        class="m-auto p-6 bg-neutral-primary-soft border border-default rounded-base backdrop:bg-dark-backdrop/70">
  <h3 id="delete-title" class="text-lg font-medium text-heading">Delete this ticket?</h3>
  <button type="button" commandfor="delete-dialog" command="close">Cancel</button>
</dialog>
```

It needs a recent browser. The Bulma fix below lists the versions.

### Web Awesome: use normal form fields

Web Awesome's `<wa-input>` and `<wa-button>` are custom elements that need JavaScript to exist. Without it, our form had nothing to type in and no way to send it. Its stylesheet also covers ordinary HTML, so you can mix the two:

```html
<form method="post" action="/tickets/42">
  <label>Subject <input name="subject" required></label>
  <button class="wa-brand">Save</button>
</form>
```

With normal fields, the form worked without JavaScript. We kept `<wa-dropdown>` and `<wa-dialog>` for the rest.

### Bulma: let the browser open menus and dialogs

Bulma gives you the look of a menu and a dialog, but no code to open them. Current browsers can do that from HTML alone:

```html
<button class="button" type="button" popovertarget="actions">Actions</button>
<div popover id="actions">
  <div class="box">…</div>
</div>

<button class="button is-danger" type="button"
        commandfor="delete-dialog" command="show-modal">Delete ticket</button>
<dialog id="delete-dialog" aria-labelledby="delete-title">
  <div class="box">
    <h2 class="title is-4" id="delete-title">Delete this ticket?</h2>
    <button class="button" type="button"
            commandfor="delete-dialog" command="close">Cancel</button>
  </div>
</dialog>
```

Both worked without JavaScript and after an htmx update, and Escape closed them. Put `box` on an inner element as shown. On the `popover` or `dialog` itself, it makes the hidden content visible.

`popover` works from Chrome 114, Firefox 125 and Safari 17. `commandfor` is newer: Chrome 135, Firefox 144 and Safari 26.2. For older browsers, use a little JavaScript instead: `document.getElementById('delete-dialog').showModal()` to open it and `.close()` to close it.

## Keyboard use

| Library | In the menu | When the dialog opens |
| --- | --- | --- |
| Basecoat | Arrow keys and Escape work | It takes the focus |
| Oat | Arrow keys and Escape work | It takes the focus |
| Web Awesome | Arrow keys and Escape work | It takes the focus |
| Bootstrap | Arrow keys and Escape work | It takes the focus |
| UIkit | Only Escape works | It takes the focus |
| Flowbite | **Neither works** | **Focus stays behind it** |
| Bulma with the HTML above | Only Escape works | It takes the focus |

*In every row, pressing Escape right after the dialog opened closed it and returned to the "Delete ticket" button. In Bootstrap, Escape did nothing while the focus was between the last and the first button, after Tab had passed the end of the dialog.*

**Flowbite needs the most work here.** When the dialog opened, the focus stayed on the button behind it. Pressing Tab went through the dialog and then into the page underneath. Someone using a keyboard could change the form behind the dialog without noticing. The `<dialog>` version above took the focus and kept it out of the page underneath.

## How much each one adds

| Library | CSS | JavaScript |
| --- | --- | --- |
| Oat | 7.3 kB | 4.3 kB |
| Basecoat | 34.4 kB | 4.1 kB |
| Flowbite | 11.2 kB | 31.2 kB |
| Bootstrap | 30.9 kB | 23.8 kB |
| Bulma | 64.8 kB | None |
| UIkit | 30.9 kB | 53.4 kB |
| Web Awesome | 22.6 kB | 131.1 kB |

*Gzipped (level 9), without htmx, from the smallest total to the largest. These are the ready-made files, except for Flowbite, whose CSS was built for this page and grows as you use more classes. For Basecoat we loaded only the menu script; all its scripts together are 21.2 kB. Versions: Oat 1.1.1, Basecoat 1.5.3, Flowbite 5.0.0, Bootstrap 5.3.9, Bulma 1.0.4, UIkit 3.25.34 and Web Awesome 3.16.0.*

Web Awesome's simple setup loads each component as it finds it, which meant more than 100 small files for this page. Bundling only the components we used brought its JavaScript down to 78.1 kB.

## Which library has the part you need?

| You need | Included in |
| --- | --- |
| Date picker | Flowbite, Basecoat (with [Flatpickr](https://flatpickr.js.org/)), Web Awesome Pro (paid) |
| Select with search | Basecoat, Web Awesome Pro (paid) |
| Tabs | All except Bulma, which has only the styles |
| Toast messages | All except Bulma, which has only the styles |

*Checked in each library's documentation on January 1, 2027. Every one of them can also style the browser's own date field.*

If only one part is missing, add a small library for it instead of changing everything. The [UI library collection](/ui-libraries/) includes date pickers, select fields and tables that work without a framework.

## Basecoat: the best start for most projects

[Basecoat](https://basecoatui.com/) brings the look of shadcn/ui to plain HTML. It watches the page for new content, so menus that arrive later start by themselves. Dialogs use the browser's own `<dialog>` element.

**Choose it if** you want a current look in Django, Rails, Laravel or a similar project. You can use its ready-made CSS file, or build it with Tailwind CSS 4.3 or later.

**Look elsewhere if** you need something that rarely changes. Version 1.5.3 came out on the day of our test. Use a fixed version and read the notes before you upgrade.

**Use the plain `<select>` when you can.** Basecoat styles it, and it works without JavaScript. Its own select is for cases where you need custom options. We compare Basecoat with other options in our [shadcn/ui alternatives test](/blog/shadcn-alternatives/).

## Oat: small, and closest to plain HTML

[Oat](https://oat.ink/) styles ordinary HTML elements, so you write very few classes. With the markup from each library's documentation, it was the only one where the menu and the dialog opened without JavaScript. It relies on the browser features shown in the Bulma fix.

**Choose it if** you are building an admin page or an internal tool and its simple look is enough.

**Look elsewhere if** you are adding it to an existing site. It styles every button, table and heading on the page, including ones you didn't mean to change.

**Check your users' browsers.** Its dialogs use `commandfor`, which older browsers don't support.

## Web Awesome: one set of components for every framework

[Web Awesome](https://webawesome.com/) is made of web components: custom HTML elements that also work inside React, Vue, Angular and Svelte. It replaces [Shoelace](https://shoelace.style/), which its makers no longer develop. There is a [migration guide](https://webawesome.com/docs/resources/migrating-from-shoelace).

**Choose it if** several teams use different frameworks and need the same components. It handled every htmx check without changes.

**Look elsewhere if** your pages must work before JavaScript loads, or if you need a free date picker. The date picker, combobox, data grid and charts are part of the paid Pro version.

## Bootstrap: the one people already know

[Bootstrap](https://getbootstrap.com/docs/5.3/getting-started/introduction/) has been used for so long that most questions about it already have an answer. Its menu worked well with a keyboard, and its dialog did too, apart from the small Escape problem above.

**Choose it if** you want familiar names, forms and layout in one package.

**Look elsewhere if** you want a distinctive design. Changing it a lot can take longer than starting with something plainer.

**Stay on version 5 for now.** Version 6 is still an alpha, so check that the examples you copy are for 5.3.

## Flowbite: for Tailwind CSS projects

[Flowbite](https://flowbite.com/docs/getting-started/introduction/) is a large set of examples made with Tailwind classes, plus a script for the interactive parts. It is the only one here with a free date picker of its own.

**Choose it if** you already use Tailwind and want many ready-made sections to copy.

**Look elsewhere if** keyboard use is important and you don't plan to replace its menu and dialog. We fixed the dialog, but the menu still ignored Escape and the arrow keys.

## UIkit: many effects in one package

[UIkit](https://getuikit.com/docs/introduction) includes things the others leave out, such as a lightbox, a slideshow, sorting by drag and drop, and scrolling effects.

**Choose it if** you are building a marketing site and want these from one place.

**Look elsewhere if** you only need forms and a dialog. It has the second-largest total here. Without JavaScript, its menu items appear as plain links, which is helpful, but the hidden dialog still covered our "Delete ticket" button.

## Bulma: styles, and nothing else

[Bulma](https://bulma.io/documentation/) has no JavaScript at all, so nothing can break after an htmx update. You decide how menus, tabs and dialogs work.

**Choose it if** you already have your own scripts, or your pages are mostly forms and text.

**Look elsewhere if** you want active development. The last release, 1.0.4, is from April 2025.

## Test your own page before you decide

Build one real page with your first choice, then try this:

1. **Turn off JavaScript** and send the form. This shows what people get when a script fails to load.
2. **Replace part of the page,** then open every menu and dialog inside it.
3. **Replace it again while a dialog is open.** Can you still scroll and click?
4. **Put the mouse away.** Open the menu, choose an item, open the dialog and close it with the keyboard.
5. **Look at what the server receives,** not only at what the page shows.

If a coding agent writes the page, paste these five checks into its task. To agree on the look first, collect a few examples in the [reference brief builder](/tools/reference-brief/).

## Questions

### Can I use these libraries with React or Vue?

Web Awesome is made for that. The CSS of the others works too, but their scripts change the page on their own, and so does your framework. Choose a library made for it instead: see our guides for [React](/blog/best-react-ui-libraries/), [Vue](/blog/best-vue-ui-libraries/), [Svelte](/blog/best-svelte-ui-libraries/) and [Angular](/blog/best-angular-ui-libraries/).

### Which one works best with htmx?

Basecoat, Oat and Web Awesome worked without changes. Bootstrap and UIkit work if you keep dialogs outside the part you replace. Flowbite needs the extra line above, and works best with the browser's own `<dialog>`.

### Is a framework-agnostic library the same as a headless one?

No. These libraries come with a finished look. A headless library gives you behavior without styles, and most are made for one framework. We tested eight of them in our [headless UI library guide](/blog/best-headless-ui-libraries/).

### Are they free?

Yes. All seven packages we installed use the MIT license. Web Awesome also sells a Pro version with more components. Some of the others have paid templates or page builders, which you don't need for anything in this guide.

## What we didn't test

We tested one page in one desktop browser, with htmx 2. We didn't use a screen reader, a phone, Turbo or htmx 4, so this is not an accessibility audit. Repeat the checks when you upgrade.
