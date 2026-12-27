package com.icons8.hub.mobile.hubview

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DispositionTest {
    @Test
    fun aNameThatIsNotAsciiIsWhole() {
        assertEquals("σχέδιο 1+2.pdf", Disposition.name(
            "attachment; filename=\"______ 1+2.pdf\"; filename*=UTF-8''%CF%83%CF%87%CE%AD%CE%B4%CE%B9%CE%BF%201%2B2.pdf"))
        assertEquals("a+b.txt", Disposition.name("attachment; FileName* = utf-8'en'a+b.txt"))
    }

    @Test
    fun aPlainNameIsTheSystemsToRead() {
        assertNull(Disposition.name(null))
        assertNull(Disposition.name("attachment; filename=\"plan.md\""))
        assertNull("broken", Disposition.name("attachment; filename*=UTF-8''%E0%A"))
    }

    @Test
    fun aNameIsNoPath() {
        assertEquals("passwd", Disposition.name("attachment; filename*=UTF-8''..%2F..%2Fetc%2Fpasswd"))
        assertEquals("b.txt", Disposition.name("attachment; filename*=UTF-8''a%5Cb.txt"))
        assertNull(Disposition.name("attachment; filename*=UTF-8''%2E%2E"))
    }
}
