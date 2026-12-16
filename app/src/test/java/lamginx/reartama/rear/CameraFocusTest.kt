package lamginx.reartama.rear

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class CameraFocusTest {
    private fun dump(rear: String, front: String) = """
        |  Display: mDisplayId=1 (organized)
        |  mFocusedApp=ActivityRecord{1 u0 $rear t753}
        |  mImeWindow=null  Display: mDisplayId=0 (organized)
        |  mFocusedApp=ActivityRecord{2 u0 $front t752}
    """.trimMargin()

    private val selfie = "com.android.camera/.fragment.presentation.MainScreenSelfieActivity"
    private val camera = "com.android.camera/.Camera"
    private val pet = "lamginx.reartama.dev/lamginx.reartama.rear.RearActivity"

    @Test fun `camera opened on the front holds the rear with its companion`() =
        assertTrue(FocusDump.cameraHoldsRear(dump(selfie, camera), 1, 0))

    @Test fun `a companion left behind with no camera on the front does not hold the rear`() =
        assertFalse(FocusDump.cameraHoldsRear(dump(selfie, "com.miui.home/.launcher.Launcher"), 1, 0))

    @Test fun `camera opened on the back holds the rear`() =
        assertTrue(FocusDump.cameraHoldsRear(dump(camera, selfie), 1, 0))

    @Test fun `the gallery on the rear holds it`() =
        assertTrue(FocusDump.cameraHoldsRear(dump("com.miui.gallery/.activity.ExternalPhotoPageActivity", selfie), 1, 0))

    @Test fun `anything else on the rear does not`() {
        assertFalse(FocusDump.cameraHoldsRear(dump("com.miui.home/.Rear", camera), 1, 0))
        assertFalse(FocusDump.cameraHoldsRear(dump(pet, camera), 1, 0))
    }

    @Test fun `the camera app on the front is what the viewfinder button follows`() {
        assertTrue(FocusDump.cameraAppFocused(dump(selfie, camera), 0))
        assertTrue(FocusDump.cameraAppFocused(dump(pet, "com.android.camera/.SettingsActivity"), 0))
    }

    @Test fun `the gallery, the companion and the camera on the rear are not`() {
        assertFalse(FocusDump.cameraAppFocused(dump(pet, "com.miui.gallery/.activity.ExternalPhotoPageActivity"), 0))
        assertFalse(FocusDump.cameraAppFocused(dump(camera, selfie), 0))
        assertFalse(FocusDump.cameraAppFocused(dump(camera, "com.miui.home/.launcher.Launcher"), 0))
    }

    @Test fun `front camera in use, but not its companion`() {
        assertTrue(FocusDump.cameraInUse(dump(selfie, camera), 0))
        assertFalse(FocusDump.cameraInUse(dump(camera, selfie), 0))
    }
}
