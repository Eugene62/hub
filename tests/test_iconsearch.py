"""The icon of a direction (modules/web/iconsearch.py): the page may load pictures and fetch only from its own address, so the
search of the Forma Regular pack and the pictures go through the page server. What leaves the machine is the word a person typed and
the ids of the pictures, nothing else (no key, no cookie, no hub data); the picked picture is a file of the hub, drawn without the
network. Nobody is reached here: every request is a stub."""
import tests  # noqa: F401 — keep the machine's settings out
import json
import os
import tempfile
import unittest
from unittest import mock

import platforms
from modules.web import iconsearch
from tests import test_web

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40


def found(*icons):
    return 200, {}, json.dumps({"icons": list(icons)}).encode()


def icon(i, name, platform="forma-regular"):
    return {"id": i, "name": name.title(), "commonName": name, "platform": platform}


class Search(unittest.TestCase):
    def setUp(self):
        iconsearch._found.clear()

    def test_the_pack_is_asked_for_a_word_and_only_its_icons_are_kept(self):
        with mock.patch("core.nethttp.request", return_value=found(
                icon("aaaaaaaaaaaa", "rocket"), icon("bbbbbbbbbbbb", "rocket-3d", "color"), icon("../x", "bad"),
                icon("cccccccccccc", "launch"), {"id": 5}, "text")) as ask:
            status, body = iconsearch.search("  space   rocket ")
        self.assertEqual(status, 200)
        self.assertEqual(body["icons"], [{"id": "aaaaaaaaaaaa", "name": "rocket"}, {"id": "cccccccccccc", "name": "launch"}])
        url = ask.call_args.args[1]
        self.assertTrue(url.startswith("https://search.icons8.com/"), url)
        self.assertIn("term=space%20rocket", url)
        self.assertIn("platform=forma-regular", url)
        self.assertEqual(ask.call_args.args[3], {"Accept": "application/json"}, "no key, no cookie: a bare request")
        self.assertEqual(ask.call_args.args[4:], (iconsearch.WAIT, iconsearch.LIST_MAX), "a limit of time and of size")

    def test_an_empty_word_asks_nobody_and_a_long_one_is_cut(self):
        with mock.patch("core.nethttp.request", return_value=found()) as ask:
            self.assertEqual(iconsearch.search("   "), (200, {"icons": []}))
            self.assertEqual(iconsearch.search(None), (200, {"icons": []}))
            ask.assert_not_called()
            iconsearch.search("x" * 500)
        self.assertEqual(ask.call_args.args[1].count("x"), 50, "the search answers 400 to a longer one, and the picker blamed the connection")

    def test_the_same_word_is_one_request_for_an_hour(self):
        with mock.patch("core.nethttp.request", return_value=found(icon("aaaaaaaaaaaa", "rocket"))) as ask:
            iconsearch.search("Rocket", now=0)
            iconsearch.search("rocket", now=iconsearch.KEEP - 1)
            self.assertEqual(ask.call_count, 1)
            iconsearch.search("rocket", now=iconsearch.KEEP + 1)
            self.assertEqual(ask.call_count, 2)

    def test_a_failure_is_a_502_and_is_not_remembered(self):
        for outcome in (OSError("down"), (500, {}, b"oops"), (200, {}, b"not json"), (200, {}, b'{"icons": 3}'), (200, {}, b"[1]")):
            with mock.patch("core.nethttp.request", **({"side_effect": outcome} if isinstance(outcome, OSError) else {"return_value": outcome})):
                self.assertEqual(iconsearch.search("rocket"), (502, {"error": "unavailable"}), repr(outcome))
        with mock.patch("core.nethttp.request", return_value=found(icon("aaaaaaaaaaaa", "rocket"))):
            self.assertEqual(iconsearch.search("rocket")[0], 200, "the next try asks again")


class Picture(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="hub-icons-")
        self.addCleanup(platforms.current.rmtree, self.state)
        self.kept = os.path.join(self.state, "icons8")

    def test_a_preview_is_fetched_with_limits_and_leaves_no_file(self):
        with mock.patch("core.nethttp.request", return_value=(200, {}, PNG)) as ask:
            self.assertEqual(iconsearch.picture(self.state, "aaaaaaaaaaaa"), PNG)
        self.assertTrue(ask.call_args.args[1].startswith("https://img.icons8.com/?id=aaaaaaaaaaaa&format=png"))
        self.assertEqual(ask.call_args.args[4:], (iconsearch.WAIT, iconsearch.PICTURE_MAX + 1))
        self.assertFalse(os.path.exists(self.kept))

    def test_the_picked_one_is_kept_once_and_drawn_without_the_network(self):
        with mock.patch("core.nethttp.request", return_value=(200, {}, PNG)) as ask:
            self.assertTrue(iconsearch.keep(self.state, "aaaaaaaaaaaa"))
            self.assertTrue(iconsearch.keep(self.state, "aaaaaaaaaaaa"))
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(os.listdir(self.kept), ["aaaaaaaaaaaa.png"], "no half-written file left")
        with mock.patch("core.nethttp.request", side_effect=OSError("down")) as ask:
            self.assertEqual(iconsearch.picture(self.state, "aaaaaaaaaaaa"), PNG)
            ask.assert_not_called()

    def test_a_popular_icon_needs_neither_the_network_nor_a_file(self):
        with mock.patch("core.nethttp.request", side_effect=OSError("down")) as ask:
            self.assertTrue(iconsearch.keep(self.state, sorted(iconsearch.bundled())[0]))
            ask.assert_not_called()
        self.assertFalse(os.path.exists(self.kept))

    def test_what_is_not_an_id_or_not_a_picture_is_not_served_or_kept(self):
        with mock.patch("core.nethttp.request") as ask:
            for bad in ("../x", "a/b", "aaaaaa/aaaaa", "../aaaaaaaaa", "..aaaaaaaaaa", "aaaaaaaa.png", "aaaaaa\\aaaaa", "short", "", None, "x" * 40, "aaaa aaaaaaaa", "aaaaaaaaaaaa\n"):
                self.assertIsNone(iconsearch.picture(self.state, bad), repr(bad))
                self.assertFalse(iconsearch.keep(self.state, bad), repr(bad))
            ask.assert_not_called()
        for answer in ((200, {}, b"<html>"), (200, {}, b""), (200, {}, PNG + b"\0" * iconsearch.PICTURE_MAX), (403, {}, PNG),
                       (404, {}, b""), (500, {}, b"")):
            with mock.patch("core.nethttp.request", return_value=answer):
                self.assertIsNone(iconsearch.picture(self.state, "aaaaaaaaaaaa"), repr(answer[0]))
                self.assertFalse(iconsearch.keep(self.state, "aaaaaaaaaaaa"), repr(answer[0]))
        self.assertFalse(os.path.exists(self.kept))

    def test_a_kept_file_that_is_not_a_picture_is_fetched_again(self):
        os.makedirs(self.kept)
        with open(os.path.join(self.kept, "aaaaaaaaaaaa.png"), "wb") as f:
            f.write(b"garbage")
        with mock.patch("core.nethttp.request", return_value=(200, {}, PNG)):
            self.assertTrue(iconsearch.keep(self.state, "aaaaaaaaaaaa"))
        with open(os.path.join(self.kept, "aaaaaaaaaaaa.png"), "rb") as f:
            self.assertEqual(f.read(), PNG)


