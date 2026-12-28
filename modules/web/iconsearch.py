"""The icon of a direction's tile (the Clean theme's picker, static/clean/dir-icons.js) from Icons8, asked for by this page server:
the page's own address policy lets it load pictures and fetch only from itself. Two fixed addresses, the free search of the Forma
Regular pack and the free PNG preview: no key, no account, a limit of time and size. Nothing leaves the machine until a person
types a word in the picker; then the word goes, the ids of what was found (their previews), and the id of the one picked.
The picked picture is kept as a file in the state folder and drawn from there: the list looks the same without the network."""
import functools
import json
import os
import re
import time
from urllib.parse import parse_qs, quote, urlsplit

from core import layout, nethttp

SEARCH = "https://search.icons8.com/api/iconsets/v5/search"
PREVIEW = "https://img.icons8.com/"
PACK = "forma-regular"
AMOUNT = 48
QUERY_MAX = 50          # the search refuses a longer word
WAIT = 15               # seconds for an answer
LIST_MAX = 1_000_000
PICTURE_MAX = 200_000   # a 96 px mono PNG is ~1 KB; anything this big is not one
PNG = b"\x89PNG\r\n\x1a\n"
KEEP = 3600   # a found list is reused for an hour: the same word typed twice is one request
UNAVAILABLE = {"error": "unavailable"}
REGISTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "clean", "icons8.json")
_found = {}


@functools.cache
def bundled():
    """The ids of the popular icons, whose files come with the theme."""
    with open(REGISTRY, encoding="utf-8") as f:
        return frozenset(json.load(f)["icons"]["directions"].values())


def _icons(raw):
    """The Forma Regular icons of an answer of the search: [{id, name}]; ValueError when it is not one."""
    answer = json.loads(raw)
    icons = answer.get("icons") if isinstance(answer, dict) else None
    if not isinstance(icons, list):
        raise ValueError("no icons in the answer")
    icons = [i for i in icons if isinstance(i, dict) and i.get("platform") == PACK]
    return [p for p in (layout.picture({"id": i.get("id"), "name": i.get("commonName") or i.get("name")}) for i in icons) if p]


def search(query, now=None):
    """(status, body): {"icons": [{"id", "name"}]}, or {"error": "unavailable"} with 502. Nothing leaves the machine for an
    empty word."""
    query = " ".join(str(query or "").split())[:QUERY_MAX]
    if not query:
        return 200, {"icons": []}
    now = time.monotonic() if now is None else now
    hit = _found.get(query.lower())
    if hit and now - hit[0] < KEEP:
        return 200, {"icons": hit[1]}
    url = f"{SEARCH}?term={quote(query, safe='')}&platform={PACK}&amount={AMOUNT}"
    try:
        status, _, raw = nethttp.request("GET", url, None, {"Accept": "application/json"}, WAIT, LIST_MAX)
        if status != 200:
            return 502, UNAVAILABLE
        out = _icons(raw)
    except (OSError, ValueError):
        return 502, UNAVAILABLE
    if len(_found) > 64:
        _found.clear()
    _found[query.lower()] = (now, out)
    return 200, {"icons": out}


def _file(state_dir, icon_id):
    return os.path.join(state_dir, "icons8", f"{icon_id}.png")


def _png(data):
    return data if data.startswith(PNG) and len(data) <= PICTURE_MAX else None


def _kept(state_dir, icon_id):
    try:
        with open(_file(state_dir, icon_id), "rb") as f:
            return _png(f.read(PICTURE_MAX + 1))
    except OSError:
        return None


def picture(state_dir, icon_id):
    """The PNG of an icon: the kept file, else from Icons8 (not kept: a preview in the picker); None — not to be had."""
    if not layout.picture({"id": icon_id}):
        return None
    data = _kept(state_dir, icon_id)
    if data:
        return data
    try:
        status, _, data = nethttp.request("GET", f"{PREVIEW}?id={icon_id}&format=png&size=96", None, None, WAIT, PICTURE_MAX + 1)
    except OSError:
        return None
    return _png(data) if status == 200 else None


def keep(state_dir, icon_id):
    """The picked picture is a file on this machine: it came with the theme, was kept before, or is fetched and kept now."""
    if icon_id in bundled() or _kept(state_dir, icon_id):
        return True
    data, path = picture(state_dir, icon_id), _file(state_dir, icon_id)
    if not data:
        return False
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def choose(web, name, body):
    """POST /api/session/icon: {icon} — the session's emoji (empty: removed); {picture: {id, name} | null} — the picture of a
    direction's tile, its emoji stays as it is: Classic, Telegram, plugins and an earlier core show it."""
    if "picture" not in body:
        return web.put_decided("session.iconed", name, {"icon": body.get("icon") or None})
    pic = body["picture"]
    if pic is not None:
        pic = layout.picture(pic)
        if not pic:
            return 400, "not a picture of an icon"
        if not keep(web.state_dir, pic["id"]):
            return 502, web.t("web.clean.dir_icon_unsaved")
    own = (web.tail.reader.state["sessions"].get(name) or {}).get("own_icon")
    return web.put_decided("session.iconed", name, {"icon": own, "picture": pic})


def _asked(handler, key):
    return (parse_qs(urlsplit(handler.path).query).get(key) or [""])[0]


def search_route(web, handler):
    """GET /api/icons/search?q=<word>"""
    code, body = search(_asked(handler, "q"))
    return code, json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def picture_route(web, handler):
    """GET /api/icons/picture?id=<id>: an icon's PNG never changes"""
    data = picture(web.state_dir, _asked(handler, "id"))
    if data:
        return 200, data, "image/png", "private, max-age=31536000, immutable"
    return 502, json.dumps(UNAVAILABLE)
