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

    @Test fun rejectedCandidateIsSkippedInOrder() {
        val tried = mutableListOf<String>()
        val got = IconSource.firstUsable<String>(
            listOf({ tried += "pm"; "default" }, { tried += "info"; "real" }, { tried += "large"; "big" }),
            accept = { it != "default" },
        )
        assertEquals("real", got)
        assertEquals(listOf("pm", "info"), tried)
    }

    @Test fun throwingAcceptRejects() {
        assertEquals("b", IconSource.firstUsable<String>(listOf({ "a" }, { "b" }), accept = { if (it == "a") error("x") else true }))
    }

    @Test fun allNullIsNull() {
        assertNull(IconSource.firstUsable<String>(listOf({ null }, { error("x") })))
        assertNull(IconSource.firstUsable<String>(emptyList()))
    }
}
