"""Settings, Schedule and "Skills and MCP" on a phone (css/phone-settings.css, js/phonerow.js): nothing wider than the
screen, a cut text opens by a press, a finger's target for what is pressed — and a window with a mouse is as it was."""
import tests  # noqa: F401 — keep the machine's settings out
import json
import re
import time
import unittest

from tests import test_phone_exits_e2e as P
from tests import test_web_e2e as E

LONG = "A map of the tiles: which region was drawn, how long it took and what is left to draw, with the errors of every layer beside it and a list of the slowest ones"
LINE = "tiles_" * 30   # nowhere to break: no space, hyphen or slash
PLUGIN = {"name": "tiles", "bundled": True, "web": "main.js", "version": "1.0.0", "description": LONG}
BROWSER = {"name": "agents", "kind": "local", "up": True, "url": "http://127.0.0.1:9230", "version": "Chrome/1", "risk": [],
           "users": [f"maps-{i}" for i in range(17)], "tool": "browser:agents"}
KIT = {"complete": True, "kit": {"at": 1.7e9, "skills": [{"name": "tiles", "source": "user"}, {"name": "styles", "source": "user"}], "mcp": []},
       "mcp_status": {}, "used": {"own": {"skill:tiles": {"tool": 3, "command": 0, "file": 0, "last": 1.7e9}},
                                  "executors": {"skill:tiles": {"tool": 12, "command": 0, "file": 0, "last": 1.7e9}}, "executors_count": 2}}
# the hub's answers with a plugin, a browser and a long line of the changes in them
FAKE = """{ const parse = JSON.parse, more = parse(%s); JSON.parse = (...a) => { const o = parse(...a);
  if (o && typeof o === 'object' && Array.isArray(o.sessions) && 'plugins' in o) { o.plugins = more.plugins; o.browsers = more.browsers; o.code = { ...o.code, changes: more.changes }; }
  return o; };
  const f = window.fetch, say = (x) => Promise.resolve(new Response(JSON.stringify(x)));
  window.fetch = (u, ...a) => String(u).includes('/api/session/kit') ? say(more.kit) : String(u).endsWith('/api/modules') ? say(more.modules) : f(u, ...a); }""" % json.dumps(json.dumps({
    "plugins": [{**PLUGIN, "name": f"tiles-{i}"} for i in range(11)]
    + [{**PLUGIN, "name": "tiles-own", "bundled": False, "source": "maps/tiles"}], "browsers": [BROWSER], "changes": [{"date": "2026-01-02", "items": [LINE]}], "kit": KIT,
    "modules": {"modules": [{"id": "browsers", "title": "Browsers", "gives": LONG, "state": "on", "section": "browsers"},
                            {"id": "log", "title": "Log", "gives": LONG, "state": "on"}], "installed": []}}))
OPEN = {"eval": "(() => { document.querySelectorAll('.set-page details').forEach((d) => { d.open = true; }); return 1; })()"}
WIDER = ("[document.querySelector('.feed').scrollWidth - document.querySelector('.feed').clientWidth,"
         " [...document.querySelectorAll('main .feed *')].filter((n) => n.getClientRects().length && n.getBoundingClientRect().right > innerWidth + 0.5).length]")
SETTLE = {"sleep": 60}   # the press is handled and drawn
MODES = [(look, width) for look in ("core:clean", "core:classic") for width in (390, 360)]


