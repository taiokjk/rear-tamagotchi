package lamginx.reartama.service

import android.app.usage.UsageEvents.Event
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ResumedActivitiesTest {
    private val camera = "com.android.camera"
    private val main = "com.android.camera.Camera"
    private val companion = "com.android.camera.fragment.presentation.MainScreenSelfieActivity"

    private fun ResumedActivities.inFront(openedOnRear: Boolean = false) = cameraInFront { openedOnRear }

    @Test fun `the camera app resumed is the camera app in front`() {
        val r = ResumedActivities()
        assertFalse(r.inFront())
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        assertTrue(r.inFront())
    }

    @Test fun `paused or stopped it is not`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.ACTIVITY_PAUSED, camera, main)
        assertFalse(r.inFront())
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.ACTIVITY_STOPPED, camera, main)
        assertFalse(r.inFront())
    }

    @Test fun `another app with a camera open is not the camera app`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, "com.tencent.mm", "com.tencent.mm.ui.Scanner")
        assertFalse(r.inFront())
    }

    @Test fun `the pet resuming on the rear does not take the camera off the front`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.ACTIVITY_RESUMED, "lamginx.reartama", "lamginx.reartama.rear.RearActivity")
        assertTrue(r.inFront())
    }

    @Test fun `opened on the front, its companion on the rear changes nothing`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.ACTIVITY_RESUMED, camera, companion)
        assertTrue(r.inFront(openedOnRear = false))
    }

    @Test fun `opened on the rear by the pet, the front has only the companion`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.ACTIVITY_RESUMED, camera, companion)
        assertFalse(r.inFront(openedOnRear = true))
    }

    @Test fun `the companion alone is not the camera`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, companion)
        assertFalse(r.inFront())
    }

    @Test fun `who opened it is asked only with the companion up`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        assertTrue(r.cameraInFront { error("not asked") })
    }

    @Test fun `a shutdown leaves nothing resumed`() {
        val r = ResumedActivities()
        r.see(Event.ACTIVITY_RESUMED, camera, main)
        r.see(Event.DEVICE_SHUTDOWN, "android", null)
        assertFalse(r.inFront())
    }
}