class Page(unittest.TestCase):
    PICTURE = {"id": "aaaaaaaaaaaa", "name": "rocket"}

    def setUp(self):
        iconsearch._found.clear()
        self.h = test_web.WebTest("test_page_and_snapshot")
        self.h.setUp()
        self.addCleanup(self.h.tearDown)

    def test_search_and_picture_are_served_to_the_page(self):
        with mock.patch("core.nethttp.request", return_value=found(icon("aaaaaaaaaaaa", "rocket"))):
            code, body = self.h.req("GET", "/api/icons/search?q=rocket")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body), {"icons": [self.PICTURE]})
        self.assertEqual(self.h.req("GET", "/api/icons/search")[0], 200, "no word: an empty list")
        with mock.patch("core.nethttp.request", return_value=(200, {}, PNG)):
            code, head = self.h.head("/api/icons/picture?id=aaaaaaaaaaaa")
            self.assertEqual((code, head["Content-Type"]), (200, "image/png"))
            self.assertIn("immutable", head["Cache-Control"])
            self.assertEqual(self.h.req("GET", "/api/icons/picture?id=aaaaaaaaaaaa")[1], PNG)

    def test_a_dead_network_is_a_502_with_a_plain_error(self):
        with mock.patch("core.nethttp.request", side_effect=OSError("down")):
            for path in ("/api/icons/search?q=moon", "/api/icons/picture?id=bbbbbbbbbbbb", "/api/icons/picture?id=../x"):
                code, body = self.h.req("GET", path)
                self.assertEqual((code, json.loads(body)), (502, {"error": "unavailable"}), path)

    def test_a_foreign_site_cannot_use_the_hub_as_a_search_proxy(self):
        with mock.patch("core.nethttp.request") as ask:
            for path in ("/api/icons/search?q=x", "/api/icons/picture?id=aaaaaaaaaaaa"):
                code, _ = self.h.head(path, {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "no-cors"})
                self.assertEqual(code, 403, path)
            ask.assert_not_called()

    def test_a_pick_goes_to_the_core_with_the_emoji_as_it_is_and_its_picture_kept(self):
        self.h.seed()
        self.h.j.append("session.iconed", "a", {"icon": "🗺", "channel": "web", "owner": True})
        self.h.settle()
        with mock.patch("core.nethttp.request", return_value=(200, {}, PNG)):
            # `icon` of the page is for a server from before the update: this one takes the emoji from the state
            self.assertEqual(self.h.req("POST", "/api/session/icon", {"session": "a", "picture": self.PICTURE, "icon": "🦊"})[0], 202)
        (ev,) = self.h.spooled()
        self.assertEqual((ev["type"], ev["data"]["icon"], ev["data"]["picture"]), ("session.iconed", "🗺", self.PICTURE))
        with mock.patch("core.nethttp.request", side_effect=OSError("down")):
            self.assertEqual(self.h.req("GET", "/api/icons/picture?id=aaaaaaaaaaaa")[1], PNG)
            self.assertEqual(self.h.req("POST", "/api/session/icon", {"session": "a", "picture": None})[0], 202)
        (ev,) = self.h.spooled()   # "Pick automatically": the picture goes, the emoji stays
        self.assertEqual((ev["data"]["icon"], ev["data"]["picture"]), ("🗺", None))

    def test_a_pick_whose_picture_did_not_come_is_refused_in_words(self):
        self.h.seed()
        with mock.patch("core.nethttp.request", return_value=(200, {}, b"<html>")):
            code, body = self.h.req("POST", "/api/session/icon", {"session": "a", "picture": self.PICTURE})
        self.assertEqual(code, 502)
        self.assertIn("did not load", json.loads(body)["error"])
        self.assertEqual(self.h.req("POST", "/api/session/icon", {"session": "a", "picture": {"id": "../aaaaaaaaa"}})[0], 400)
        self.assertEqual(self.h.spooled(), [])


if __name__ == "__main__":
    unittest.main()
