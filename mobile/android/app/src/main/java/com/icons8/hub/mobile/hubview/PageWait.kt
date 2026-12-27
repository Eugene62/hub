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
    private var heard = false
    private var offered = false
    /** The longest silence of a page that answered after it, ms. */
    var longest = 0L
        private set

    /** The page answered a look. */
    fun answered() {
        if (heard) longest = maxOf(longest, silent)
        heard = true
        silent = 0
    }

    /** Another load of the same wait: whoever waits, waits on; what the page before it said is not this one's. */
    fun again() {
        heard = false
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
        if (asked && silent >= (if (heard) HUNG_AFTER else FIRST_ANSWER)) return Word.HUNG
        if (state > STATE_FOR) return Word.OVER
        if (whole >= OFFER_AT && !offered) {
            offered = true
            return Word.OFFER
        }
        return Word.NOTHING
    }

    companion object {
        /** The owner, 27.12: nobody waits 45 s for a button, the app is closed by then. */
        const val OFFER_AT = 10_000L
        /** A page that has answered once and then says nothing this long hangs. A live one at its heaviest (hundreds of
         *  sessions, a cold start) was silent for 0.5 s with the processor slowed 6 times, 0.9 s — 10 times, 2.2 s — 20 times. */
        const val HUNG_AFTER = 4_500L
        /** The same before the first answer: the page's process may only be starting. */
        const val FIRST_ANSWER = 15_000L
        /** How long the hub's first state may take after its page (a big hub's is megabytes through the channel). */
        const val STATE_FOR = 45_000L
    }
}
