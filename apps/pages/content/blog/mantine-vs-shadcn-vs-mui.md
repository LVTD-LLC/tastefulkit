---
title: "Mantine vs shadcn/ui vs MUI: Tested on One Table"
description: "We built the same customer table in Mantine, shadcn/ui and Material UI, then compared size, code, search, sorting and what happens to selected rows."
author: "TastefulKit"
date: 2027-01-02
draft: false
related:
  - best-react-ui-libraries
  - material-ui-alternatives
  - shadcn-alternatives
roundup_items:
  - name: "Mantine"
    path: /ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/
  - name: "shadcn/ui"
    path: /ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/
  - name: "Material UI"
    path: /ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/
---

- **Choose [Mantine](/ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/)** if you want finished components that you update through npm. It has no data grid of its own, so plan how you will build your tables.
- **Choose [shadcn/ui](/ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/)** if you use Tailwind CSS and want to edit the components yourself. It added the least JavaScript and CSS to our page.
- **Choose [Material UI](/ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/)**, often called MUI, if Material Design suits your product or you need a ready-made data grid. That grid was by far the largest download in our test.

A simple button looks fine in all three. A data table shows the differences sooner, so on **January 2, 2027** we built the same one in each: 120 customers, ten per page, with search, sortable columns and a checkbox on every row. Then we ran the same mouse and keyboard checks on every version in Chromium.

We built five versions, because two of the libraries give you a choice:

