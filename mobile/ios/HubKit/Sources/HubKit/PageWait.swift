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

    /// Nobody waits 45 s for a button: the app is closed by then.
    public static let offerAt: TimeInterval = 10
    /// A page whose document is in and that says nothing this long hangs. A live one at its heaviest (hundreds of sessions, a
    /// cold start) was silent for 0.5 s with the processor slowed 6 times, 0.9 s — 10 times, 2.2 s — 20 times.
    public static let hungAfter: TimeInterval = 4.5
    /// The same before its document is in: the page's process may only be starting (3.7 s on a busy simulator).
    public static let landsIn: TimeInterval = 15
    /// How long the hub's first state may take after its page (a big hub's is megabytes through the channel).
    public static let stateFor: TimeInterval = 45

    private var whole: TimeInterval = 0, silent: TimeInterval = 0, state: TimeInterval = 0
    private var isIn = false, offered = false
    /// The longest silence of a page that answered after it, and the one before its document was in.
    public private(set) var longest: TimeInterval = 0, longestBefore: TimeInterval = 0

    public init() {}

    /// The page answered a look.
    public mutating func answered() {
        if isIn { longest = max(longest, silent) } else { longestBefore = max(longestBefore, silent) }
        silent = 0
    }

    /// The page's document is in: its process runs.
    public mutating func landed() {
        answered()
        isIn = true
    }

    /// Another load of the same wait: whoever waits, waits on; what the page before it said is not this one's.
    public mutating func again() {
        isIn = false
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
        if asked, silent >= (isIn ? Self.hungAfter : Self.landsIn) { return .hung }
        if state > Self.stateFor { return .over }
        if whole >= Self.offerAt, !offered {
            offered = true
            return .offer
        }
        return .nothing
    }
}
