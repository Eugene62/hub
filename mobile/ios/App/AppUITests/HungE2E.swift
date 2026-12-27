import XCTest

/// A page that reloaded itself and does not get as far as its state: its process hangs, or the hub holds the state.
extension HubE2E {
    /// The page reloads itself as the person leaves (HUB_E2E_RELOAD_LEAVING) and comes again on the return, the hub's state
    /// held for `held` seconds. Nothing is kept: the hub as last seen would be a state of its own.
    private func reloaded(held: Int, hangs: Bool = false) throws {
        let dir = try XCTUnwrap(env["HUB_E2E_DIR"])
        app.launchEnvironment["HUB_E2E_RELOAD_LEAVING"] = "1"
        app.launchEnvironment["HUB_E2E_NOTHING_KEPT"] = "1"
        if hangs { app.launchEnvironment["HUB_E2E_HANGS_RELOADED"] = "1" }
        launch()
        openHub()
        XCTAssertTrue(app.buttons["All sessions"].waitForExistence(timeout: 60), "the page drawn")
        Thread.sleep(forTimeInterval: 3)
        try "\(held)".write(toFile: "\(dir)/slow-stream", atomically: true, encoding: .utf8)
        XCUIDevice.shared.press(.home)
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        XCTAssertTrue(springboard.wait(for: .runningForeground, timeout: 10), "the home screen")
        Thread.sleep(forTimeInterval: 4)
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 15), "the app in front again")
    }

    private func flows() {
        ["HUB_E2E_RELOAD_LEAVING", "HUB_E2E_NOTHING_KEPT", "HUB_E2E_HANGS_RELOADED"].forEach { app.launchEnvironment[$0] = nil }
        if let dir = env["HUB_E2E_DIR"] { try? FileManager.default.removeItem(atPath: "\(dir)/slow-stream") }
    }

    /// The hub at a chat, as a push's tap asks for it.
    private func ask(_ to: String) throws {
        let link = try XCTUnwrap(URLComponents(string: try XCTUnwrap(env["HUB_E2E_OLD_LINK"])))
        let route = try XCTUnwrap(link.queryItems?.first { $0.name == "r" }?.value)
        try openLink("icons8-hub://open?hub=\(route)&to=\(to)")
    }

    private func tryAgain(opens place: String) throws {
        let retry = app.buttons["Try again"]
        let t0 = Date()
        XCTAssertTrue(retry.waitForExistence(timeout: 70), "no state in 45 s: the window says so")
        print("HUBE2E Try again after \(Int(Date().timeIntervalSince(t0))) s")
        XCTAssertTrue(text("did not come in 45 seconds", 2), "why: the sessions did not come")
        if let dir = env["HUB_E2E_DIR"] { try? FileManager.default.removeItem(atPath: "\(dir)/slow-stream") }
        retry.tap()
        XCTAssertTrue(waitAddress(place, 60), "Try again opened the hub at the chat asked for: \(windowURL(2))")
        Thread.sleep(forTimeInterval: 3)
        XCTAssertTrue(windowURL(5).hasSuffix(place), "and it stays there")
        XCTAssertFalse(retry.exists, "the page is there")
    }

    /// The page's process hangs for good after its files came (HUB_E2E_HANGS_RELOADED): the app's own count ends the wait,
    /// and "Try again" opens the hub anew — no load gets into that process — at the chat asked for meanwhile.
    func test4sAReloadedPageThatHangsSaysSo() throws {
        defer { flows() }
        try reloaded(held: 120, hangs: true)
        Thread.sleep(forTimeInterval: 5)
        try ask("s/maps/q31")
        try tryAgain(opens: "#/s/maps/q31")
        app.terminate()
    }

    /// A chat asked for over the page's skeleton, the state never in: "Try again" opens that chat, not the hub's start.
    func test4tTryAgainOpensTheChatAskedFor() throws {
        defer { flows() }
        try reloaded(held: 120)
        Thread.sleep(forTimeInterval: 8)
        try ask("s/maps/q32")
        try tryAgain(opens: "#/s/maps/q32")
        app.terminate()
    }

    /// A slow hub is no failure: its state in half a minute, the page comes and nothing was said on the way.
    func test4uASlowStateIsWaitedFor() throws {
        defer { flows() }
        try reloaded(held: 30)
        let t0 = Date()
        while !app.buttons["All sessions"].exists, Date().timeIntervalSince(t0) < 60 {
            XCTAssertFalse(app.buttons["Try again"].exists, "still waited for")
            Thread.sleep(forTimeInterval: 1)
        }
        XCTAssertTrue(app.buttons["All sessions"].exists, "the page came")
        print("HUBE2E the slow state in \(Int(Date().timeIntervalSince(t0))) s")
        app.terminate()
    }
}