- **MUI X Data Grid:** the free, ready-made grid from the Material UI team.
- **Material UI table:** plain table components, with [TanStack Table](/ui-libraries/41488876-8810-4845-bc5b-1a7edd7c1532/) for the sorting, search and pages.
- **Mantine table:** Mantine's plain table components, also with TanStack Table. Mantine [suggests this](https://help.mantine.dev/q/data-grid-i-need) if no community grid fits.
- **Mantine DataTable:** a [community package](https://icflorescu.github.io/mantine-datatable/) built on Mantine.
- **shadcn/ui table:** also with TanStack Table, following the [official guide](https://ui.shadcn.com/docs/components/base/data-table).

## What the same table costs

| Table | JS | CSS |
| --- | --- | --- |
| shadcn/ui table | 40.6 kB | 6.2 kB |
| Mantine table | 46.7 kB | 39.2 kB |
| Mantine DataTable | 73.7 kB | 42.0 kB |
| Material UI table | 95.4 kB | In JS |
| MUI X Data Grid | 225.3 kB | In JS |

*Gzipped (level 9, 1 kB = 1,000 bytes) production builds with Vite 8.4.6 and React 19.3.1. JS (JavaScript) is what each version added to a plain page (67.9 kB). CSS is the total. "In JS" means the styles are created with JavaScript and already counted. shadcn/ui's setup also adds the Geist font, which is not included. Versions: Mantine 9.9.3, Mantine DataTable 9.9.4, shadcn/ui 4.24.2 on Base UI, Material UI 9.6.0, MUI X Data Grid 9.20.0 and TanStack Table 9.3.8.*

**The large number belongs to the grid, not to all of Material UI.** The Data Grid also brings column filters, a menu to hide columns, CSV export and more. If you need those, the size may be fair. If you need one simple table, build it from the plain components, or load the grid only on the page that uses it.

**Mantine's CSS can be much smaller.** Importing only the [stylesheets we needed](https://mantine.dev/styles/css-files-list/) cut it from 39.2 kB to 8.8 kB, and the page looked exactly the same.

The code you write also differs a lot:

| Table | Lines we wrote |
| --- | --- |
| MUI X Data Grid | 29 |
| Mantine DataTable | 45 |
| shadcn/ui table | 98 |
| Mantine table | 99 |
| Material UI table | 101 |

*Without blank lines. For the three TanStack tables this includes a short settings file. shadcn/ui also put five component files with 234 lines in the project, which are then yours to maintain.*

With TanStack Table you write the header buttons, checkboxes and page controls yourself. You write them once and can reuse them for every table.

## Selected rows are where the mistakes happen

The checkboxes look the same in every version, but they don't do the same thing. We checked two cases. First, we clicked the checkbox in the header. Then, on a fresh page, we picked two customers and searched for someone else.

| Table | Select all | Search |
| --- | --- | --- |
| MUI X Data Grid | 120 rows | **Both lost** |
| The other four | 10 rows | Both kept |

*"Both kept" means the two customers were still selected, although the search had hidden them. The results were the same in three runs.*

This matters as soon as there is a "Delete" or "Send email" button next to the table.

### MUI X: a search clears the selection

Someone picks two customers, searches for a third, and the first two are no longer selected. Clearing the search doesn't bring them back. This is the [documented default](https://mui.com/x/react-data-grid/row-selection/#row-selection-with-filtering). One property changes it, and with it both rows stayed selected:

```tsx
<DataGrid
  rows={customers}
  columns={columns}
  checkboxSelection
  keepNonExistentRowsSelected
  showToolbar
/>
```

### MUI X: "select all" gives you an empty list

After we selected all 120 rows, the list of selected IDs was **empty**. To avoid a long list, the grid stores "all rows except these" instead. If your code only reads `ids`, it will think that nothing is selected.

Add [`disableRowSelectionExcludeModel`](https://mui.com/x/react-data-grid/row-selection/#opting-out-of-exclude-model-optimization) to the `DataGrid`. Together with the property above, it gave us a list of all 120 IDs.

Also decide whether "all" should mean all pages. Selecting only the current page needs `checkboxSelectionVisibleOnly`, which is part of the paid Pro plan. In the free grid it had no effect.

### shadcn/ui: the counter can say 0 when rows are selected

The official guide shows the number of selected rows with `getFilteredSelectedRowModel()`. That counts only the rows that match the search. With two customers selected and hidden, our page said "0 of 12 row(s) selected". The table still held both as selected, so a delete button that reads the full selection would remove them.

Count every selected row instead:

```tsx
<p>{table.getSelectedRowModel().rows.length} selected</p>
```

With this change the counter said 2. The Mantine and Material UI tables need the same care if you use TanStack Table.

### Select every match, not only this page

The guide's header checkbox selects the ten rows on the screen. To select every row that matches the search, on all pages, use the versions without `Page` in the name:

```tsx
<Checkbox
  checked={table.getIsAllRowsSelected()}
  indeterminate={table.getIsSomeRowsSelected() && !table.getIsAllRowsSelected()}
  onCheckedChange={() => table.toggleAllRowsSelected()}
  aria-label="Select all"
/>
```

Without a search this selected all 120 rows, and with one it selected the 12 matches. In Mantine and Material UI, write `onChange` instead of `onCheckedChange`. Material UI also takes the label in a different place: `slotProps={{ input: { 'aria-label': 'Select all' } }}`.

## Search and sorting

We went to page 3 and searched for "grace", which matches 12 customers. The Data Grid and the three TanStack tables went back to page 1 by themselves.

**Mantine DataTable showed "No records".** It has no search of its own. It displays the rows you give it, and our code still asked for page 3 of a two-page result. Go back to the first page whenever the search changes:

```tsx
<TextInput
  label="Search customers"
  value={search}
  onChange={(e) => {
    setSearch(e.currentTarget.value)
    setPage(1)
  }}
/>
```

Two smaller differences:

- **Word order:** the Data Grid looks for each word separately, so "love ada" found Ada Lovelace. The TanStack tables found her only with "ada love".
- **First click on a number column:** TanStack Table puts the highest number first, and the Data Grid puts the lowest first.

Searching for "$2,389" found nothing in any version, because they search the stored number. "2389" worked in all five once the DataTable was back on page 1.

## Keyboard and screen reader details

We could sort every table with the Enter key. These parts need your attention:

| Table | What to add |
| --- | --- |
| shadcn/ui table | The sort direction |
| Mantine table | The sort direction, names for the page arrows |
| MUI X Data Grid | A label for the search box |
| Material UI table | Nothing in these checks |
| Mantine DataTable | Nothing in these checks |

*We checked the HTML and keyboard, and ran the automated checker axe-core. It reported Mantine's arrows, but not the other items. The Data Grid's search box has only a placeholder, "Search…", which disappears when you type. We did not test with a screen reader.*

**Tell screen readers how the table is sorted.** An arrow icon isn't enough. Add `aria-sort` to the header cell. This is the shadcn/ui version. In Mantine, use `Table.Th` instead of `TableHead`:

```tsx
const ariaSort = { asc: 'ascending', desc: 'descending' } as const

<TableHead
  key={header.id}
  aria-sort={ariaSort[header.column.getIsSorted() as 'asc' | 'desc']}
>
```

**Name Mantine's page arrows.** By default, a screen reader has no name to read for "previous" and "next":

```tsx
<Pagination
  total={table.getPageCount()}
  value={table.state.pagination.pageIndex + 1}
  onChange={(page) => table.setPageIndex(page - 1)}
  getControlProps={(control) => ({
    'aria-label': control === 'next' ? 'Next page' : 'Previous page',
  })}
/>
```

In all five, the row checkboxes don't say which customer they belong to. With TanStack Table you write that label yourself, so put the name in it, for example `` `Select ${row.original.name}` ``.

## Mantine vs shadcn/ui

**Pick Mantine** if you don't want to maintain component files, or if your team doesn't use Tailwind CSS. It also has separate packages for dates, charts, notifications and forms.

**Pick shadcn/ui** if you already use Tailwind and expect to change the design. The files are in your project, which also makes them easy for a coding agent to read and edit. The cost comes later: an update doesn't reach the files you have already copied and changed.

For tables, the two are close if you use TanStack Table with both. Our page code and the JavaScript were almost the same size. Mantine had more CSS until we imported only what we needed, and shadcn/ui added 234 lines of component files.

## shadcn/ui vs MUI

**Pick shadcn/ui** if you want your own look. Changing Material UI until nobody recognizes Material Design is a lot of work.

**Pick Material UI** if you need a full data grid soon. Ours took 29 lines. Some features, such as pinned columns, row grouping and Excel export, need a [paid MUI X plan](https://mui.com/x/introduction/licensing/), so check your list before you start.

## Mantine vs MUI

**Pick Mantine** if you want a wide set of components with a neutral look. Its styles are normal CSS files, while Material UI creates them in the browser by default.

**Pick Material UI** if your app isn't on React 19.2 yet. Mantine 9 requires it. Material UI works with React 17, 18 and 19. The Data Grid is the other good reason.

If you are leaving Material UI, our [alternatives guide](/blog/material-ui-alternatives/) starts from the reason you want to leave.

## Check these five things in your own table

1. **Select all.** Is it this page, every match or every row? Show the number next to the action.
2. **Select, then search.** Are the first rows still selected, and can the person see that?
3. **Search from the last page.** Do the results appear?
4. **Sort without a mouse.** Is the direction in the HTML too?
5. **Read what the server receives** after "select all".

If a coding agent builds the table, paste this list into its task. To compare how the three look, open the [Mantine](/ui-libraries/04fc04d7-80d6-4339-94d0-859c9e6eb062/), [shadcn/ui](/ui-libraries/ba3ccc47-1f8e-4089-bcdc-6827f4581555/) and [Material UI](/ui-libraries/e67d952d-4b33-433d-aa4c-f140d9cc755b/) references, and note what you want to keep in the [reference brief builder](/tools/reference-brief/).

## Questions

### Which one is the smallest?

shadcn/ui, for this table. For a small form the order was different: in our [React UI library test](/blog/best-react-ui-libraries/), Mantine added the least JavaScript of the three (54.9 kB), then shadcn/ui (62.9 kB) and Material UI (64.8 kB).

### Are all three free?

Yes. Mantine, shadcn/ui and Material UI use the MIT license, and so do the free Data Grid, TanStack Table and Mantine DataTable. MUI X also sells Pro and Premium plans.

### Does Mantine have a data grid?

No. Its documentation points to community packages, or to TanStack Table with Mantine's own table component. We tested one of each.

### Can I use the MUI data grid with Mantine or shadcn/ui?

Yes, but it needs Material UI and its styling packages, so you would load both libraries. Try TanStack Table first if your table is simple.

### Does shadcn/ui work without Tailwind CSS?

Not practically, because its components are styled with Tailwind classes. Our [shadcn/ui alternatives guide](/blog/shadcn-alternatives/) lists options that work without it.

## What we didn't test

We used 120 rows that were already in the browser. We didn't test thousands of rows, data loaded page by page from a server, editing in cells, a real phone or other browsers. At a width of 390 pixels none of the pages scrolled sideways. The table either fit or scrolled inside its own box.
