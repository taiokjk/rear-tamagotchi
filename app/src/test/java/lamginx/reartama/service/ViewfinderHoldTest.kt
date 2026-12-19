package lamginx.reartama.service

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ViewfinderHoldTest {

    @Test fun `a viewfinder that is showing is put back when something comes over it`() {
        assertTrue(ViewfinderHold().putBack(now = 100_000, showing = true))
    }

    @Test fun `nothing is put back when no viewfinder was asked for`() {
        assertFalse(ViewfinderHold().putBack(now = 100_000, showing = false))
    }

    @Test fun `just asked for, it is put back even before the window said it shows`() {
        val hold = ViewfinderHold()
        hold.asked(now = 100_000)
        assertTrue(hold.putBack(now = 100_200, showing = false))
    }

    @Test fun `asked for a while ago and not showing, it is left alone`() {
        val hold = ViewfinderHold()
        hold.asked(now = 100_000)
        assertFalse(hold.putBack(now = 100_000 + ViewfinderHold.ASKED_MS, showing = false))
    }

    @Test fun `turned off, it is not put back`() {
        val hold = ViewfinderHold()
        hold.asked(now = 100_000)
        hold.dropped()
        assertFalse(hold.putBack(now = 100_200, showing = false))
    }

    @Test fun `something that keeps coming over it wins after a few tries, until things have been quiet`() {
        val hold = ViewfinderHold()
        var now = 100_000L
        repeat(ViewfinderHold.MAX_TRIES) { assertTrue(hold.putBack(now, showing = true)); now += 500 }
        assertFalse(hold.putBack(now, showing = true))
        assertTrue(hold.putBack(now + ViewfinderHold.QUIET_MS, showing = true))
    }

    @Test fun `asking again starts the tries over`() {
        val hold = ViewfinderHold()
        repeat(ViewfinderHold.MAX_TRIES) { hold.putBack(now = 100_000, showing = true) }
        hold.asked(now = 100_100)
        assertTrue(hold.putBack(now = 100_200, showing = true))
    }
}
