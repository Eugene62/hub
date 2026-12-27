// Steps of the device test (android.e2e.mjs): a chat asked for (a push's tap, a link) while the hub's page is on its way
// in a window already shown, and the page that never comes — its state held by the hub, or its process hung.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export function askedTests({ skip, nothingKept, cdp, until, windowPage, loadingUp, screen, tapText, adb, sh, route, stand }) {
  const targets = async () => (await (await fetch(`http://127.0.0.1:${stand().devtools}/json`, { signal: AbortSignal.timeout(5000) })).json())
    .filter((x) => x.type === "page");
  const mark = (n) => path.join(stand().tmp, n);
  const tell = async (port, method, params) => {   // not answered by a page that hangs: nothing is waited for
    const ws = new WebSocket((await targets()).find((x) => x.url.includes(`127.0.0.1:${port}`)).webSocketDebuggerUrl);
    try {
      await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
      ws.send(JSON.stringify({ id: 1, method, params }));
      await sleep(300);
    } finally {
      ws.close();
    }
  };
  // the shell opens the hub at these places as a push's tap does, `gap` ms apart
  const ask = (gap, ...to) => cdp("localhost", `(async () => { const h = JSON.parse(localStorage.getItem("hubs.v1")).find((x) => x.id === "${route}");
    for (const to of ${JSON.stringify(to)}) { Capacitor.Plugins.HubView.open({ id: h.id, name: "Stand hub", channel: h.channel, ports: h.ports, to });
      await new Promise((r) => setTimeout(r, ${gap})); } return 1; })()`);
  const drawn = (port) => cdp(`127.0.0.1:${port}`, "document.documentElement.dataset.snap", 3000).then((s) => s === "1");

  async function shownPage() {
    await cdp("localhost", "[...document.querySelectorAll('.hub')].find(b => b.textContent === 'Stand hub').click()");
    const port = await until("the window", async () => (await windowPage()).split(":")[2]?.replace(/\D.*$/, ""));
    await until("the list drawn", () => drawn(port), 30000);
    await until("no loading screen", () => !loadingUp());
    return port;
  }

  // reloaded with the hub holding what `hold` names; back once the new document is in
  async function reloaded(port, hold) {
    await cdp(`127.0.0.1:${port}`, "(window.__was = 1, localStorage.removeItem('hub.first_screen.v2'), 1)");
    fs.writeFileSync(mark(hold), "");
    await tell(port, "Page.reload", { ignoreCache: true });
    await until("the new document", () => cdp(`127.0.0.1:${port}`, "window.__was !== 1 && !!document.documentElement", 3000));
  }

  async function stopped() {
    const t0 = Date.now();
    const x = await until("why it stopped, with Try again", () => { const s = screen(); return /text="Try again"/.test(s) && s; }, 75000);
    console.log(`HUBE2E Try again after ${Math.round((Date.now() - t0) / 1000)} s`);
    return x;
  }

  async function opensAt(place) {
    let url = "";
    await until(`the chat asked for (${place})`, async () => { const u = await windowPage(); url = u || url; return u.endsWith(place); }, 30000)
      .catch((e) => { throw new Error(`${e.message}; the window is at ${url}`); });
    await sleep(1500);   // and it stays there
    const u = await windowPage();
    assert.ok(u.endsWith(place), `the chat asked for last (${place}), not ${u}`);
    return u.split(":")[2].replace(/\D.*$/, "");
  }

  async function left() {
    for (const n of ["hold-files", "hold-stream"]) fs.rmSync(mark(n), { force: true });
    await until("back in the list", async () => {
      if (await windowPage()) adb("shell", "input", "keyevent", "KEYCODE_BACK");
      await sleep(800);
      return !(await windowPage());
    }, 30000);
  }

  const steps = {
    /** Two pushes tapped during one reload: the chat of the last one opens, whenever the page comes. */
    async twoAsked() {
      try {
        const port = await shownPage();
        for (const [i, gap] of [140, 120, 135].entries()) {
          await reloaded(port, "hold-files");
          await until("the loading screen over the page that is on its way", loadingUp);
          await ask(gap, `s/maps/q${i}1`, `s/maps/q${i}2`);
          fs.rmSync(mark("hold-files"), { force: true });
          await until("the list drawn again", () => drawn(port), 30000);
          await opensAt(`#/s/maps/q${i}2`);
        }
      } finally {
        await left();
      }
    },

    /** The hub's state does not come for the reloaded page: "Try again" opens the chat asked for meanwhile. */
    async askedThenFailed() {
      try {
        const port = await shownPage();
        await reloaded(port, "hold-stream");
        await ask(0, "s/maps/q31");
        const said = await stopped();
        fs.rmSync(mark("hold-stream"), { force: true });
        tapText(said, "Try again");
        const now = await opensAt("#/s/maps/q31");
        await until("its state", () => drawn(now), 30000);
      } finally {
        await left();
      }
    },

    /** Left for the list while it waits for the hub's state: the hidden window sees the state come, and one hidden longer
     *  than the whole wait has not failed (its page lets its stream go after a while): shown again, the page is as it was. */
    async leftWaiting() {
      const log = () => adb("logcat", "-d", "-s", "HubWindow:I");
      try {
        const port = await shownPage();
        sh("rm -f files/e2e-nothing-kept");   // a window left lives on hidden
        for (const [place, hidden] of [["s/maps/q51", 0], ["s/maps/q52", 55000]]) {
          await reloaded(port, "hold-stream");
          const born = await until("its files are in, its state is not", () => cdp(`127.0.0.1:${port}`,
            "document.readyState === 'complete' && document.documentElement.dataset.snap === '' && performance.timeOrigin", 3000), 30000);
          await sleep(1000);
          adb("logcat", "-c");
          await cdp("localhost", "Capacitor.Plugins.HubView.close().then(() => 1)");   // the list, as the back gesture leaves
          await until("the window off the screen", async () => !(await windowPage()));
          await sleep(hidden);
          fs.rmSync(mark("hold-stream"), { force: true });
          if (!hidden) await until("the hidden window saw the state", () => /state \(ok\) in/.test(log()), 15000);
          assert.doesNotMatch(log(), /state not in/, "no failure of a window nobody looks at");
          await ask(0, place);
          await opensAt(`#/${place}`);
          assert.equal(await cdp(`127.0.0.1:${port}`, "performance.timeOrigin"), born, "the same page, not loaded again");
        }
      } finally {
        await left();
      }
    },

    /** The reloaded page's process hangs before its state is in: the window says so all the same, and "Try again" opens
     *  the hub at the chat asked for; another hub's window, hidden, and the list of hubs live on. */
    async hung() {
      const other = String(stand().web);
      adb("reverse", `tcp:${other}`, `tcp:${other}`);
      try {
        const port = await shownPage();
        sh("rm -f files/e2e-nothing-kept");   // from here on a window left for another hub lives on hidden
        await cdp("localhost", `(window.__stay = 7, Capacitor.Plugins.HubView.open({ id: "other", name: "Other hub", web: "http://127.0.0.1:${other}" }).then(() => 1))`);
        await until("the other hub's page", () => drawn(other), 30000);
        await cdp(`127.0.0.1:${other}`, "window.__stay = 7");
        await ask(500, "");
        await until("the first hub again", async () => (await windowPage()).includes(`:${port}`));
        await reloaded(port, "hold-stream");
        await until("its files are in, its state is not", () => cdp(`127.0.0.1:${port}`,
          "document.readyState === 'complete' && document.documentElement.dataset.snap === ''", 3000), 30000);
        await sleep(1000);   // the window waits for the state now
        // a window the page opened and gave no address yet ("Sign in to Claude" does) lives in its process too
        await cdp(`127.0.0.1:${port}`, "(window.open('', '_blank'), 1)", 15000, true);
        await tell(port, "Runtime.evaluate", { expression: "setTimeout(() => { for (;;); }, 0)" });
        await assert.rejects(cdp(`127.0.0.1:${port}`, "1", 3000), /no answer/, "the page hangs");
        await ask(0, "s/maps/q41");
        const said = await stopped();
        fs.rmSync(mark("hold-stream"), { force: true });
        tapText(said, "Try again");
        const now = await opensAt("#/s/maps/q41");
        await until("its state", () => drawn(now), 30000);
        assert.equal(await cdp("localhost", "window.__stay"), 7, "the list of hubs was not loaded anew");
        assert.equal(await cdp(`127.0.0.1:${other}`, "window.__stay"), 7, "the other hub's page was not loaded anew");
      } finally {
        await left();
        await cdp("localhost", `Capacitor.Plugins.HubView.close({ id: "other", drop: true }).then(() => 1)`).catch(() => {});
        adb("reverse", "--remove", `tcp:${other}`);
      }
    },
  };

  test("two pushes tapped while the page reloads: the last one's chat opens", { skip, timeout: 180000 },
    () => nothingKept(steps.twoAsked));
  test("a push tapped, the reloaded page's state never in: Try again opens its chat", { skip, timeout: 180000 },
    () => nothingKept(steps.askedThenFailed));
  test("left for the list while the reloaded page waits for its state: the hidden window lives on", { skip, timeout: 240000 },
    () => nothingKept(steps.leftWaiting));
  test("the reloaded page's process hangs: the window says so, Try again opens the hub at the chat asked for",
    { skip, timeout: 240000 }, () => nothingKept(steps.hung));
}
