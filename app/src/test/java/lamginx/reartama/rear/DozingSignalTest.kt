package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Test

class DozingSignalTest {
    @Test fun `dark while dimming is on purpose and consumes the dim`() {
        val stage = DoubleTapSleep().apply { doubleTap(0) }
        assertEquals(true, DozingSignal.onDisplayChange(lit = false, stage = stage))
        assertFalse(stage.dimming)
    }

    @Test fun `lit clears dozing`() {
        assertEquals(false, DozingSignal.onDisplayChange(lit = true, stage = DoubleTapSleep()))
        assertEquals(false, DozingSignal.onDisplayChange(lit = true, stage = DoubleTapSleep().apply { doubleTap(0) }))
    }

    @Test fun `dark without dimming says nothing`() =
        assertNull(DozingSignal.onDisplayChange(lit = false, stage = DoubleTapSleep()))

    @Test fun `a spent dim does not leak into a later front lock`() {
        val stage = DoubleTapSleep()
        stage.doubleTap(0)
        assertEquals(true, DozingSignal.onDisplayChange(lit = false, stage = stage))
        assertEquals(false, DozingSignal.onDisplayChange(lit = true, stage = stage))
        assertNull(DozingSignal.onDisplayChange(lit = false, stage = stage))
    }
}
