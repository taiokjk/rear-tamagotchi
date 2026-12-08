package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DozingSignalTest {
    @Test fun `dark while dimming is on purpose`() = assertEquals(true, DozingSignal.onDisplayChange(lit = false, dimming = true))

    @Test fun `lit clears dozing`() {
        assertEquals(false, DozingSignal.onDisplayChange(lit = true, dimming = false))
        assertEquals(false, DozingSignal.onDisplayChange(lit = true, dimming = true))
    }

    @Test fun `dark without dimming says nothing`() = assertNull(DozingSignal.onDisplayChange(lit = false, dimming = false))
}
