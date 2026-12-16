package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

class MirrorLayoutTest {
    private val srcW = 1208
    private val srcH = 2624
    private val top = 0.134f
    private val bottom = 0.753f

    private fun viewfinder(fill: Boolean) = MirrorLayout.of(srcW, srcH, top, bottom, 300, 0, 600, 596, fill)

    @Test fun `fitted, the band is whole inside the area and centred in it`() {
        val l = viewfinder(fill = false)
        assertEquals(596, l.viewportH)
        assertTrue(l.viewportW < 600)
        assertEquals(300 + (600 - l.viewportW) / 2, l.viewportX)
        assertEquals(0, l.viewportY)
        val band = srcW / ((bottom - top) * srcH)
        assertEquals(band, l.viewportW.toFloat() / l.viewportH, 0.01f)
    }

    @Test fun `the picture is the whole main display, shifted so the band is what shows`() {
        val l = viewfinder(fill = false)
        val scale = l.textureW.toFloat() / srcW
        assertEquals(scale, l.textureH.toFloat() / srcH, 0.002f)
        assertEquals(l.viewportW, l.textureW)
        assertEquals(0, l.textureX)
        assertTrue(abs(-l.textureY - top * srcH * scale) <= 1.5f)
        assertTrue(abs(-l.textureY + l.viewportH - bottom * srcH * scale) <= 1.5f)
    }

    @Test fun `filling covers the area and crops about the band's centre`() {
        val l = MirrorLayout.of(srcW, srcH, top, bottom, 0, 0, 900, 596, fill = true)
        assertEquals(0, l.viewportX)
        assertEquals(0, l.viewportY)
        assertEquals(900, l.viewportW)
        assertEquals(596, l.viewportH)
        assertEquals(900, l.textureW)
        val scale = 900f / srcW
        val centre = (top + bottom) / 2f * srcH * scale
        assertTrue(abs(-l.textureY + 298 - centre) <= 1.5f)
    }

    @Test fun `the whole display is fitted with nothing shifted`() {
        val l = MirrorLayout.of(srcW, srcH, 0f, 1f, 300, 0, 600, 596, fill = false)
        assertEquals(596, l.viewportH)
        assertEquals(0, l.textureX)
        assertEquals(0, l.textureY)
        assertEquals(l.viewportW, l.textureW)
        assertEquals(l.viewportH, l.textureH)
    }

    @Test fun `the capture is the main display's shape, even, and no larger than it is drawn`() {
        val l = viewfinder(fill = false)
        assertEquals(0, l.bufferW % 2)
        assertEquals(0, l.bufferH % 2)
        assertTrue(abs(l.bufferW - l.textureW) <= 1)
        assertTrue(abs(l.bufferH - l.textureH) <= 1)
        assertEquals(srcW.toFloat() / srcH, l.bufferW.toFloat() / l.bufferH, 0.01f)
    }

    @Test fun `a rear larger than the main display does not enlarge the capture`() {
        val l = MirrorLayout.of(100, 200, 0f, 1f, 0, 0, 400, 400, fill = false)
        assertEquals(100, l.bufferW)
        assertEquals(200, l.bufferH)
        assertEquals(200, l.textureW)
        assertEquals(400, l.textureH)
    }

    @Test fun `mode names parse, and anything else is off`() {
        assertEquals(MirrorMode.VIEWFINDER, MirrorMode.parse("VIEWFINDER"))
        assertEquals(MirrorMode.FULL, MirrorMode.parse("FULL"))
        assertEquals(MirrorMode.OFF, MirrorMode.parse(null))
        assertEquals(MirrorMode.OFF, MirrorMode.parse("sideways"))
    }
}