class PhoneSettings(P.PhoneExits):
    def look(self, where, look, width, *steps):
        """The values of the "eval" and box steps, in their order."""
        got = self.page_until(*self.phone(width), self.go(where, look, FAKE), *steps)
        return [g["eval"] for g in got if "eval" in g]

    def test_a_long_line_of_the_changes_stays_in_the_screen(self):
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/settings/about", look, width, {"until": "!!document.querySelector('.set-page .upd li')", "ms": 9000},
                                OPEN, SETTLE, {"eval": WIDER})
                self.assertEqual(got[-1], [0, 0], got)

    def test_a_plugin_row_shows_two_lines_and_opens_by_a_press(self):
        state = """(() => { const r = document.querySelector('.plugin-row'), w = r.querySelector('.plugin-what'), b = r.querySelector('.plugin-actions');
          return { lines: Math.round(w.clientHeight / parseFloat(getComputedStyle(w).lineHeight)), whole: w.scrollHeight <= w.clientHeight + 1,
            edge: Math.round(r.getBoundingClientRect().right - b.lastElementChild.getBoundingClientRect().right), on: r.querySelector('.switch').checked,
            said: r.querySelector('.plugin-open')?.getAttribute('aria-expanded') }; })()"""
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/settings/plugins", look, width, {"until": "!!document.querySelector('.plugin-row .plugin-what')", "ms": 9000},
                                {"eval": state}, self.box(".plugin-row .switch"), {"tap": ".plugin-row .plugin-what"}, SETTLE, {"eval": state},
                                {"tap": ".plugin-row .plugin-open"}, SETTLE, {"eval": state})
                shut, sw, opened, again = got
                self.assertEqual((shut["lines"], shut["whole"], shut["said"]), (2, False, "false"), got)
                self.assertLessEqual(shut["edge"], 1, got)                    # no empty strip after the switch
                self.assertGreaterEqual(min(sw["w"], sw["h"]), 43, got)
                self.assertEqual((opened["whole"], opened["said"], opened["on"]), (True, "true", True), got)
                self.assertEqual(again, shut, got)

    def test_a_plugin_in_the_fold_of_the_rest_opens_too(self):
        got = self.look("#/settings/plugins", "core:clean", 390, {"until": "!!document.querySelector('.plugin-rest')", "ms": 9000},
                        {"eval": "(() => { document.querySelector('.plugin-rest').open = true; const r = document.querySelector('.plugin-rest .plugin-row:last-child');"
                                 " r.scrollIntoView({ block: 'center' }); return 1; })()"}, SETTLE,
                        {"tap": ".plugin-rest .plugin-row:last-child .plugin-what"}, SETTLE, {"eval": "document.querySelector('.plugin-rest .plugin-row:last-child').hasAttribute('data-open')"})
        self.assertTrue(got[-1], got)

    def test_a_press_that_closes_the_menu_of_a_row_does_not_open_the_row(self):
        state = "(() => { const r = document.querySelector('.plugin-rest .plugin-row:last-child'); return [r.querySelector('.sp-menu').open, r.hasAttribute('data-open')]; })()"
        got = self.look("#/settings/plugins", "core:clean", 390, {"until": "!!document.querySelector('.plugin-rest .sp-menu')", "ms": 9000},
                        {"eval": "(() => { document.querySelector('.plugin-rest').open = true; const r = document.querySelector('.plugin-rest .plugin-row:last-child');"
                                 " r.scrollIntoView({ block: 'center' }); return 1; })()"}, SETTLE,
                        {"tap": ".plugin-rest .plugin-row:last-child .sp-menu > summary"}, SETTLE, {"eval": state}, {"tap": ".plugin-rest .plugin-row:last-child .plugin-title"}, SETTLE, {"eval": state},
                        {"tap": ".plugin-rest .plugin-row:last-child .plugin-title"}, SETTLE, {"eval": state})
        self.assertEqual(got[1:], [[True, False], [False, False], [False, True]], got)

    def test_a_module_with_no_setup_has_one_chevron_and_one_line(self):
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/settings/modules", look, width, {"until": "!!document.querySelector('.mod-quiet')", "ms": 9000},
                                {"eval": "(() => { document.querySelector('.mod-quiet').open = true; const s = document.querySelector('.mod-quiet .mod-item > summary');"
                                         " return [getComputedStyle(s, '::after').content, getComputedStyle(s).borderTopWidth]; })()"})
                self.assertEqual(got[-1], ["none", "0px"], got)

    def test_a_browser_counts_its_sessions_and_the_setup_is_a_row(self):
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/settings/modules", look, width, {"until": "!!document.querySelector('.mod-item')", "ms": 9000},
                                {"eval": "getComputedStyle(document.querySelector('.mod-line')).webkitLineClamp"},
                                {"eval": "document.querySelectorAll('.mod-item, .mod-item .mod-body > details').forEach((d) => { d.open = true; }), 1"},
                                {"until": "!!document.querySelector('.brow')?.getClientRects().length", "ms": 3000},
                                {"eval": "[document.querySelector('.brow-users > summary')?.textContent, !!document.querySelector('.brow a[href]')?.checkVisibility(),"
                                         " ...[...document.querySelectorAll('.mod-body > details:not(.sp-fold) > summary, .brow-users > summary')].map((n) => n.getBoundingClientRect())"
                                         ".flatMap((r) => [r.height >= 44, r.width >= document.querySelector('.mod-body').clientWidth - 1])]"}, {"eval": WIDER})
                self.assertEqual(got[0], "2", got)
                self.assertEqual(got[-2], ["Connected: 17 sessions", False, True, True, True, True], got)
                self.assertEqual(got[-1], [0, 0], got)

    def test_the_stopped_clock_is_one_line_a_press_shows_whole(self):
        self.ev("schedule.added", "tiles", id="tiles", session="maps", prompt="Check the tiles", at=time.time() + 3600, **self.OWNER)
        pill = "(() => { const p = document.querySelector('main > .head > .pill'), h = p.parentElement; return [p.scrollWidth > p.clientWidth, h.clientHeight < 80, getComputedStyle(p).display]; })()"
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/schedule", look, width, {"until": "!!document.querySelector('main > .head > .pill')", "ms": 9000},
                                {"eval": pill}, {"tap": "main > .head > .pill"}, SETTLE, {"eval": pill})
                self.assertEqual((got[0], got[-1][0]), ([True, True, "block"], False), got)

    def test_the_calls_of_a_skill_are_named(self):
        for look, width in MODES:
            with self.subTest(look=look, width=width):
                got = self.look("#/kit/maps", look, width, {"until": "!!document.querySelector('.kit-row')", "ms": 9000},
                                {"eval": "[...document.querySelectorAll('.kit-row')].map((r) => r.innerText.replace(/\\s+/g, ' ').trim())"})
                used, never = got[-1]
                self.assertIn("3 calls Its executors: 12", used, got)
                self.assertTrue(never.endswith("Never") and "—" not in never, got)

    def test_a_window_with_a_mouse_has_none_of_it(self):
        """Wide or as narrow as a phone: the description is one line, no chevron, a press on the row does nothing."""
        for size in ([1300, 900], [390, 844]):
            with self.subTest(size=size):
                got = self.page_until({"size": size}, {"touch": False}, {"safe": None}, {"go": "about:blank", "look": None},
                                      {**self.go("#/settings/plugins"), "init": FAKE},
                                      {"until": "!!document.querySelector('.plugin-row .plugin-what')", "ms": 9000},
                                      {"mclick": ".plugin-row .plugin-what"},
                                      {"eval": "[getComputedStyle(document.querySelector('.plugin-what')).whiteSpace, getComputedStyle(document.querySelector('.plugin-open')).display,"
                                               " document.querySelector('.plugin-row').hasAttribute('data-open')]"})
                self.assertEqual(got[-1]["eval"], ["nowrap", "none", False], got)


def load_tests(loader, standard, pattern):
    """Only its own tests: the class inherits the page's whole suite, which runs in tests.test_web_e2e."""
    return unittest.TestSuite(PhoneSettings(n) for n in PhoneSettings.__dict__ if re.match("test", n))


if __name__ == "__main__":
    unittest.main()
