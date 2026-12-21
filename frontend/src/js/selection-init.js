import { selection } from "./modules/selection.js";

document.addEventListener("alpine:init", () => {
  window.Alpine.data("referenceSelection", () => selection(window.location.origin));
});
