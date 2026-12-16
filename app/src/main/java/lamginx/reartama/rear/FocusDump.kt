package lamginx.reartama.rear

/**
 * Parses `dumpsys window displays` for the app that has focus on one display.
 *
 * Each display's section opens with its id and carries the focused activity a few lines
 * further down, as on Android 16:
 *
 *     Display: mDisplayId=1 (organized)
 *       ...
 *       mFocusedApp=ActivityRecord{210822154 u0 com.android.camera/.Camera t72093}
 *
 * Used by the keep-alive, so a camera in front of the pet's window is left alone rather than
 * covered by a re-placement.
 */
object FocusDump {

    private val displayLine = Regex("""mDisplayId=(\d+)""")
    private val focusComponent = Regex("""mFocusedApp=ActivityRecord\{\S+ u\d+ ([^\s/}]+/[^\s}]+)""")

    /** The camera, and the gallery it opens by itself for the picture just taken. */
    val CAMERA_FRONTS = setOf("com.android.camera", "com.miui.gallery")

    /**
     * The camera's front-screen companion: what the camera puts on the front when it was opened
     * on the rear, and on the rear when it was opened on the front.
     */
    const val SELFIE_COMPANION = ".fragment.presentation.MainScreenSelfieActivity"

    /** The camera itself, not just its companion, has [displayId]'s focus. */
    fun cameraInUse(dump: String, displayId: Int): Boolean {
        val c = focusedComponent(dump, displayId) ?: return false
        return c.substringBefore('/') in CAMERA_FRONTS && !c.endsWith(SELFIE_COMPANION)
    }

    /**
     * The system camera app itself has [displayId]'s focus: the viewfinder (or a page of the
     * camera's own), not the gallery and not the companion. What the viewfinder button follows.
     */
    fun cameraAppFocused(dump: String, displayId: Int): Boolean {
        val c = focusedComponent(dump, displayId) ?: return false
        return c.substringBefore('/') == CAMERA_PACKAGE && !c.endsWith(SELFIE_COMPANION)
    }

    const val CAMERA_PACKAGE = "com.android.camera"

    /**
     * Whether the camera in front of the pet on [rearId] is one to leave alone, whoever opened it.
     *
     * Opened on the front, the camera puts MainScreenSelfieActivity on the rear by itself and
     * finishes everything the moment that is covered (measured 2026-12-11: front camera opened
     * 10:04:02.27, keep-alive re-placed the pet 03.55, camera finishAndRemoveTask 04.26). So the
     * camera on the rear is left alone — except a companion whose front camera is no longer
     * in use, which would otherwise hold the rear for good.
     */
    fun cameraHoldsRear(dump: String, rearId: Int, frontId: Int): Boolean {
        val c = focusedComponent(dump, rearId) ?: return false
        if (c.substringBefore('/') !in CAMERA_FRONTS) return false
        return !c.endsWith(SELFIE_COMPANION) || cameraInUse(dump, frontId)
    }

    /** `package/activity` of the focused app on [displayId], as the dump writes it. */
    fun focusedComponent(dump: String, displayId: Int): String? {
        var inDisplay = false
        for (line in dump.lineSequence()) {
            val id = displayLine.find(line)?.groupValues?.get(1)
            if (id != null) inDisplay = id == displayId.toString()
            if (inDisplay) focusComponent.find(line)?.let { return it.groupValues[1] }
        }
        return null
    }
}
