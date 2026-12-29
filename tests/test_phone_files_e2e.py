"""A phone's file window, its "did not open" page and the "Files" section: what the person came for is on the first screen,
the way out and the view switch are always in sight, and nothing stands past the edge."""
import tests  # noqa: F401 — keep the machine's settings out
import json
import os
import shutil
import tempfile
import unittest
from urllib.parse import quote

from tests import test_files_e2e as F
from tests import test_web_e2e as E

UA = ("{ const u = navigator.userAgent + ' AgentsHub/1.0 (%s) AgentsHubSwitch/1';"
      " Object.defineProperty(Navigator.prototype, 'userAgent', { get: () => u }); }")
LONG = "a-report-with-a-name-too-long-for-the-header-of-a-phone.md"
# what a phone's window of a file shows: the box of each thing, or null when it is not on the screen
LOOK = """(() => { const box = (s) => { const n = document.querySelector(s); if (!n || !n.checkVisibility()) return null;
  const r = n.getBoundingClientRect(); return r.width ? [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)] : null; };
  const icons = [...document.querySelectorAll('#acts > .close .icon')].map((i) => i.checkVisibility());
  return { close: box('#acts > .close'), cross: icons[0], back: icons[1], seg: box('#acts .seg'), more: box('#acts .fmore'), name: box('#crumbs .here'),
    pop: box('#fpop'), info: box('.finfo'), meta: box('#view .meta'), hub: box('#acts .to-hub'), text: box('#view .md, #view pre.src, #view .hint'),
    head: box('.fhead'), over: document.documentElement.scrollWidth - innerWidth }; })()"""


class FilesOnPhone(F.FilesInChrome):
    def setUp(self):
        super().setUp()
        for name in (LONG, "second.md"):
            with open(os.path.join(self.root, "docs", name), "w") as f:
                f.write("# Title\n\nText\n")

    def phone(self, where, *steps, app=None, width=390):
        got = self.page({"size": [width, 740]}, {"go": "about:blank"}, {"go": where, **({"init": UA % app} if app else {})},
                        {"until": "!!document.querySelector('#acts .close, .lost-in')", "ms": 8000}, *steps, {"eval": LOOK}, {"errors": 50})
        self.assertEqual([g for g in got if g.get("until") is False or g.get("errors")], [])
        return got

    def test_a_file_has_one_row_of_buttons_and_starts_right_below_it(self):
        """Before: the path, two rows of buttons with the view switch or the cross past the edge, then four lines of the
        path, the size, the date and a hint above the text."""
        for width, app in ((390, None), (360, "iOS"), (360, "Android")):
            with self.subTest(width=width, app=app):
                see = self.phone(self.url("docs/" + LONG), app=app, width=width)[-2]["eval"]
                self.assertEqual(see["over"], 0, see)
                row = [see[k] for k in ("close", "name", "seg", "more")]
                self.assertNotIn(None, row, see)
                for left, top, right, bottom in row:
                    self.assertTrue(left >= 0 and right <= width and top >= 0 and bottom <= see["head"][3], see)
                self.assertGreater(see["name"][2] - see["name"][0], 60, see)       # some of the name is read
                self.assertLess(see["head"][3], 60, see)                           # one row
                self.assertLess(see["text"][1], see["head"][3] + 20, see)          # the document right below it
                self.assertIsNone(see["meta"], see)
                self.assertIsNone(see["pop"], see)
                # an iPhone's sheet has a cross right above: here it is "‹", first in the row; elsewhere — the cross at its end
                self.assertEqual((see["back"], see["cross"]), (app == "iOS", app != "iOS"), see)
                self.assertEqual(see["close"][0] < see["name"][0], app == "iOS", see)
                self.assertGreaterEqual(min(see["close"][2] - see["close"][0], see["close"][3] - see["close"][1]), 44, see)

    def test_what_is_rare_is_under_more(self):
        opened = {"eval": "(document.querySelector('.fmore').click(), 1)"}
        got = self.phone(self.url("docs/second.md"), opened, {"eval": LOOK},
                         {"eval": "[...document.querySelectorAll('#fpop .btn')].filter((b) => b.checkVisibility()).map((b) => [b.className, b.getBoundingClientRect().height >= 44])"},
                         {"eval": "document.querySelector('.finfo').innerText"},
                         {"key": "Escape"}, {"eval": LOOK}, {"eval": "location.hash"},
                         opened, {"eval": "(document.querySelector('#fpop .prev').click(), 1)"}, {"until": "location.hash.endsWith('report.md')"}, app="iOS")
        see, rows, info, shut, where = (got[i]["eval"] for i in (5, 6, 7, 9, 10))
        self.assertTrue(see["pop"] and see["pop"][0] >= 0 and see["pop"][2] <= 390, see)
        kinds = " ".join(c for c, _ in rows)
        for want in ("prev", "next", "download"):
            self.assertIn(want, kinds, rows)
        self.assertNotIn("to-hub", kinds, rows)                                     # the app's sheet is that way itself
        self.assertTrue(all(tall for _, tall in rows), rows)
        self.assertIn("second.md", info)                                            # the whole path, the size, the date
        self.assertIsNone(shut["pop"], shut)                                        # Esc closes the menu...
        self.assertTrue(where.endswith("second.md"), where)                         # ...not the file

    def test_a_missing_file_says_so_and_has_a_way_back(self):
        """Before: the phone showed the folder without a word (the reason was in the hidden window)."""
        see = self.phone(self.url("docs/none.md"), app="iOS")[-2]["eval"]
        self.assertTrue(see["text"] and see["close"], see)
        got = self.phone(f"http://127.0.0.1:{self.port}/#/gone", {"eval": "document.querySelector('#acts .close').getAttribute('href')"}, app="iOS")
        self.assertEqual(got[-3]["eval"], "#/")                                     # a root that is no more: to the list of folders

    def test_a_wide_window_keeps_its_row(self):
        see = self.page({"size": [1300, 800]}, {"go": self.url("docs/second.md")}, {"until": "!!document.querySelector('#acts .close')", "ms": 8000}, {"eval": LOOK})[-1]["eval"]
        self.assertTrue(see["meta"] and see["hub"] and see["cross"] and see["seg"], see)
        self.assertEqual([see[k] for k in ("more", "pop", "info")], [None] * 3, see)
        self.assertFalse(see["back"], see)
        missing = self.page({"go": self.url("docs/none.md")}, {"until": "!!document.querySelector('#view .hint')", "ms": 8000}, {"eval": LOOK})[-1]["eval"]
        self.assertIsNone(missing["close"], missing)

    def test_the_words_of_a_link_that_did_not_open_are_clear_of_the_apps_bar(self):
        """The iPhone app's sheet lays its bar "Files" over the top of the page (the safe area): the heading stood under it."""
        got = self.page({"size": [390, 740]}, {"safe": {"top": 60, "bottom": 34}}, {"go": "about:blank"},
                        {"go": f"http://127.0.0.1:{self.port}/open?path=/nowhere/x.md", "init": UA % "iOS"},
                        {"until": "!!document.querySelector('.lost-in h1')", "ms": 8000},
                        {"eval": "document.querySelector('.lost-in h1').getBoundingClientRect().top"})
        self.assertGreaterEqual(got[-1]["eval"], 60 + 24, got)   # with the page's own margin, not at the very edge

    def test_a_link_that_did_not_open_is_a_page_with_a_way_out(self):
        bad = quote("/nowhere/<b>x</b>.md")
        look = {"eval": "[document.querySelector('.lost-in').innerText, [...document.querySelectorAll('.ways a')].filter((a) => a.checkVisibility()).map((a) => a.getAttribute('href')), document.querySelectorAll('.path b').length]"}
        where = f"http://127.0.0.1:{self.port}/open?path={bad}"
        text, ways, tags = self.phone(where, look)[-3]["eval"]
        self.assertIn("/nowhere/<b>x</b>.md", text)
        self.assertEqual((len(ways), ways[0], tags), (2, "/", 0))
        self.assertRegex(ways[1], r"^http://127\.0\.0\.1:\d+/$")                     # the hub's page
        self.assertEqual(self.phone(where, look, app="iOS")[-3]["eval"][1], ["/"])   # its sheet leads to the hub


