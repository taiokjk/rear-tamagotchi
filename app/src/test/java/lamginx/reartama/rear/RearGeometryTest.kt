package lamginx.reartama.rear

import lamginx.reartama.Panel
import lamginx.reartama.rear.RearGeometry.Reading
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RearGeometryTest {

    private val proMax = RearGeometry(976, 596, 296, 110, 450)

    @Test fun `the 17 Pro's rear is the fallback and fits at 1`() {
        assertEquals(RearGeometry(904, 572, 296, 97, 450), RearGeometry.PRO17)
        assertEquals(1f, RearGeometry.PRO17.fitX, 0f)
        assertEquals(1f, RearGeometry.PRO17.fitY, 0f)
    }

    @Test fun `a 976 by 596 reading resolves to that size`() {
        val g = RearGeometry.resolve(Reading(976, 596, null, null, null), null)
        assertEquals(976, g.widthPx)
        assertEquals(596, g.heightPx)
        assertEquals(976f / 904f, g.fitX, 1e-6f)
    }

    @Test fun `the display's word wins, the dump fills what it does not say`() {
        val display = Reading(976, 596, 296, 110, null)
        val dump = Reading(976, 596, 290, 100, 450)
        assertEquals(proMax, RearGeometry.resolve(display, dump))
        assertEquals(RearGeometry(976, 596, 290, 100, 450), RearGeometry.resolve(display.copy(cutout = null, corner = null), dump))
    }

    @Test fun `nothing said is the 17 Pro and not known`() {
        assertEquals(RearGeometry.PRO17, RearGeometry.resolve(null, null))
        assertFalse(RearGeometry.known(null, null))
        assertFalse(RearGeometry.known(Reading(0, 0, null, null, null), Reading(null, 572, 296, 97, 450)))
    }

    @Test fun `a size from either source is known`() {
        assertTrue(RearGeometry.known(null, Reading(976, 596, null, null, null)))
    }

    @Test fun `in panel units a Pro Max is the panel's size with lenses scaled`() {
        val u = proMax.inPanelUnits()
        assertEquals(Panel.WIDTH, u.widthPx)
        assertEquals(Panel.HEIGHT, u.heightPx)
        assertEquals(274, u.cutoutPx)
    }
}
