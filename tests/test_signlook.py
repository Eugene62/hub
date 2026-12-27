"""The sign-in page on a phone (modules/web/signlook.py): the hub's header, the theme, the app's way to its list of hubs."""
import tests  # noqa: F401 — keep the machine's settings out
import os
import re
import unittest

from modules.web import signlook
from tests import test_pagepass as P

STATIC = os.path.join(P.ROOT, "modules", "web", "static")
IOS = "Mozilla/5.0 AgentsHub/1.0 (iOS) AgentsHubSwitch/1"


def block(css, start):
    """{name: value} of the declarations after `start` to the brace that closes them; a var(--x) is followed."""
    at = css.index(start) + len(start)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", css[at:css.index("}", at)]))


class Look(P.PageServer):
    def form(self, agent):
        return self.req("GET", "/", {"User-Agent": agent})[2].decode()

    def test_the_app_has_a_way_to_its_hubs_and_a_browser_has_none(self):
        self.set()
        page = self.form(IOS)
        self.assertIn('href="hub-app:hubs"', page)
        self.assertIn('class="in-app app-switch"', page)
        self.assertIn('name="hub-app-switcher" content="page"', page)   # the app adds no strip of its own
        self.assertIn("viewport-fit=cover", page)
        page = self.form("Mozilla/5.0 Safari/604.1")
        for mark in ("hub-app", "in-app", "viewport-fit"):
            self.assertNotIn(mark, page)
        self.assertIn("in-app", self.form("Mozilla/5.0 AgentsHub/1.0 (Android)"))
        self.assertNotIn("hub-app:hubs", self.form("Mozilla/5.0 AgentsHub/1.0 (Android)"))   # an app that does not take the link

    def test_the_page_asks_for_nothing_but_the_form(self):
        self.set()
        page = self.form(IOS)
        for mark in ("/static/", "src=", "url(", "fetch("):   # before the sign-in the server gives no file
            self.assertNotIn(mark, page)
        self.assertIn('<form method="post" action="/signin">', page)

    def test_the_colours_are_the_page_s(self):
        with open(os.path.join(STATIC, "clean", "palette.css"), encoding="utf-8") as f:
            clean = f.read()
        with open(os.path.join(STATIC, "css", "tokens.css"), encoding="utf-8") as f:
            tokens = f.read()
        light = block(tokens, ":root {\n  color-scheme: light;")
        dark = {**light, **block(tokens, ':root:not([data-theme="light"]) {')}
        want = {("clean", "light"): block(clean, ":root.th-clean {"), ("clean", "dark"): block(clean, ":root.th-clean.th-clean-dark {"),
                ("classic", "light"): light, ("classic", "dark"): dark}
        for look, names in want.items():
            for key, have in zip(signlook.KEYS, signlook.COLORS[look], strict=True):
                value = names[key]
                while value.startswith("var("):
                    value = names[value[6:-1]]
                self.assertEqual(value, have, (look, key))


def load_tests(loader, standard, pattern):
    """Only its own tests: the class inherits the page server's, which run in tests.test_pagepass."""
    return unittest.TestSuite(Look(n) for n in Look.__dict__ if n.startswith("test_"))


if __name__ == "__main__":
    unittest.main()
