package com.icons8.hub.mobile.hubview

import com.icons8.hub.mobile.hubview.PageWait.Word
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** The wait for the page as the app counts it — the same cases as HubKit's PageWaitTests. */
class PageWaitTest {
    /** Looks every half second: what is said, and at which ms. */
    private fun PageWait.run(ms: Int, shown: Boolean = true, asked: Boolean = true, state: Boolean = false,
                             answers: Boolean = true): List<Pair<Int, Word>> {
        val said = mutableListOf<Pair<Int, Word>>()
        for (at in 500..ms step 500) {
            if (asked && answers) answered()
            val word = look(500, shown, asked, state)
            if (word != Word.NOTHING) said += at to word
            if (word == Word.HUNG || word == Word.OVER) break
        }
        return said
    }

    @Test
    fun aPageThatHangsIsSaidInSeconds() {
        val w = PageWait()
        w.landed()
        assertTrue(w.run(3000).isEmpty())
        val said = w.run(20_000, answers = false)
        assertEquals(listOf(Word.HUNG), said.map { it.second })
        assertTrue("${said[0]}", said[0].first <= 5000)
    }

    @Test
    fun aPageThatAnswersIsNeverHung() {
        assertEquals("loading on, with Try again beside it", listOf(10_000 to Word.OFFER), PageWait().run(60_000))
    }

    /** The heaviest live start measured, the processor slowed 20 times. */
    @Test
    fun aLongTaskOfALivePageIsNoHang() {
        val w = PageWait()
        w.landed()
        assertTrue(w.run(2500, answers = false).isEmpty())
        w.answered()
        assertEquals(2500, w.longest)
        assertTrue(w.run(4000, answers = false).isEmpty())
    }

    /** Before the document is in, whatever answered then (the blank page of a new window): on a slow phone the page's process
     *  takes seconds to start, and a live page must not be loaded anew for it. */
    @Test
    fun aProcessThatOnlyStartsHasLonger() {
        val w = PageWait()
        w.answered()
        assertEquals(listOf(Word.OFFER), w.run(14_000, answers = false).map { it.second })
        w.landed()
        assertEquals(14_000, w.longestBefore)
        assertTrue(w.run(4000, answers = false).isEmpty())
        assertEquals(listOf(Word.HUNG), w.run(1000, answers = false).map { it.second })
        w.again()
        assertTrue(w.run(14_000, answers = false).isEmpty())
        assertEquals(listOf(Word.HUNG), w.run(2000, answers = false).map { it.second })
    }

    @Test
    fun theStateHasItsOwnTimeAndItsPageIsNotCutBefore() {
        val w = PageWait()
        w.run(12_000)
        assertTrue(w.run(45_000, state = true).isEmpty())
        assertEquals(listOf(Word.OVER), w.run(1000, state = true).map { it.second })
    }

    /** Neither the app's time in the background nor a hidden window's; a frozen app's look counts a second at most. */
    @Test
    fun nobodyWaitsNothingIsCounted() {
        val w = PageWait()
        w.landed()
        assertTrue(w.run(100_000, shown = false, state = true, answers = false).isEmpty())
        assertEquals(Word.NOTHING, w.look(600_000, shown = true, asked = true, inState = true))
        assertEquals(Word.HUNG, w.run(20_000, state = true, answers = false).first().second)
    }

    /** The hub's hello on its way: the page is not asked, "Try again" comes all the same. */
    @Test
    fun theHelloIsWaitedForWithTheButton() {
        assertEquals(listOf(10_000 to Word.OFFER), PageWait().run(29_000, asked = false))
    }

    @Test
    fun anotherLoadOfTheSameWaitKeepsItsTime() {
        val w = PageWait()
        w.run(8000)
        w.again()
        assertEquals(listOf(2000 to Word.OFFER), w.run(3000))
    }
}
