// A phone's header of a file (files.css): one row — the way back, the name, the view switch and "…". What is rare (Edit, the
// neighbours, Download, the hub) and the file's path, size and date are under "…". A wide window has the same nodes in its
// row: the box is display: contents there, the button and the lines are not shown.
import { $, el, icon } from "/web/js/dom.js";
import { t } from "/web/js/i18n.js";

const button = () => $("acts").querySelector(".fmore");
function set(open, focus) {
  const b = button();
  if (!b || b.getAttribute("aria-expanded") === String(open)) return;
  b.setAttribute("aria-expanded", String(open));
  if (focus) (open ? $("fpop").querySelector("a[href], button") : b)?.focus();
}

// nodes — the rare actions; lines — what the file is: its path first
export function more(nodes, lines) {
  const b = el("button", "btn quiet icon-only fmore");
  b.append(icon("more"));
  b.type = "button";
  b.title = b.ariaLabel = t("web.menu.more");
  b.setAttribute("aria-expanded", "false");
  b.setAttribute("aria-controls", "fpop");
  b.addEventListener("click", (e) => set(b.getAttribute("aria-expanded") !== "true", e.detail === 0));   // from the keyboard the focus goes in
  const box = el("div", "fpop"), info = el("div", "finfo");
  box.id = "fpop";
  info.append(...lines.filter(Boolean).map((x) => el("p", null, x)));
  box.append(info, ...nodes);
  box.addEventListener("click", (e) => { if (e.target.closest("a, button")) set(false); });
  return [b, box];
}

document.addEventListener("pointerdown", (e) => { if (!e.target.closest?.(".fmore, .fpop")) set(false); });
addEventListener("blur", () => set(false));   // a tap inside a report or a pdf: its frame keeps it, this window only loses the focus
document.addEventListener("keydown", (e) => {   // before the page's own Esc, which closes the file
  if (e.key !== "Escape" || button()?.getAttribute("aria-expanded") !== "true") return;
  e.preventDefault();
  set(false, true);
}, true);
