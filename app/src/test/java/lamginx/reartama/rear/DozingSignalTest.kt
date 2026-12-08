package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class DozingSignalTest {
    @Test fun `a lit display clears dozing`() = assertEquals(false, DozingSignal.onDisplayChange(true))

    @Test fun `an unlit display does not claim dozing`() = assertNull(DozingSignal.onDisplayChange(false))
}
