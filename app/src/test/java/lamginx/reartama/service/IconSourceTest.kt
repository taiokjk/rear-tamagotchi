package lamginx.reartama.service

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class IconSourceTest {
    @Test fun firstNonNullWins() {
        assertEquals("b", IconSource.firstUsable<String>(listOf({ null }, { "b" }, { "c" })))
    }

    @Test fun throwingCandidateIsSkipped() {
        assertEquals("c", IconSource.firstUsable<String>(listOf({ error("no") }, { "c" })))
    }

    @Test fun allNullIsNull() {
        assertNull(IconSource.firstUsable<String>(listOf({ null }, { error("x") })))
        assertNull(IconSource.firstUsable<String>(emptyList()))
    }
}
