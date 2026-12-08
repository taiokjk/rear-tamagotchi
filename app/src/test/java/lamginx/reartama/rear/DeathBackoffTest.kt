package lamginx.reartama.rear

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DeathBackoffTest {
    @Test fun `third death within a minute stops`() {
        val d = mutableListOf(0L, 10_000L, 20_000L)
        assertTrue(DeathBackoff.shouldStop(d, 20_000L))
    }

    @Test fun `two deaths do not`() = assertFalse(DeathBackoff.shouldStop(mutableListOf(0L, 10_000L), 10_000L))

    @Test fun `old deaths do not count`() {
        val d = mutableListOf(0L, 10_000L, 70_000L)
        assertFalse(DeathBackoff.shouldStop(d, 70_000L))
        assertTrue(d == listOf(10_000L, 70_000L))
    }
}
