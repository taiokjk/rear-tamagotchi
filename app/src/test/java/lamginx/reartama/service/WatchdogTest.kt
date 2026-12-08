package lamginx.reartama.service

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class WatchdogTest {

    @Test fun `alive window does not respawn`() {
        val d = Watchdog.decide(previous = null, alive = true, dozing = false)
        assertEquals(Watchdog.State.ALIVE, d.state)
        assertFalse(d.shouldRespawn)
    }

    @Test fun `dead window respawns`() {
        val d = Watchdog.decide(previous = null, alive = false, dozing = false)
        assertEquals(Watchdog.State.DEAD, d.state)
        assertTrue(d.shouldRespawn)
    }

    @Test fun `the first observation is always a new state, whatever it is`() {
        assertTrue(Watchdog.decide(previous = null, alive = true, dozing = false).isNewState)
        assertTrue(Watchdog.decide(previous = null, alive = false, dozing = false).isNewState)
        assertTrue(Watchdog.decide(previous = null, alive = null, dozing = false).isNewState)
    }

    @Test fun `repeated dead readings are not new transitions, but still respawn every time`() {
        val first = Watchdog.decide(previous = null, alive = false, dozing = false)
        val second = Watchdog.decide(previous = first.state, alive = false, dozing = false)
        val third = Watchdog.decide(previous = second.state, alive = false, dozing = false)
        assertTrue(first.isNewState)
        assertFalse(second.isNewState)
        assertFalse(third.isNewState)
        assertTrue(second.shouldRespawn)
        assertTrue(third.shouldRespawn)
    }

    @Test fun `recovering from dead to alive is reported as a new transition`() {
        val dead = Watchdog.decide(previous = null, alive = false, dozing = false)
        val recovered = Watchdog.decide(previous = dead.state, alive = true, dozing = false)
        assertTrue(recovered.isNewState)
        assertEquals(Watchdog.State.ALIVE, recovered.state)
    }

    @Test fun `dozing never re-places`() {
        val d = Watchdog.decide(previous = Watchdog.State.ALIVE, alive = false, dozing = true)
        assertEquals(Watchdog.State.DOZING, d.state)
        assertFalse("re-placing a dozing window wakes it", d.shouldRespawn)
    }

    @Test fun `dozing wins over alive`() {
        assertEquals(Watchdog.State.DOZING, Watchdog.decide(null, alive = true, dozing = true).state)
    }

    @Test fun `waking restores the respawn`() {
        val d = Watchdog.decide(previous = Watchdog.State.DOZING, alive = false, dozing = false)
        assertEquals(Watchdog.State.DEAD, d.state)
        assertTrue(d.shouldRespawn)
    }

    @Test fun `unbound is unknown not dead`() {
        val d = Watchdog.decide(previous = null, alive = null, dozing = false)
        assertEquals(Watchdog.State.UNKNOWN, d.state)
        assertFalse(d.shouldRespawn)
    }

    @Test fun `an answer once bound is a new transition`() {
        val unknown = Watchdog.decide(previous = null, alive = null, dozing = false)
        val dead = Watchdog.decide(previous = unknown.state, alive = false, dozing = false)
        assertTrue(dead.isNewState)
        assertTrue(dead.shouldRespawn)
    }

    @Test fun `dozing still wins over unknown`() {
        assertEquals(Watchdog.State.DOZING, Watchdog.decide(null, alive = null, dozing = true).state)
    }
}
