// The way out of a plugin's view in the phone app: "‹" and the view's title over it, the header the page's own screens have.
// A view (hub.addView) draws only itself, and on a phone the list of sessions is another screen: opened from ☰, a view with no
// button of its own could be left only by a gesture. A computer has the list beside the view, a phone's browser its own "back":
// there is no such header there (css/feed.css .view-head; the node is made in the app only). A view that draws its own way out
// says so: addView({ ownBack: true }) (API 1.53).
import { el } from "./dom.js";
import { t } from "./i18n.js";
import { goBack } from "./swipeback.js";   // the phone app: "back" moves the screen away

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
  return [head];
}
