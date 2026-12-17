package lamginx.reartama.service

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ButtonPlacementTest {
    private val w = 1208
    private val h = 2624
    private val top = 351
    private val bottom = 1976
    private val size = 120

    private fun settle(x: Int, y: Int) = ButtonPlacement.settle(x, y, size, w, h, top, bottom)

    @Test fun `clear of the viewfinder it stays where it is`() {
        assertEquals(500 to 100, settle(500, 100))
        assertEquals(500 to 2200, settle(500, 2200))
        assertEquals(500 to top - size, settle(500, top - size))
        assertEquals(500 to bottom, settle(500, bottom))
    }

    @Test fun `over the viewfinder it goes to the nearer side of it`() {
        assertEquals(500 to top - size, settle(500, 400))
        assertEquals(500 to top - size, settle(500, top - size + 1))
        assertEquals(500 to bottom, settle(500, 1900))
    }

    @Test fun `it is kept on the screen`() {
        assertEquals(0 to 0, settle(-50, -50))
        assertEquals(w - size to h - size, settle(5000, 5000))
    }

    @Test fun `with no room above it goes below, and the reverse`() {
        assertEquals(10 to 1000, ButtonPlacement.settle(10, 20, size, w, h, 50, 1000))
        assertEquals(10 to 1500 - size, ButtonPlacement.settle(10, 2500, size, w, h, 1500, h - 50))
    }

    @Test fun `a viewfinder that leaves no room either side leaves it be`() =
        assertEquals(10 to 700, ButtonPlacement.settle(10, 700, size, w, h, 50, h - 50))

    @Test fun `it starts right of the camera's rear-display button, level with it`() {
        val (x, y) = ButtonPlacement.initial(size, 24, 192, 72, w, h, top, bottom)
        assertEquals(192 + 24, x)
        assertEquals(72 - size / 2, y)
    }

    @Test fun `started over the viewfinder, it is still clear of it`() {
        val (_, y) = ButtonPlacement.initial(size, 24, 192, 72, w, h, 60, bottom)
        assertEquals(bottom, y)
    }

    @Test fun `started past the top of the screen, it is kept on it`() {
        val (_, y) = ButtonPlacement.initial(size, 24, 192, 20, w, h, top, bottom)
        assertEquals(0, y)
    }

    @Test fun `the camera is asked about while one is open, just closed, or the app is in front`() {
        assertTrue(CameraWatch.keepPolling(camerasOpen = 1, sinceLastCloseMs = 60_000, cameraInFront = false))
        assertTrue(CameraWatch.keepPolling(camerasOpen = 0, sinceLastCloseMs = 1_000, cameraInFront = false))
        assertTrue(CameraWatch.keepPolling(camerasOpen = 0, sinceLastCloseMs = 60_000, cameraInFront = true))
        assertFalse(CameraWatch.keepPolling(camerasOpen = 0, sinceLastCloseMs = 3_000, cameraInFront = false))
    }

    @Test fun `a camera open on an unlocked phone is somebody framing a picture`() {
        assertTrue(CameraWatch.inUse(camerasOpen = 1, sinceLastCloseMs = 60_000, locked = false))
        assertTrue(CameraWatch.inUse(camerasOpen = 0, sinceLastCloseMs = 1_000, locked = false))
        assertFalse(CameraWatch.inUse(camerasOpen = 0, sinceLastCloseMs = 3_000, locked = false))
        assertFalse(CameraWatch.inUse(camerasOpen = 1, sinceLastCloseMs = 60_000, locked = true))
    }

    @Test fun `asked often just after a camera opened or closed, then seldom`() {
        assertEquals(CameraWatch.SETTLING_POLL_MS, CameraWatch.pollDelay(500))
        assertEquals(CameraWatch.STEADY_POLL_MS, CameraWatch.pollDelay(3_000))
    }
}