class SectionOnPhone(E.PageInChrome):
    def test_the_files_are_on_the_first_screen_with_their_names(self):
        """Before: five rows of controls above the first file, and names cut in two narrow columns."""
        from tests.test_imgthumb import png
        d = tempfile.mkdtemp(prefix="library-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)   # portable: a temp folder of plain files
        self.ev("session.requested", "a", session_id="s-a", cwd=d)
        self.ev("session.started", "a", session_id="s-a")
        doc = "the-speed-of-the-map-layers-by-week.md"
        for name in ("one.png", "two.png", doc):
            if name == doc:
                with open(os.path.join(d, name), "w") as f:
                    f.write("x\n")
            else:
                png(os.path.join(d, name), 300, 500, noise=False)
            self.ev("owner.file", None, path=os.path.join(d, name), caption=name, channel="session", owner=False, sender="a")
        self.settle()
        look = """(() => { const r = (n) => { const b = n.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
          const tiles = Object.fromEntries([...document.querySelectorAll('.flib-grid > *')].map((t) => [t.querySelector('.flib-name').textContent, r(t)]));
          const name = [...document.querySelectorAll('.flib-name')].find((n) => n.textContent.endsWith('.md'));
          return { tiles, whole: name.scrollHeight <= name.clientHeight + 1 && name.scrollWidth <= name.clientWidth + 1, groups: r(document.querySelector('.flib-groups')),
            tabs: r(document.querySelector('.flib-tab')), over: document.documentElement.scrollWidth - innerWidth }; })()"""
        for width in (390, 360):
            with self.subTest(width=width):
                see = self.page({"size": [width, 740]}, {"go": "about:blank"}, {"go": f"http://127.0.0.1:{self.port}/#/x/files"},
                                {"until": "document.querySelectorAll('.flib-grid > *').length === 3 && !!document.querySelector('.flib-tab')", "ms": 15000}, {"eval": look})[-1]["eval"]
                self.assertEqual(see["over"], 0, see)
                self.assertLess(min(t[1] for t in see["tiles"].values()), 190, see)      # the title, the search, one row of filters
                self.assertLess(abs((see["groups"][1] + see["groups"][3]) - (see["tabs"][1] + see["tabs"][3])), 6, see)
                left, _, right, _ = see["tiles"][doc]
                self.assertGreater(right - left, width * .85, json.dumps(see))           # a document: the whole width
                self.assertTrue(see["whole"], see)
                one, two = see["tiles"]["one.png"], see["tiles"]["two.png"]
                self.assertEqual(one[1], two[1], see)                                    # pictures: side by side


def load_tests(loader, standard, pattern):
    """Only their own tests: the classes inherit whole suites that run in tests.test_files_e2e and tests.test_web_e2e."""
    return unittest.TestSuite(c(n) for c in (FilesOnPhone, SectionOnPhone) for n in c.__dict__ if n.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
