import XCTest

/// Whatever opens over a chat has a button in sight that leads back to it: a picture a session sent, a document and a page
/// in Files' sheet, a file that is gone, a view of the menu. The stand's session "ways-out" (ios_sim.py ways_out) has them.
extension HubE2E {
    func test48dWaysOut() throws {
        launch()
        openHub()
        let all = app.buttons["All sessions"]
        XCTAssertTrue(all.waitForExistence(timeout: 90), "the hub's page")
        all.tap()
        let row = app.buttons.matching(NSPredicate(format: "label CONTAINS %@", "ways-out")).firstMatch
        if !row.waitForExistence(timeout: 10), all.exists { all.tap() }
        XCTAssertTrue(row.waitForExistence(timeout: 30), "the session in the list")
        row.tap()
        let here = "#/s/ways-out"
        XCTAssertTrue(waitAddress(here, 30), "its chat: \(address())")
        let loads = documents()

        // a picture: the page's own viewer, its cross clear of the status bar
        try reach("after.png").tap()
        let cross = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Close")).firstMatch
        XCTAssertTrue(cross.waitForExistence(timeout: 15), "the viewer's cross")
        Thread.sleep(forTimeInterval: 1)
        shot("out-picture")
        XCTAssertTrue(cross.isHittable && cross.frame.minY > 40, "in sight: \(cross.frame)")
        XCTAssertTrue(address().hasSuffix(here), "the chat under it, not the bare file: \(address())")
        cross.tap()

        // Files' sheet, whatever its page draws
        for name in ["plan.md", "full.html", "gone.md"] {
            try reach(name).tap()
            let bar = app.navigationBars["Files"], close = app.buttons["files-close"]
            XCTAssertTrue(bar.waitForExistence(timeout: 20), "\(name): Files over the page")
            Thread.sleep(forTimeInterval: 3)
            shot("out-\(name)")
            XCTAssertTrue(close.isHittable, "\(name): its close in sight")
            close.tap()
            let t0 = Date()
            while bar.exists, Date().timeIntervalSince(t0) < 10 { Thread.sleep(forTimeInterval: 0.25) }
            XCTAssertFalse(bar.exists, "\(name): the sheet closed")
            XCTAssertTrue(waitAddress(here, 5), "\(name): the same chat: \(address())")
        }

        // a view of the menu: the page's "‹"
        openUsage()
        let back = app.buttons.matching(NSPredicate(format: "label == %@", "Back")).allElementsBoundByIndex.first { $0.isHittable }
        shot("out-usage")
        try XCTUnwrap(back, "a way back over Usage").tap()
        XCTAssertTrue(waitAddress("#/sessions", 10), "where it was opened from: \(address())")
        // the stand's log counts Files' own document as well ("GET /" after its /open): one for each file that opened
        XCTAssertEqual(documents(), loads + 2, "the hub's page was never loaded anew")
        self.back()
    }

    /// The hub's real sign-in form (the stand's page asks for its password): "Hubs" on it leads to the list of hubs.
    func test48eSignInHasAWayToTheHubs() {
        anew()   // the form, not the page the phone keeps
        launch()
        openHub()
        XCTAssertTrue(app.secureTextFields.firstMatch.waitForExistence(timeout: 60), "the form of the password")
        Thread.sleep(forTimeInterval: 2)
        shot("out-signin")
        let hubs = app.links.matching(NSPredicate(format: "label CONTAINS %@", "Hubs")).allElementsBoundByIndex.first { $0.isHittable }
        XCTAssertNotNil(hubs, "a way to the hubs in sight")
        XCTAssertGreaterThan(hubs?.frame.minY ?? 0, 30, "clear of the status bar")
        hubs?.tap()
        let probe = app.descendants(matching: .any)["hub-url"], t0 = Date()
        while probe.exists, Date().timeIntervalSince(t0) < 10 { Thread.sleep(forTimeInterval: 0.25) }
        XCTAssertFalse(probe.exists, "the window closed")
        XCTAssertTrue(text("Hubs", 5), "the list of hubs")
    }

    /// A link of the chat with this name, scrolled to where a finger reaches it.
    private func reach(_ name: String) throws -> XCUIElement {
        let links = app.links.matching(NSPredicate(format: "label CONTAINS %@", name))
        XCTAssertTrue(links.firstMatch.waitForExistence(timeout: 30), "a link to \(name)")
        for _ in 0..<6 {
            if let l = links.allElementsBoundByIndex.first(where: { $0.isHittable }) { return l }
            app.swipeDown()
        }
        return try XCTUnwrap(links.allElementsBoundByIndex.first { $0.isHittable }, "\(name) under a finger")
    }
}
