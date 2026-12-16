package lamginx.reartama.rear

import lamginx.reartama.rear.EdgeSwipe.Gesture
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class EdgeSwipeTest {
    private val w = 900
    private val h = 596
    private val swipe = EdgeSwipe()

    private fun drag(x0: Float, y0: Float, x1: Float, y1: Float): Gesture? {
        swipe.down(x0, y0, w, h)
        return swipe.move(x1, y1, h)
    }

    @Test fun `down from the top edge`() =
        assertEquals(Gesture.DOWN_FROM_TOP, drag(450f, 10f, 455f, 200f))

    @Test fun `a drag down that starts inside the screen is the game's`() =
        assertNull(drag(450f, 120f, 450f, 500f))

    @Test fun `a short pull from the top edge is nothing yet`() =
        assertNull(drag(450f, 10f, 450f, 90f))

    @Test fun `a slanted drag from the top edge is not a swipe`() =
        assertNull(drag(450f, 10f, 650f, 200f))

    @Test fun `up from anywhere`() {
        assertEquals(Gesture.UP, drag(450f, 400f, 440f, 200f))
        assertEquals(Gesture.UP, drag(100f, 590f, 100f, 300f))
    }

    @Test fun `in from either side`() {
        assertEquals(Gesture.IN_FROM_SIDE, drag(5f, 300f, 200f, 310f))
        assertEquals(Gesture.IN_FROM_SIDE, drag(895f, 300f, 700f, 290f))
    }

    @Test fun `sideways from the middle, or outwards from an edge, is nothing`() {
        assertNull(drag(450f, 300f, 700f, 300f))
        assertNull(drag(895f, 300f, 899f, 300f))
        assertNull(drag(200f, 300f, 5f, 300f))
    }

    @Test fun `one touch gives one gesture`() {
        assertEquals(Gesture.DOWN_FROM_TOP, drag(450f, 10f, 450f, 200f))
        assertNull(swipe.move(450f, 10f, h))
        assertNull(swipe.move(450f, 400f, h))
    }

    @Test fun `a touch that ended, or gained a finger, gives none`() {
        swipe.down(450f, 10f, w, h)
        swipe.end()
        assertNull(swipe.move(450f, 300f, h))
    }

    @Test fun `a window with no size yet reads nothing`() {
        swipe.down(0f, 0f, 0, 0)
        assertNull(swipe.move(0f, 300f, 0))
    }
}
