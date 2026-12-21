import { initGallery } from "./modules/gallery.js";
import { initMotion } from "./modules/motion.js";
import { initArena } from "./modules/arena.js";
import { initCopyButtons } from "./modules/copy.js";
import { initDiscoveryNavigation } from "./modules/discovery.js";
import { initDocsEnhancements } from "./modules/docs.js";
import { initMessages } from "./modules/messages.js";
import { initPosthog } from "./modules/posthog.js";
import { initTheme } from "./modules/theme.js";
import { initUserSettingsCache } from "./modules/user-settings.js";
import { initReferenceBrief } from "./modules/reference-brief.js";

document.addEventListener("DOMContentLoaded", () => {
  initTheme();
  initDiscoveryNavigation();
  initArena();
  initMotion();
  initGallery();
  initMessages();
  initCopyButtons();
  initDocsEnhancements();
  initReferenceBrief();

  initPosthog();

  initUserSettingsCache();
});
