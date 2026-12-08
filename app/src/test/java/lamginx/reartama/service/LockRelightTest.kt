package lamginx.reartama.service

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LockRelightTest {

    @Test fun `awake and dark with the front - lit again`() {
        assertTrue(LockRelight.relight(wentDarkTogether = true, dozingAtLock = false))
    }

    @Test fun `a rear that went dark on its own, earlier, stays dark`() {
        assertFalse(LockRelight.relight(wentDarkTogether = false, dozingAtLock = false))
    }

    @Test fun `a window already letting go - double tap dim - stays asleep`() {
        assertFalse(LockRelight.relight(wentDarkTogether = true, dozingAtLock = true))
    }

    @Test fun `not knowing what the window was doing is no relight`() {
        assertFalse(LockRelight.relight(wentDarkTogether = true, dozingAtLock = null))
    }
}
