"""The phone app: whatever opens over a chat or in its place has a way out that is seen and pressed with a finger.

The app has no address bar and no "back" of a browser: a screen without a button of its own could be left only by a gesture.
Here the page runs as in the app's window (the User-Agent mark, the safe area of a phone with a notch)."""
import tests  # noqa: F401 — keep the machine's settings out
import json
import re
import unittest

from tests import test_web_e2e as E

APP = ("{ const u = navigator.userAgent + ' AgentsHub/1.0 (iOS) AgentsHubSwitch/1';"
       " Object.defineProperty(Navigator.prototype, 'userAgent', { get: () => u }); }")
TOP, BOTTOM = 47, 34
# the page's crossfade from one screen to another is over: while it runs, a press lands on the picture of the screen
STILL = "!document.documentElement.matches(':active-view-transition') && !document.documentElement.classList.contains('vt-pane')"
# a button's box and how much of it a finger's tap gets (a grid of points), its hit area counted from the middle
BOX = """((s) => { const n = [...document.querySelectorAll(s)].find((x) => x.getClientRects().length); if (!n) return null;
  const r = n.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
  const mine = (a, b) => { const e = document.elementFromPoint(a, b); return !!e && (n === e || n.contains(e)); };
  let w = 0, h = 0; for (let i = -21.5; i <= 21.5; i += 1) { w += mine(x + i, y); h += mine(x, y + i); }
  return { w, h, top: r.top, bottom: innerHeight - r.bottom }; })(%s)"""


def usage_data():
    """An answer of /api/usage like a busy hub's: many sessions, long names, big sums, dollars and tokens."""
    names = [f"search-index-rebuild-nightly-of-every-region-{i}" if i % 2 else f"maps-{i}" for i in range(24)]
    text = "Checked https://example.com/a/very/long/address/without/any/break/in/it/at/all/of/the/report.html"

    def part(unit, k):
        by = {n: k * 9000 / (i + 1) for i, n in enumerate(names)}
        win = {"used": .84, "resets": 1.9e9, "at_reset": .97, "rate_h": 21.4, "total": 31840 * k, "per_pct": 740 * k, "by": by}
        return {"unit": unit, "status": "ok", "windows": [{**win, "name": n} for n in ("five_hour", "seven_day", "seven_day_opus")],
                "days": [{"day": f"2026-01-0{d}", "total": sum(by.values()), "by": by} for d in range(1, 8)],
                "top": [{"session": n, "ts": 1.7e9, "ms": 2.8e6, "usd": 184 * k, "text": text} for n in names[:4]]}
    return {**part("usd", 1), "parents": {names[5]: names[0]}, "unpriced": {}, "other": part("tokens", 9000)}


