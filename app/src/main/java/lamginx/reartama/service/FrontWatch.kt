package lamginx.reartama.service

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.os.Process
import android.util.Log

/**
 * Whether the camera app is what the user is looking at, read from Android's usage events
 * ("Usage access", a switch the user turns on once in Settings; Setup's checklist). Without it
 * there is no answer, and the viewfinder button goes up over anything that has a camera open.
 *
 * The events are read from where the last reading ended and replayed ([ResumedActivities]).
 */
class FrontWatch(private val context: Context) {

    private val usage = context.getSystemService(UsageStatsManager::class.java)
    private val resumed = ResumedActivities()
    private var readFrom = 0L

    /** What the camera app has resumed; null when the app may not read usage events (or reading them failed). */
    @Synchronized
    fun read(): ResumedActivities? {
        if (!allowed(context)) {
            readFrom = 0L
            resumed.clear()
            return null
        }
        val now = System.currentTimeMillis()
        if (readFrom == 0L) readFrom = now - LOOKBACK_MS
        return try {
            val events = usage.queryEvents(readFrom, now + 1)
            val event = UsageEvents.Event()
            while (events.getNextEvent(event)) {
                resumed.see(event.eventType, event.packageName, event.className)
                readFrom = maxOf(readFrom, event.timeStamp + 1)
            }
            resumed
        } catch (e: Exception) {
            Log.w(TAG, "usage events could not be read: $e")
            null
        }
    }

    companion object {
        private const val TAG = "ReartamaFront"

        /** How far back the first reading goes for an activity that came to the front and stayed. */
        private const val LOOKBACK_MS = 6 * 60 * 60_000L

        fun allowed(context: Context): Boolean =
            context.getSystemService(AppOpsManager::class.java)
                .unsafeCheckOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), context.packageName) ==
                AppOpsManager.MODE_ALLOWED
    }
}

/** The activities that are resumed now, as the usage events told it. Pure. */
class ResumedActivities {
    private val resumed = HashSet<String>()

    fun see(eventType: Int, pkg: String?, cls: String?) {
        if (eventType == UsageEvents.Event.DEVICE_SHUTDOWN) { resumed.clear(); return }
        if (pkg == null || cls == null) return
        when (eventType) {
            UsageEvents.Event.ACTIVITY_RESUMED -> resumed.add("$pkg/$cls")
            UsageEvents.Event.ACTIVITY_PAUSED, UsageEvents.Event.ACTIVITY_STOPPED -> resumed.remove("$pkg/$cls")
        }
    }

    fun clear() = resumed.clear()

    /** The camera app proper (its viewfinder, or a page of its own) is resumed, on whichever display. */
    fun cameraResumed(): Boolean = resumed.any { it.startsWith("$CAMERA_PACKAGE/") && it != COMPANION }

    /**
     * The camera's companion page is resumed: what it puts on the rear when it was opened on
     * the front, and on the front when it was opened on the rear. The events do not say which
     * display an activity is on, so with this up, where the camera is, is for whoever opened
     * it to say ([cameraInFront]).
     */
    fun companionResumed(): Boolean = COMPANION in resumed

    /**
     * The camera app has the front screen. [openedOnRear] is asked only when it matters: the
     * pet's window put the camera on the rear itself, so what the front has is the companion.
     */
    fun cameraInFront(openedOnRear: () -> Boolean): Boolean =
        cameraResumed() && !(companionResumed() && openedOnRear())

    companion object {
        const val CAMERA_PACKAGE = "com.android.camera"
        const val COMPANION = "$CAMERA_PACKAGE/com.android.camera.fragment.presentation.MainScreenSelfieActivity"
    }
}
