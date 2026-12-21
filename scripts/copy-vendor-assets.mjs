import { copyFile, mkdir } from "node:fs/promises";
import { dirname } from "node:path";

const vendorFiles = [
  ...[["dm-sans", "normal"], ["newsreader", "italic"]].flatMap(([font, style]) => [
    {
      source: `node_modules/@fontsource-variable/${font}/files/${font}-latin-wght-${style}.woff2`,
      destination: `frontend/static/vendors/fonts/${font}.woff2`,
    },
    {
      source: `node_modules/@fontsource-variable/${font}/LICENSE`,
      destination: `frontend/static/vendors/fonts/${font}-LICENSE.txt`,
    },
  ]),
  {
    source: "node_modules/htmx.org/dist/htmx.min.js",
    destination: "frontend/static/vendors/js/htmx.min.js",
  },
  {
    source: "node_modules/alpinejs/dist/cdn.min.js",
    destination: "frontend/static/vendors/js/alpine.min.js",
  },
];

for (const file of vendorFiles) {
  await mkdir(dirname(file.destination), { recursive: true });
  await copyFile(file.source, file.destination);
}
