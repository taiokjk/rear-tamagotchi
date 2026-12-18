package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class RearPresenceTest {
    private fun report(display: Int = 1, started: Boolean = true, cameraOut: Boolean = false) =
        RearActivity.Report(display, started, cameraOut)

    @Test fun `no answer is a dead window`() {
        assertFalse(RearPresence.alive(null, 1, rearLit = true))
        assertFalse(RearPresence.alive(null, 1, rearLit = false))
    }

    @Test fun `showing on the rear is alive`() {
        assertTrue(RearPresence.alive(report(), 1, rearLit = true))
    }

    @Test fun `stopped on a lit rear is gone, something else has the display`() {
        assertFalse(RearPresence.alive(report(started = false), 1, rearLit = true))
    }

    @Test fun `stopped on a dark rear is only asleep`() {
        assertTrue(RearPresence.alive(report(started = false), 1, rearLit = false))
    }

    @Test fun `behind the camera it opened is left alone`() {
        assertTrue(RearPresence.alive(report(started = false, cameraOut = true), 1, rearLit = true))
    }

    @Test fun `on the front it is the window's own to end`() {
        assertTrue(RearPresence.alive(report(display = 0, started = false), 1, rearLit = true))
    }

    @Test fun `a report survives its encoding`() {
        val r = report(display = 1, started = false, cameraOut = true)
        assertEquals(r, RearActivity.Report.parse(r.encode()))
        assertNull(RearActivity.Report.parse(null))
        assertNull(RearActivity.Report.parse("1,1"))
        assertNull(RearActivity.Report.parse("x,1,0"))
    }

    @Test fun `the rear is kept lit only while wanted and recently used`() {
        assertTrue(RearAwake.keepLit(wanted = true, idleMs = 0))
        assertTrue(RearAwake.keepLit(wanted = true, idleMs = RearAwake.IDLE_MS - 1))
        assertFalse(RearAwake.keepLit(wanted = true, idleMs = RearAwake.IDLE_MS))
        assertFalse(RearAwake.keepLit(wanted = false, idleMs = 0))
    }
}
