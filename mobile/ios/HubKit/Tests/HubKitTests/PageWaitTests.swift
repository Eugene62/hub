import XCTest
@testable import HubKit

/// The same cases as the Android PageWaitTest.
final class PageWaitTests: XCTestCase {
    /// Looks every half second: what is said, and at which second.
    private func run(_ w: inout PageWait, _ seconds: Double, shown: Bool = true, asked: Bool = true, state: Bool = false,
                     answers: Bool = true) -> [(Double, PageWait.Word)] {
        var said: [(Double, PageWait.Word)] = []
        for i in 1...Int(seconds * 2) {
            if asked, answers { w.answered() }
            let word = w.look(after: 0.5, shown: shown, asked: asked, state: state)
            if word != .nothing { said.append((Double(i) / 2, word)) }
            if word == .hung || word == .over { break }
        }
        return said
    }

    func testAPageThatHangsIsSaidInSeconds() {
        var w = PageWait()
        w.landed()
        XCTAssertTrue(run(&w, 3).isEmpty)
        let said = run(&w, 20, answers: false)
        XCTAssertEqual(said.map(\.1), [.hung])
        XCTAssertLessThanOrEqual(said[0].0, 5)
    }

    func testAPageThatAnswersIsNeverHung() {
        var w = PageWait()
        let said = run(&w, 60)
        XCTAssertEqual(said.map(\.1), [.offer], "loading on, with Try again beside it")
        XCTAssertEqual(said[0].0, 10)
    }

    /// The heaviest live start measured, the processor slowed 20 times.
    func testALongTaskOfALivePageIsNoHang() {
        var w = PageWait()
        w.landed()
        XCTAssertTrue(run(&w, 2.5, answers: false).isEmpty)
        w.answered()
        XCTAssertEqual(w.longest, 2.5)
        XCTAssertTrue(run(&w, 4, answers: false).isEmpty)
    }

    /// Before the document is in, whatever answered then (the blank page of a new window): on a slow phone the page's process
    /// takes seconds to start, and a live page must not be loaded anew for it.
    func testAProcessThatOnlyStartsHasLonger() {
        var w = PageWait()
        w.answered()
        XCTAssertEqual(run(&w, 14, answers: false).map(\.1), [.offer])
        w.landed()
        XCTAssertEqual(w.longestBefore, 14)
        XCTAssertTrue(run(&w, 4, answers: false).isEmpty)
        XCTAssertEqual(run(&w, 1, answers: false).map(\.1), [.hung])
        w.again()
        XCTAssertTrue(run(&w, 14, answers: false).isEmpty)
        XCTAssertEqual(run(&w, 2, answers: false).map(\.1), [.hung])
    }

    func testTheStateHasItsOwnTimeAndItsPageIsNotCutBefore() {
        var w = PageWait()
        _ = run(&w, 12)
        XCTAssertTrue(run(&w, 45, state: true).isEmpty)
        XCTAssertEqual(run(&w, 1, state: true).map(\.1), [.over])
    }

    /// Neither the app's time in the background nor a hidden window's; a frozen app's look counts a second at most.
    func testNobodyWaitsNothingIsCounted() {
        var w = PageWait()
        w.landed()
        XCTAssertTrue(run(&w, 100, shown: false, state: true, answers: false).isEmpty)
        XCTAssertEqual(w.look(after: 600, shown: true, asked: true, state: true), .nothing)
        XCTAssertEqual(run(&w, 20, state: true, answers: false).first?.1, .hung)
    }

    /// The hub's hello on its way: the page is not asked, "Try again" comes all the same.
    func testTheHelloIsWaitedForWithTheButton() {
        var w = PageWait()
        XCTAssertEqual(run(&w, 29, asked: false).map(\.1), [.offer])
    }

    func testAnotherLoadOfTheSameWaitKeepsItsTime() {
        var w = PageWait()
        _ = run(&w, 8)
        w.again()
        XCTAssertEqual(run(&w, 3).map(\.0), [2])
    }
}
