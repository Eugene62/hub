import XCTest

/// A page that reloaded itself and does not get as far as its state: its process hangs, or the hub holds the state.
extension HubE2E {
    private var springboard: XCUIApplication { XCUIApplication(bundleIdentifier: "com.apple.springboard") }
    private func mark(_ name: String) -> String { "\(env["HUB_E2E_DIR"] ?? "/nowhere")/\(name)" }

    /// The page reloads itself as the person leaves (HUB_E2E_RELOAD_LEAVING) and comes again on the return, the hub's state
    /// held (the stand's hold-stream). Nothing is kept: the hub as last seen would be a state of its own.
    private func reloaded(hangs: Bool = false) throws {
        app.launchEnvironment["HUB_E2E_RELOAD_LEAVING"] = "1"
        app.launchEnvironment["HUB_E2E_NOTHING_KEPT"] = "1"
        app.launchEnvironment["HUB_E2E_HANGS"] = env["HUB_E2E_DIR"] ?? ""
        try? FileManager.default.removeItem(atPath: mark("try-again"))
        launch()
        openHub()
        XCTAssertTrue(app.buttons["All sessions"].waitForExistence(timeout: 60), "the page drawn")
        Thread.sleep(forTimeInterval: 3)
        try "".write(toFile: mark("hold-stream"), atomically: true, encoding: .utf8)
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(springboard.wait(for: .runningForeground, timeout: 10), "the home screen")
        Thread.sleep(forTimeInterval: 4)
        if hangs { try "".write(toFile: mark("hang-now"), atomically: true, encoding: .utf8) }
        app.activate()
    }

    private func flows() {
        ["HUB_E2E_RELOAD_LEAVING", "HUB_E2E_NOTHING_KEPT", "HUB_E2E_HANGS"].forEach { app.launchEnvironment[$0] = nil }
        ["hold-stream", "hang-now", "try-again"].forEach { try? FileManager.default.removeItem(atPath: mark($0)) }
    }

    /// A link to a chat, as a push's tap gives it: the orchestrator opens it through the system at the mark (a test's own
    /// `open` starts the app anew). Only the system is asked: the app answers no question of a test while a page of it hangs.
    private func chatAsked() throws {
        try "".write(toFile: mark("open-now"), atomically: true, encoding: .utf8)
        let yes = springboard.buttons["Open"]   // the system may ask whether to open the link in the app
        if yes.waitForExistence(timeout: 10) { yes.tap() }
        XCTAssertFalse(FileManager.default.fileExists(atPath: mark("open-now")), "the link was opened")
    }

    /// The window says it stopped (where its "Try again" stands, LoadingView) by the state's 45 s; pressed, the hub opens at `place`.
    private func tryAgain(opens place: String) throws {
        let said = mark("try-again"), t0 = Date()
        while !FileManager.default.fileExists(atPath: said), Date().timeIntervalSince(t0) < 70 { Thread.sleep(forTimeInterval: 0.25) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: said), "no state in 45 s: the window says so")
        print("HUBE2E Try again \(Int(Date().timeIntervalSince(t0))) s after the link")
        Thread.sleep(forTimeInterval: 1)
        let at = try String(contentsOfFile: said, encoding: .utf8).split(separator: " ").compactMap { Double($0) }
        try? FileManager.default.removeItem(atPath: mark("hold-stream"))
        springboard.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: at[0], dy: at[1])).tap()
        Thread.sleep(forTimeInterval: 6)   // a page that hangs is given up in 3 s: the app can be asked again
        XCTAssertTrue(waitAddress(place, 60), "Try again opened the hub at the chat asked for: \(windowURL(2))")
        Thread.sleep(forTimeInterval: 3)
        XCTAssertTrue(windowURL(5).hasSuffix(place), "and it stays there")
        XCTAssertFalse(app.buttons["Try again"].exists, "the page is there")
    }

    /// The page's process hangs for good after its files came (HUB_E2E_HANGS): the app's own count ends the wait, and "Try
    /// again" opens the hub anew — no load gets into that process — at the chat asked for meanwhile.
    func test4sAReloadedPageThatHangsSaysSo() throws {
        defer { flows() }
        try reloaded(hangs: true)
        for _ in 0..<80 where FileManager.default.fileExists(atPath: mark("hang-now")) { Thread.sleep(forTimeInterval: 0.25) }
        XCTAssertFalse(FileManager.default.fileExists(atPath: mark("hang-now")), "the page hangs")
        try chatAsked()
        try tryAgain(opens: "#/s/maps/q31")
        app.terminate()
    }

    /// A chat asked for over the page's skeleton, the state never in: "Try again" opens that chat, not the hub's start.
    func test4tTryAgainOpensTheChatAskedFor() throws {
        defer { flows() }
        try reloaded()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 15), "the app in front again")
        Thread.sleep(forTimeInterval: 6)
        try chatAsked()
        try tryAgain(opens: "#/s/maps/q32")
        app.terminate()
    }

    /// A slow hub is no failure: its state in 25 s, the page comes and nothing was said on the way.
    func test4uASlowStateIsWaitedFor() throws {
        defer { flows() }
        try reloaded()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 15), "the app in front again")
        Thread.sleep(forTimeInterval: 25)
        try? FileManager.default.removeItem(atPath: mark("hold-stream"))
        XCTAssertTrue(app.buttons["All sessions"].waitForExistence(timeout: 30), "the page came")
        Thread.sleep(forTimeInterval: 28)   // past the 45 s: a wait that did not end would have said so
        XCTAssertFalse(FileManager.default.fileExists(atPath: mark("try-again")), "nothing was said")
        app.terminate()
    }
}
