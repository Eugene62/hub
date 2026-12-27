// The way out of a plugin's view in the phone app: "‹" and the view's title over it, the header the page's own screens have.
// A view (hub.addView) draws only itself, and on a phone the list of sessions is another screen: opened from ☰, a view with no
// button of its own could be left only by a gesture. A computer has the list beside the view, a phone's browser its own "back":
// there is no such header there (css/feed.css .view-head; the node is made in the app only). A view that draws its own way out
// says so: addView({ ownBack: true }) (API 1.53).
import { el } from "./dom.js";
import { t } from "./i18n.js";
import { goBack } from "./swipeback.js";   // the phone app: "back" moves the screen away

// a heading at the top of the view that says the title again is hidden while the header says it (a plugin draws it for a computer,
// and draws it anew on every event: the view is watched)
const NEAR = 120;   // px from the top of the view
function once(root, name) {
  if (!root.getClientRects().length) return;   // off the screen: nothing has a place, measured when it is shown (each redraw asks)
  for (const h of root.querySelectorAll("h1, h2, h3")) {
    h.classList.remove("view-said");   // measured as the plugin drew it, not as it was marked before
    if (h.textContent.trim() !== name || !h.getClientRects().length) continue;
    if (h.getBoundingClientRect().top - root.getBoundingClientRect().top + root.scrollTop < NEAR) h.classList.add("view-said");
  }
}
let watched = null, watch = null;
function sayOnce(root, name) {
  if (watched !== root) { watch?.disconnect(); watch = null; watched = root; }
  if (!root) return;
  watch ??= new MutationObserver(() => once(root, title.textContent));
  watch.observe(root, { childList: true, subtree: true });
  queueMicrotask(() => once(root, name));
}

let head = null, title = null, leadsTo = () => "#/sessions";

// v — the open view, or none ("No view", a plugin still on its way: they need a way out too); to() — where "back" leads
export function viewHead(v, to) {
  if (!document.documentElement.classList.contains("in-app") || v?.ownBack === true) return [];
  leadsTo = to;
  if (!head) {
    head = el("div", "head view-head");
    const back = el("button", "btn quiet back", t("web.menu.back"));
    back.type = "button";
    back.addEventListener("click", () => { const at = leadsTo(); if (!goBack(at)) location.hash = at; });
    title = el("h2", "page-title");
    head.append(back, title);
  }
  const name = v ? v.title || v.id : "";
  if (title.textContent !== name) title.textContent = name;
  sayOnce(v?.root, name);
  return [head];
}
