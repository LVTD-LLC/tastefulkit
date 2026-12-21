import assert from "node:assert/strict";
import test from "node:test";
import { selection } from "../frontend/src/js/modules/selection.js";

test("brief respects pick order, limits, removal and page isolation", () => {
  const tray = selection("https://example.com");
  for (const id of ["a", "b", "c", "extra"]) tray.toggle("/designs/" + id);
  assert.deepEqual(tray.picks, ["/designs/a", "/designs/b", "/designs/c"]);
  assert.match(tray.brief, /Layout and hierarchy: https:\/\/example.com\/designs\/a/);
  tray.expanded = true;
  tray.toggle("/designs/a");
  assert.match(tray.brief, /Layout and hierarchy: https:\/\/example.com\/designs\/b/);
  assert.ok(!tray.brief.includes("/designs/a"));
  assert.equal(selection("https://example.com").picks.length, 0);
  tray.toggle("/designs/b");
  tray.toggle("/designs/c");
  assert.equal(tray.expanded, false);
});
