package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SharedTimersTest {
    @Test fun `timers start out running and the first window keeps them so`() {
        val t = SharedTimers()
        assertNull(t.set("a", true))
    }

    @Test fun `the only window stopping pauses them, starting again resumes them`() {
        val t = SharedTimers()
        t.set("a", true)
        assertEquals(false, t.set("a", false))
        assertNull(t.set("a", false))
        assertEquals(true, t.set("a", true))
    }

    // Measured on the phone 2026-12-19: HyperOS replaced the window 300 ms after starting it, and the
    // first one's onStop came 40 ms after the second one's onStart.
    @Test fun `a window stopping after its replacement started does not pause the replacement`() {
        val t = SharedTimers()
        t.set("old", true)
        assertNull(t.set("new", true))
        assertNull(t.set("old", false))
    }

    @Test fun `a window made after the last one stopped resumes the timers that one paused`() {
        val t = SharedTimers()
        t.set("old", true)
        assertEquals(false, t.set("old", false))
        assertEquals(true, t.set("new", true))
    }

    @Test fun `timers pause only when the last running window stops`() {
        val t = SharedTimers()
        t.set("a", true)
        t.set("b", true)
        assertNull(t.set("a", false))
        assertEquals(false, t.set("b", false))
    }
}
