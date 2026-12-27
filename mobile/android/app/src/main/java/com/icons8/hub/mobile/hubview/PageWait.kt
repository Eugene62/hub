package com.icons8.hub.mobile.hubview

/**
 * The wait for the hub's page as the app counts it, look by look: from the open, "Try again" or the page's own reload to
 * the hub's state on the screen. Counted by the app, not by the page's answers — a page whose process hangs gives none —
 * and only while somebody waits: the window on the screen, the app in front, a second at most for each look (a frozen
 * app's time is not the page's). The same as HubKit's PageWait.
 */
class PageWait {
    enum class Word {
        NOTHING,
        /** long: "Try again" is offered, the loading goes on */
        OFFER,
        /** the page's process answers nothing: no load will get in */
        HUNG,
        /** the page answers, the hub's state never came */
        OVER,
    }

    private var whole = 0L
    private var silent = 0L
    private var state = 0L
    private var isIn = false
    private var offered = false
    /** The longest silence of a page that answered after it, ms. */
    var longest = 0L
        private set
    /** ... and the one before its document was in. */
    var longestBefore = 0L
        private set

    /** The page answered a look. */
    fun answered() {
        if (isIn) longest = maxOf(longest, silent) else longestBefore = maxOf(longestBefore, silent)
        silent = 0
    }

    /** The page's document is in: its process runs. */
    fun landed() {
        answered()
        isIn = true
    }

    /** Another load of the same wait: whoever waits, waits on; what the page before it said is not this one's. */
    fun again() {
        isIn = false
        silent = 0
        state = 0
    }

    /** One look `after` ms the one before. `shown` — somebody waits; `asked` — the page is asked (not while the hub's hello is
     *  on its way); `inState` — the page's files are in, the hub's state is not. */
    fun look(after: Long, shown: Boolean, asked: Boolean, inState: Boolean): Word {
        val t = if (shown) after.coerceIn(0, 1000) else 0
        whole += t
        if (asked) silent += t
        state = if (inState) state + t else 0
        if (asked && silent >= (if (isIn) HUNG_AFTER else LANDS_IN)) return Word.HUNG
        if (state > STATE_FOR) return Word.OVER
        if (whole >= OFFER_AT && !offered) {
            offered = true
            return Word.OFFER
        }
        return Word.NOTHING
    }

    companion object {
        /** Nobody waits 45 s for a button: the app is closed by then. */
        const val OFFER_AT = 10_000L
        /** A page whose document is in and that says nothing this long hangs. A live one at its heaviest (hundreds of
         *  sessions, a cold start) was silent for 0.5 s with the processor slowed 6 times, 0.9 s — 10 times, 2.2 s — 20 times. */
        const val HUNG_AFTER = 4_500L
        /** The same before its document is in: the page's process may only be starting (3.7 s on a busy iPhone simulator). */
        const val LANDS_IN = 15_000L
        /** How long the hub's first state may take after its page (a big hub's is megabytes through the channel). */
        const val STATE_FOR = 45_000L
    }
}
