import Foundation

/// The wait for the hub's page as the app counts it, look by look: from the open, "Try again" or the page's own reload to
/// the hub's state on the screen. Counted by the app, not by the page's answers — a page whose process hangs gives none —
/// and only while somebody waits: the window on the screen, the app in front, a second at most for each look (a frozen
/// app's time is not the page's). The same as the Android PageWait.
public struct PageWait {
    public enum Word: Equatable {
        case nothing
        /// long: "Try again" is offered, the loading goes on
        case offer
        /// the page's process answers nothing: no load will get in
        case hung
        /// the page answers, the hub's state never came
        case over
    }

    /// The owner, 27.12: nobody waits 45 s for a button, the app is closed by then.
    public static let offerAt: TimeInterval = 10
    /// A page that has answered once and then says nothing this long hangs. A live one at its heaviest (hundreds of sessions, a
    /// cold start) was silent for 0.5 s with the processor slowed 6 times, 0.9 s — 10 times, 2.2 s — 20 times.
    public static let hungAfter: TimeInterval = 4.5
    /// The same before the first answer: the page's process may only be starting.
    public static let firstAnswer: TimeInterval = 15
    /// How long the hub's first state may take after its page (a big hub's is megabytes through the channel).
    public static let stateFor: TimeInterval = 45

    private var whole: TimeInterval = 0, silent: TimeInterval = 0, state: TimeInterval = 0
    private var heard = false, offered = false
    /// The longest silence of a page that answered after it.
    public private(set) var longest: TimeInterval = 0

    public init() {}

    /// The page answered a look.
    public mutating func answered() {
        if heard { longest = max(longest, silent) }
        heard = true
        silent = 0
    }

    /// Another load of the same wait: whoever waits, waits on; what the page before it said is not this one's.
    public mutating func again() {
        heard = false
        silent = 0
        state = 0
    }

    /// One look `after` the one before. `shown` — somebody waits; `asked` — the page is asked (not while the hub's hello is on its
    /// way); `state` — the page's files are in, the hub's state is not.
    public mutating func look(after: TimeInterval, shown: Bool, asked: Bool, state inState: Bool) -> Word {
        let t = shown ? min(1, max(0, after)) : 0
        whole += t
        if asked { silent += t }
        state = inState ? state + t : 0
        if asked, silent >= (heard ? Self.hungAfter : Self.firstAnswer) { return .hung }
        if state > Self.stateFor { return .over }
        if whole >= Self.offerAt, !offered {
            offered = true
            return .offer
        }
        return .nothing
    }
}
