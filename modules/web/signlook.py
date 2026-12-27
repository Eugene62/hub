"""How the sign-in page looks on a phone: a screen of the hub — its header with the hub's name, the theme chosen in this
browser, the safe area, and in the app a way to its list of hubs. A wide window keeps the plain page. Everything is in the
document itself: before the sign-in the server gives no file of the page (no stylesheet, no font), so the few colours used
are copied here from css/tokens.css and clean/palette.css (tests/test_signlook.py holds them equal)."""
import html
import re

APP = re.compile(r"\bAgentsHub/[0-9.]+ \((iOS|Android)\)")   # as js/first-paint.js
SWITCH = re.compile(r"\bAgentsHubSwitch/1\b")
KEYS = ("background", "foreground", "muted-foreground", "border", "input", "primary", "primary-foreground", "destructive")
COLORS = {
    ("clean", "light"): ("#ffffff", "#27272a", "#62626b", "#0000001a", "#d4d4d9", "#4f6cf6", "#ffffff", "#c92a2a"),
    ("clean", "dark"): ("#1c1c1f", "#ececee", "#a1a1aa", "#ffffff15", "#3f3f46", "#7d93ff", "#0f0f12", "#f0565a"),
    ("classic", "light"): ("#ffffff", "#27272a", "#62626b", "#e6e6ea", "#d4d4d9", "#4f6cf6", "#ffffff", "#d83a3a"),
    ("classic", "dark"): ("#1c1c20", "#e6e6ea", "#a0a0ab", "#323239", "#43434c", "#8ea0ff", "#101018", "#ff7a7a"),
}

BACK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M 13 5.9296875 L 6.9296875 12 L 13 18.070312 L 14.5 16.570312 L 9.9296875 12 L 14.5 7.4296875 L 13 5.9296875 z"/></svg>'   # "back" of files/static/icons.svg


def _colors(selector, look, mode):
    pairs = ";".join(f"--{k}:{v}" for k, v in zip(KEYS, COLORS[look, mode], strict=True))
    return f"{selector}{{color-scheme:{mode};{pairs}}}"


STYLE = (
    ".top a{color:inherit}.top svg{width:1em;height:1em;fill:currentColor}"   # a tablet's app: the way to the hubs is a plain link over the plain page
    "@media(max-width:760px){"
    + _colors(":root", "clean", "light") + _colors(":root.classic", "classic", "light")
    + "@media(prefers-color-scheme:dark){" + _colors(":root", "clean", "dark") + _colors(":root.classic", "classic", "dark") + "}"
    + _colors(":root.light", "clean", "light") + _colors(":root.dark", "clean", "dark") +
    ":root:lang(ar){direction:rtl}"
    "body{max-width:none;margin:0;padding:env(safe-area-inset-top,0px) env(safe-area-inset-right,0px) "
    "env(safe-area-inset-bottom,0px) env(safe-area-inset-left,0px);background:var(--background);color:var(--foreground);"
    "font-size:calc(16px*var(--s,1));-webkit-text-size-adjust:100%}"
    ".top{display:flex;align-items:center;gap:4px;min-height:52px;padding:0 16px;border-bottom:1px solid var(--border)}"
    "h1{flex:1;min-width:0;margin:0;font-size:1.125em;line-height:1.3;font-weight:600;overflow-wrap:anywhere}"
    ".top a{display:flex;align-items:center;gap:2px;min-height:44px;margin-inline-start:-10px;padding-inline:0 12px;"
    "color:var(--muted-foreground);text-decoration:none}"
    ".top a svg{width:24px;height:24px;fill:var(--foreground)}:lang(ar) .top a svg{transform:scaleX(-1)}"
    "body>p,form{margin:16px 16px 0}form{gap:8px}label{font-size:.875em;color:var(--muted-foreground)}"
    "input,button{box-sizing:border-box;width:100%;min-height:48px;padding:0 14px;border-radius:10px;-webkit-appearance:none;appearance:none}"
    "input{border:1px solid var(--input);background:var(--background);color:inherit}"
    "button{margin-top:4px;border:0;background:var(--primary);color:var(--primary-foreground);font-weight:500}"
    ":is(input,button,a):focus-visible{outline:2px solid var(--primary);outline-offset:2px}"
    ".hint{opacity:1;color:var(--muted-foreground);font-size:.875em}.hint+.hint{margin-top:8px}.warn{color:var(--destructive)}}")

# the look chosen in this browser (hub.theme, hub.textScale: js/first-paint.js, js/themes.js), before the first paint. A
# plugin's theme gives its own colours, those that are colours; nothing here is sent anywhere
SCRIPT = (
    "(()=>{const r=document.documentElement,g=(k)=>{try{return localStorage.getItem(k)}catch{return null}};try{"
    "const c=JSON.parse(g('hub.theme')||'null')||{},n={'core:classic':'classic','core:clean-light':'light','core:clean-dark':'dark'}[c.id];"
    "if(n)r.classList.add(n);"
    "else if(c.theme&&c.theme.colors&&matchMedia('(max-width:760px)').matches){r.classList.add(c.theme.dark?'dark':'light');"
    f"for(const k of {list(KEYS)!r}){{const v=c.theme.colors[k];if(typeof v==='string'&&CSS.supports('color',v))r.style.setProperty('--'+k,v)}}}}"
    "}catch{}const s=Number(g('hub.textScale'));if(s>=1&&s<=2)r.style.setProperty('--s',String(Math.max(1,s/1.0667)))})()")


def head(title, agent, t):
    """The page's parts that follow the window: (classes of <html>, what the viewport adds, a meta for the app, the header)."""
    app, switch = APP.search(agent or ""), SWITCH.search(agent or "")
    classes = " ".join((["in-app"] if app else []) + (["app-switch"] if app and switch else []))
    link = f'<a href="hub-app:hubs">{BACK}{html.escape(t("web.sidebar.app_hubs"))}</a>' if app and switch else ""
    # the page has the way to the hubs itself (mobile/PAGE-CONTRACT.md): the app adds no strip of its own
    meta = '<meta name="hub-app-switcher" content="page">' if link else ""
    return classes, ",viewport-fit=cover" if app else "", meta, f'<header class="top">{link}<h1>{html.escape(title)}</h1></header>'