class PhoneExits(E.PageInChrome):
    def setUp(self):
        super().setUp()
        self.ev("session.requested", "maps", session_id="s-maps", cwd="/w", **self.OWNER)
        self.ev("session.started", "maps", session_id="s-maps")
        self.settle()

    def go(self, where, look="core:clean", init=""):
        return {"go": f"http://127.0.0.1:{self.port}/{where}", "look": None,
                "init": f"localStorage.setItem('hub.theme', JSON.stringify({{id: '{look}'}}));" + APP + init}

    def phone(self, width=390, height=844):
        return ({"size": [width, height]}, {"touch": True}, {"safe": {"top": TOP, "bottom": BOTTOM}}, {"go": "about:blank", "look": None})

    def box(self, selector):
        return {"eval": BOX % json.dumps(selector)}

    def fits(self, box, got):
        """The button is there, a finger's 44 px, clear of the notch and of the home bar."""
        self.assertIsNotNone(box, got)
        self.assertGreaterEqual(min(box["w"], box["h"]), 43, got)
        self.assertGreaterEqual(box["top"], TOP, got)
        self.assertGreaterEqual(box["bottom"], BOTTOM, got)

    def test_every_view_of_the_menu_has_a_back_that_returns_where_it_was_opened(self):
        """"Usage" and "Flow" opened from the menu could be left only by a swipe: a view of a plugin draws only itself. The
        page puts "‹" and the title over it; a view with a back of its own ("Files") is not given a second one."""
        back = "main .btn.back, main .flib-back"
        for look in ("core:clean", "core:classic"):
            for view, own in (("usage", False), ("flow", False), ("files", True), ("nothing-here", False)):
                with self.subTest(look=look, view=view):
                    got = self.page_until(*self.phone(), self.go("#/s/maps", look), {"until": "!!document.querySelector('main .composer')", "ms": 9000},
                                          {"eval": f"location.hash = '#/x/{view}', 1"},
                                          {"until": f"!!document.querySelector('{back}')?.getClientRects().length && !document.querySelector('.composer') && {STILL}", "ms": 6000},
                                          self.box(back), {"eval": "document.querySelectorAll('main > .view-head').length"},
                                          {"tap": "main .flib-back" if own else "main > .view-head .back"},
                                          {"until": "location.hash === '#/s/maps' && !!document.querySelector('main .composer')", "ms": 5000})
                    self.fits(got[8]["eval"], got)
                    self.assertEqual(got[9]["eval"], 0 if own else 1, got)

    def test_a_browser_and_a_wide_window_get_no_header_over_a_view(self):
        browser = {**self.go("#/x/usage"), "init": ""}
        for size, go in (([390, 844], browser), ([1300, 900], browser), ([1000, 800], self.go("#/x/usage"))):
            with self.subTest(size=size, app=go is not browser):
                got = self.page_until({"size": size}, {"touch": False}, {"safe": None}, {"go": "about:blank", "look": None}, go,
                                      {"until": "!!document.querySelector('.us-title')", "ms": 9000},
                                      {"eval": "[!!document.querySelector('main > .view-head')?.getClientRects().length, !!document.querySelector('.us-title').getClientRects().length]"})
                self.assertEqual(got[-1]["eval"], [False, True], got)

    def test_usage_is_one_column_no_wider_than_the_phone(self):
        """One unbroken line (the row of periods, an address in a turn) stretched the whole page past the edge: the percent of
        a limit and the sums of sessions were off the screen."""
        fake = ("{ const f = window.fetch; window.fetch = (u, ...a) => String(u).endsWith('/api/usage') ? Promise.resolve(new Response("
                + json.dumps(json.dumps(usage_data())) + ")) : f(u, ...a); }")
        look = """JSON.stringify((() => { const v = document.querySelector('.ext-view'), all = [...v.querySelectorAll('*')].filter((n) => n.getClientRects().length);
          const past = all.filter((n) => n.getBoundingClientRect().right > innerWidth + 0.5).map((n) => n.className);
          const cut = all.filter((n) => n.matches('.us-name, .us-usd, .us-col-v, .us-win-pct, .us-tab') && n.scrollWidth > n.clientWidth + 1).map((n) => n.className);
          const small = all.filter((n) => n.matches('button, a') && n.getBoundingClientRect().height < 43.5).map((n) => n.className);
          return [v.scrollWidth - v.clientWidth, past, cut, small]; })())"""
        for theme in ("core:clean", "core:classic"):
            for width in (390, 360):
                with self.subTest(theme=theme, width=width):
                    got = self.page_until(*self.phone(width), self.go("#/x/usage", theme, fake),
                                          {"until": "document.querySelectorAll('.us-turn').length === 8", "ms": 9000}, {"eval": look})
                    self.assertEqual(json.loads(got[-1]["eval"]), [0, [], [], []], got)


def load_tests(loader, standard, pattern):
    """Only its own tests: the class inherits the page's whole suite, which runs in tests.test_web_e2e."""
    return unittest.TestSuite(PhoneExits(n) for n in PhoneExits.__dict__ if re.match("test", n))


if __name__ == "__main__":
    unittest.main()
