"""The phone app: whatever opens over a chat or in its place has a way out that is seen and pressed with a finger.

The app has no address bar and no "back" of a browser: a screen without a button of its own could be left only by a gesture.
Here the page runs as in the app's window (the User-Agent mark, the safe area of a phone with a notch)."""
import tests  # noqa: F401 — keep the machine's settings out
import http.client
import json
import os
import re
import shutil
import unittest
from urllib.parse import quote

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

    def test_the_header_follows_a_view_registered_again(self):
        """A plugin changes its open view by registering it again: the header says the new title at once, and goes when the
        view now draws a back of its own (and comes back when it does not)."""
        add = lambda more: {"eval": "import('/static/js/ext.js').then((m) => m.registerBuiltIn('core:clean', '/static/clean/', (hub) => hub.addView("
                                    "{ id: 'inbox', render(r) { r.textContent = 'letters'; }, %s }))), 1" % more}
        head = lambda want: {"until": f"(document.querySelector('main > .view-head h2')?.textContent ?? null) === {json.dumps(want)}", "ms": 4000}
        got = self.page_until(*self.phone(), self.go("#/s/maps"), {"until": "!!document.querySelector('main .composer')", "ms": 9000}, add("title: 'Inbox'"),
                              {"eval": "location.hash = '#/x/inbox', 1"}, head("Inbox"), add("title: 'Inbox: work'"), head("Inbox: work"),
                              add("title: 'Inbox', ownBack: true"), head(None), add("title: 'Inbox'"), head("Inbox"),
                              {"eval": "document.querySelector('main > .ext-view').textContent"})
        self.assertEqual(got[-1]["eval"], "letters")

    def test_a_browser_and_a_wide_window_get_no_header_over_a_view(self):
        browser = {**self.go("#/x/usage"), "init": ""}
        for size, go in (([390, 844], browser), ([1300, 900], browser), ([1000, 800], self.go("#/x/usage"))):
            with self.subTest(size=size, app=go is not browser):
                got = self.page_until({"size": size}, {"touch": False}, {"safe": None}, {"go": "about:blank", "look": None}, go,
                                      {"until": "!!document.querySelector('.us-title')", "ms": 9000},
                                      {"eval": "[!!document.querySelector('main > .view-head')?.getClientRects().length, !!document.querySelector('.us-title').getClientRects().length]"})
                self.assertEqual(got[-1]["eval"], [False, True], got)

    def test_usage_on_a_phone_shows_every_limit_and_the_days_on_the_first_screen(self):
        """One unbroken line (the row of periods, an address in a turn) stretched the whole page past the edge: the percent of
        a limit and the sums of sessions were off the screen. Now a layout of its own: all the limits and the chart fit the
        first screen, eight sessions until "Show all", a row leads to its session, the periods are one line."""
        fake = ("{ const f = window.fetch; window.fetch = (u, ...a) => String(u).endsWith('/api/usage') ? Promise.resolve(new Response("
                + json.dumps(json.dumps(usage_data())) + ")) : f(u, ...a); }")
        look = """JSON.stringify((() => { const v = document.querySelector('.ext-view'), seen = (n) => n.getClientRects().length, all = [...v.querySelectorAll('*')].filter(seen);
          const past = all.filter((n) => !n.closest('.us-tabs') && n.getBoundingClientRect().right > innerWidth + 0.5).map((n) => n.className);
          const cut = all.filter((n) => n.matches('.us-usd, .us-share, .us-col-v, .us-lim-p, .us-lim-n') && n.scrollWidth > n.clientWidth + 1).map((n) => n.className);
          const lims = [...v.querySelectorAll('.us-lim')], days = v.querySelector('.us-days').getBoundingClientRect(), tabs = v.querySelector('.us-tabs').getBoundingClientRect();
          return { wide: v.scrollWidth - v.clientWidth, past, cut, lims: lims.length, over: lims.filter((n) => n.getBoundingClientRect().bottom > days.top).length,
            days: days.bottom <= innerHeight - 34, tabs: tabs.height < 60, rows: v.querySelector('.us-sess').querySelectorAll('.us-prow').length }; })())"""
        for theme in ("core:clean", "core:classic"):
            for width in (390, 360):
                with self.subTest(theme=theme, width=width):
                    got = self.page_until(*self.phone(width), self.go("#/x/usage", theme, fake),
                                          {"until": "document.querySelectorAll('.us-pturn').length === 8", "ms": 9000}, {"eval": look},
                                          {"eval": "document.querySelector('.us-all').click(), document.querySelector('.us-sess').querySelectorAll('.us-prow').length"},
                                          {"eval": "document.querySelector('.us-kids').click(), document.querySelectorAll('.us-psub').length"},
                                          {"eval": "document.querySelector('.us-prow').scrollIntoView({ block: 'center' }), 1"}, {"sleep": 100},
                                          {"tap": ".us-prow", "left": 300}, {"until": "location.hash === '#/s/maps-0'", "ms": 4000})
                    self.assertEqual(json.loads(got[6]["eval"]), {"wide": 0, "past": [], "cut": [], "lims": 6, "over": 0, "days": True, "tabs": True, "rows": 8}, got)
                    self.assertEqual([got[7]["eval"], got[8]["eval"]], [23, 2], got)   # one of the 24 is an executor of another; opened — the session itself and it

    def files(self):
        """A picture and a video a session sent, and a card about them: its "Files" name both."""
        from tests.test_files_e2e import CLIP, png
        folder = os.path.join(self.state, "attachments", "a1")
        os.makedirs(folder)
        png(os.path.join(folder, "after.png"), 300, 200)
        shutil.copy(CLIP, os.path.join(folder, "demo.webm"))
        by = {"channel": "session", "owner": False, "sender": "maps"}
        m = self.j.append("message.received", None, {"to": "maps", "text": "show it", **self.OWNER})
        self.ev("turn.started", "maps", marker=f"m{m['seq']}")
        for name in ("after.png", "demo.webm"):
            self.ev("owner.file", None, path=os.path.join(folder, name), caption=None, **by)
        self.ev("permission.requested", "maps", request_id="r1", tool="AskUserQuestion", interactive=True, input={"questions": [
            {"question": "Which one?", "multiSelect": False, "options": [{"label": "One", "description": "a"}, {"label": "Two", "description": "b"}]}]})
        self.settle()

    def test_a_file_from_a_cards_list_opens_over_the_chat_not_in_its_place(self):
        """A picture's and a video's link went to the page's own address of the file: the app loaded the bare file in place of
        the hub, with nothing to press. Both open in the page's viewer; its link takes the file itself."""
        self.files()
        opened = "[!!document.querySelector('.lightbox:not([hidden])'), !!document.querySelector('.lb-media video'), document.querySelector('a.lb-open')?.hasAttribute('download'), location.pathname]"
        for name, video in (("after.png", False), ("demo.webm", True)):
            with self.subTest(name):
                got = self.page_until(*self.phone(), self.go("#/s/maps"), {"until": "document.querySelectorAll('.card .ask-results li a').length === 2", "ms": 9000},
                                      {"eval": f"[...document.querySelectorAll('.card .ask-results li a')].find((a) => a.textContent === '{name}').click(), {opened}"},
                                      self.box(".lb-close"), {"tap": ".lb-close"}, {"until": "document.querySelector('.lightbox').hidden && !document.querySelector('.lb-media video')", "ms": 3000},
                                      {"eval": "location.hash"})
                self.assertEqual(got[6]["eval"], [True, video, True, "/"], got)
                self.fits(got[7]["eval"], got)
                self.assertEqual(got[-1]["eval"], "#/s/maps", got)
        for tail, kind in (("", "inline"), ("&download=1", "attachment")):   # "Download": the answer itself says a file and its name
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            c.request("GET", "/api/file?path=" + quote(os.path.join(self.state, "attachments", "a1", "after.png")) + tail)
            said = c.getresponse().getheader("Content-Disposition")
            c.close()
            self.assertTrue(said.startswith(kind) and "after.png" in said, said)

    def test_what_opens_over_the_page_is_closed_by_a_button_in_sight(self):
        """The viewer of the "Files" view and a secret's window had their cross under the notch; "Away" with many deputies was
        taller than the screen, its "Cancel" a scroll away."""
        self.files()
        tall = "(() => { const d = document.querySelector('.away-dlg form'), p = document.createElement('div'); p.style.height = '1500px'; d.insertBefore(p, d.querySelector('.btns')); return 1; })()"
        cases = (("#/x/files", [{"until": "!!document.querySelector('.flib-grid img')", "ms": 9000}, {"eval": "document.querySelector('.flib-grid img').click(), 1"}], ".flib-vx", "!document.getElementById('flib-viewer')"),
                 ("#/settings/secrets", [{"until": "!!document.querySelector('.sec-add')", "ms": 9000}, {"eval": "document.querySelector('.sec-add').click(), 1"}], ".sec-dlg-close", "!document.querySelector('dialog[open]')"),
                 ("#/sessions", [{"eval": "document.querySelector('.away-nav').click(), 1"}, {"eval": tall}], ".away-dlg .btns .btn", "!document.querySelector('dialog[open]')"))
        for look in ("core:clean", "core:classic"):
            for where, steps, button, gone in cases:
                with self.subTest(look=look, button=button):
                    got = self.page_until(*self.phone(), self.go(where, look), {"until": "document.documentElement.dataset.hubState === 'ok'", "ms": 9000}, *steps,
                                          {"until": f"!!document.querySelector('{button}')?.getClientRects().length", "ms": 4000}, {"sleep": 500}, self.box(button), {"tap": button}, {"until": gone, "ms": 3000})
                    self.fits(got[-3]["eval"], got)

    def test_on_its_side_a_phone_shows_the_way_out_of_a_dialog_and_of_settings(self):
        """844 × 390: "Away" was taller than the window again, and the sections of Settings, scrolled to the chosen one, took
        "All sessions" off the screen."""
        cases = (("#/sessions", [{"eval": "document.querySelector('.away-nav').click(), 1"}], ".away-dlg .btns .btn", "!document.querySelector('dialog[open]')"),
                 ("#/settings/theme", [], ".setnav-back", "!location.hash.startsWith('#/settings')"))
        for look in ("core:clean", "core:classic"):
            for where, steps, button, gone in cases:
                with self.subTest(look=look, button=button):
                    got = self.page_until({"size": [844, 390]}, {"touch": True}, {"safe": {"left": 47, "right": 47, "bottom": 21}}, {"go": "about:blank", "look": None}, self.go(where, look),
                                          {"until": "document.documentElement.dataset.hubState === 'ok'", "ms": 9000}, *steps, {"until": f"!!document.querySelector('{button}')?.getClientRects().length", "ms": 4000}, {"sleep": 500},
                                          self.box(button), {"tap": button}, {"until": gone, "ms": 3000})
                    box = got[-3]["eval"]
                    self.assertGreaterEqual(min(box["w"], box["h"]), 43, got)
                    self.assertGreaterEqual(min(box["top"], box["bottom"]), 0, got)

    def test_a_board_of_the_phone_app_shows_its_way_back_to_the_feed_and_covers_nothing(self):
        from unittest import mock
        root = os.path.join(self.state, "directions")
        os.makedirs(os.path.join(root, "maps", "backlog", "tasks"))
        for i in range(1, 9):
            with open(os.path.join(root, "maps", "backlog", "tasks", f"task-{i}.md"), "w") as f:
                f.write(f"---\nid: TASK-{i}\ntitle: 'Slice {i}'\nstatus: To Do\n---\n\n## Description\n\nDetails {i}\n")
        env = mock.patch.dict(os.environ, {"HUB_DIRECTIONS": root})
        env.start()
        self.addCleanup(env.stop)
        self.j.append("task.backlog", None, {"slug": "maps", "channel": "session", "owner": False, "sender": "maps"})
        self.settle()
        switch = "main > .head .clean-board button:first-child"
        got = self.page_until(*self.phone(), self.go("#/board/maps"), {"until": f"!!document.querySelector('.board-card') && !!document.querySelector('{switch}') && {STILL}", "ms": 9000}, {"sleep": 300},
                              self.box(switch), {"eval": "document.querySelector('.boards-body > :first-child').getBoundingClientRect().top >= document.querySelector('.clean-board').getBoundingClientRect().bottom"},
                              {"tap": switch}, {"until": "!document.querySelector('.boards-body') && !!document.querySelector('main .feed')", "ms": 4000})
        self.fits(got[7]["eval"], got)
        self.assertTrue(got[8]["eval"], got)

    def test_a_views_own_heading_is_not_said_twice_and_small_buttons_take_a_finger(self):
        add = ("import('/static/js/ext.js').then((m) => m.registerBuiltIn('core:clean', '/static/clean/', (hub) => hub.addView({ id: 'inbox', title: 'Inbox',"
               " render(r) { if (r.firstChild) return; r.innerHTML = '<h1>Inbox</h1><p>letters</p><h2>Today</h2><button class=\"btn small\">Reply</button>'; } }))), 1")
        got = self.page_until(*self.phone(), self.go("#/s/maps"), {"until": "!!document.querySelector('main .composer')", "ms": 9000}, {"eval": add},
                              {"eval": "location.hash = '#/x/inbox', 1"}, {"until": f"!!document.querySelector('main > .view-head') && {STILL}", "ms": 4000}, {"sleep": 200},
                              {"eval": "[...document.querySelectorAll('.ext-view :is(h1, h2)')].filter((h) => h.getClientRects().length).map((h) => h.textContent)"},
                              self.box(".ext-view .btn.small"))
        self.assertEqual(got[-2]["eval"], ["Today"], got)
        self.fits({**got[-1]["eval"], "w": 44}, got)
        # the same words deep in the view are its own, though it was redrawn off the screen
        redraw = ("(() => { const r = window.__view; r.innerHTML = '<h1>Inbox</h1><p style=height:900px></p><h2>Inbox</h2>'; return r.isConnected; })()")
        got = self.page_until(*self.phone()[:3], {"eval": "window.__view = document.querySelector('.ext-view'), location.hash = '#/s/maps', 1"},
                              {"until": "!!document.querySelector('main .composer')", "ms": 5000}, {"eval": redraw}, {"sleep": 100},
                              {"eval": "location.hash = '#/x/inbox', 1"}, {"until": "window.__view.isConnected", "ms": 4000}, {"sleep": 300},
                              {"eval": "[...document.querySelectorAll('.ext-view :is(h1, h2)')].map((h) => !!h.getClientRects().length)"})
        self.assertFalse(got[5]["eval"], got)   # redrawn while off the screen
        self.assertEqual(got[-1]["eval"], [False, True], got)


def load_tests(loader, standard, pattern):
    """Only its own tests: the class inherits the page's whole suite, which runs in tests.test_web_e2e."""
    return unittest.TestSuite(PhoneExits(n) for n in PhoneExits.__dict__ if re.match("test", n))


if __name__ == "__main__":
    unittest.main()
