/** Preview the existing capture without navigating away or losing brief picks. */
export function initGallery() {
  const dialog = document.querySelector(".loupe");
  if (!dialog?.showModal) return;
  const links = Array.from(document.querySelectorAll(".design-grid .design-preview"))
    .filter(link => link.querySelector("img"));
  if (!links.length) return;
  const frame = dialog.querySelector(".loupe-image");
  const scale = dialog.querySelector("[data-scale]");
  const title = dialog.querySelector("#loupe-title");
  const previous = dialog.querySelector("[data-previous]");
  const next = dialog.querySelector("[data-next]");
  let current = 0;

  function setScale(original) {
    frame.classList.toggle("original", original);
    scale.textContent = original ? "Fit" : "Zoom in";
    frame.scrollTo(0, 0);
  }

  function show(index) {
    current = (index + links.length) % links.length;
    const link = links[current];
    const source = link.querySelector("img");
    title.textContent = (current + 1) + " / " + links.length + " · " + source.alt;
    const image = source.cloneNode(false);
    image.loading = "eager";
    frame.replaceChildren(image);
    dialog.querySelector("[data-open]").href = link.href;
    setScale(false);
  }

  scale.addEventListener("click", () => {
    const zoom = !frame.classList.contains("original");
    const image = frame.querySelector("img");
    const fallback = image.src;
    if (zoom && image.dataset.original) {
      // Only request the higher-resolution navigation strip on explicit zoom.
      image.addEventListener("error", () => {
        image.src = fallback;
      }, { once: true });
      image.src = image.dataset.original;
      delete image.dataset.original;
    }
    setScale(zoom);
  });
  next.hidden = previous.hidden = links.length < 2;
  next.addEventListener("click", () => show(current + 1));
  previous.addEventListener("click", () => show(current - 1));
  dialog.addEventListener("keydown", event => {
    if (event.target === frame || event.altKey || event.metaKey || event.ctrlKey) return;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      show(current + (event.key === "ArrowRight" ? 1 : -1));
    }
  });
  dialog.addEventListener("close", () => frame.replaceChildren());
  links.forEach((link, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "enlarge";
    button.setAttribute("aria-label", "Enlarge " + link.querySelector("img").alt);
    button.setAttribute("aria-haspopup", "dialog");
    button.setAttribute("data-markdown-exclude", "");
    button.addEventListener("click", () => {
      show(index);
      dialog.showModal();
    });
    link.after(button);
  });
}
