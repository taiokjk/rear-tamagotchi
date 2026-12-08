package lamginx.reartama.rear

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CameraThrottleTest {
    @Test fun `first call goes through even at time zero`() = assertTrue(CameraThrottle().allow(0L))

    @Test fun `a second call inside two seconds is ignored`() {
        val t = CameraThrottle()
        assertTrue(t.allow(10_000L))
        assertFalse(t.allow(11_999L))
    }

    @Test fun `after two seconds it goes through again`() {
        val t = CameraThrottle()
        assertTrue(t.allow(10_000L))
        assertTrue(t.allow(12_000L))
    }

    @Test fun `an ignored call does not extend the wait`() {
        val t = CameraThrottle()
        assertTrue(t.allow(0L))
        assertFalse(t.allow(1_500L))
        assertTrue(t.allow(2_000L))
    }
}
