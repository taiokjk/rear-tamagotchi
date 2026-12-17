package lamginx.reartama.rear

import android.app.Activity
import android.app.ActivityManager
import android.app.ActivityOptions
import android.app.KeyguardManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.hardware.display.DisplayManager
import android.os.Handler
import android.os.HandlerThread
import android.os.PowerManager
import android.util.Log
import android.view.Display
import lamginx.reartama.Panel
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * Puts the pet's window on the rear display and keeps track of it, as the app itself: no shell,
 * no Shizuku, no developer options. What HyperOS (OS4.0, Android 17) lets an ordinary app do
 * there, measured on a Xiaomi 18 Pro 2026-12-16:
 *
 *  - START AN ACTIVITY on the rear with a launch display id ("Launching on SubScreen via
 *    options"), from the background too while the app may draw over other apps
 *    (BAL_ALLOW_SAW_PERMISSION). NOT while the keyguard is up: the start is aborted ("aborted
 *    activity ... show on rear display"), rear lit or not. A window already there stays there
 *    through a lock, and when HyperOS puts its own rear screen over it (it does as the rear
 *    goes to sleep, for its always-on face), its task can be moved to the front again, keyguard
 *    or not (measured 2026-12-17).
 *  - WAKE the rear alone, with a screen wake lock taken through a context of that display
 *    (its power group is its own; the front stays asleep).
 *  - NOT an overlay window ("Not allow non-system app ... add window type = 2038 on rear
 *    display"), and not HyperOS's rear settings: the window keeps itself lit ([RearAwake]) and
 *    sets its own brightness.
 *
 * The blocking call ([isAlive]) must not run on the main thread.
 */
class RearHost(private val context: Context) {

    private val displays = context.getSystemService(DisplayManager::class.java)
    private val keyguard = context.getSystemService(KeyguardManager::class.java)

    /** The rear display's id, or -1 when this phone has none (display 1 is the rear on a Xiaomi 17 / 18 Pro). */
    fun rearDisplayId(): Int = if (displays.getDisplay(Panel.DISPLAY_ID) != null) Panel.DISPLAY_ID else -1

    val ready: Boolean get() = rearDisplayId() >= 0

    /** HyperOS refuses a start on the rear while this is true; a window already there can still be raised. */
    val locked: Boolean get() = keyguard.isKeyguardLocked

    /**
     * Whether the rear is awake. NOT its display state: asleep, HyperOS shows its always-on face
     * there, and while the phone is held that face is drawn on a display that still reads ON
     * (it only reads DOZE or OFF once the phone is put down or pocketed). The power manager of
     * the rear's own context answers for the rear alone, and says asleep the moment it naps
     * (measured 2026-12-17: true awake with the front asleep, false two seconds into a nap
     * with the display still ON).
     */
    fun rearAwake(): Boolean {
        val display = displays.getDisplay(Panel.DISPLAY_ID) ?: return false
        return runCatching {
            context.createDisplayContext(display).getSystemService(PowerManager::class.java).isInteractive
        }.getOrDefault(display.state == Display.STATE_ON)
    }

    /**
     * Starts the window on the rear, or brings the one already there to the front of it (it is
     * singleTask). [light]: somebody asked for it, so the rear is lit too. False when nothing was
     * started: no rear display, the keyguard is up with no window left to raise, or the system refused.
     */
    fun place(light: Boolean): Boolean {
        val id = rearDisplayId()
        if (id < 0) { Log.w(TAG, "no rear display on this phone"); return false }
        if (locked) return raise()
        return try {
            context.startActivity(
                Intent(context, RearActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                ActivityOptions.makeBasic().setLaunchDisplayId(id).toBundle(),
            )
            if (light) wake()
            true
        } catch (e: Exception) {
            Log.e(TAG, "the window could not be started on display $id", e)
            false
        }
    }

    /**
     * Under the keyguard a start on the rear is refused, but a window that is already there,
     * behind HyperOS's own rear screen, can be asked to the front of its display again.
     */
    private fun raise(): Boolean {
        val task = runCatching {
            context.getSystemService(ActivityManager::class.java).appTasks
                .firstOrNull { it.taskInfo.baseActivity?.className == RearActivity::class.java.name }
        }.getOrNull()
        if (task == null) { Log.i(TAG, "the phone is locked and there is no window to raise: it is placed at the unlock"); return false }
        return try {
            task.moveToFront()
            Log.i(TAG, "the phone is locked: asked the window back to the front of the rear")
            true
        } catch (e: Exception) {
            Log.w(TAG, "the window could not be raised under the lock: $e")
            false
        }
    }

    /** Takes the window down. */
    fun hide() {
        context.sendBroadcast(Intent(RearActivity.ACTION_FINISH).setPackage(context.packageName))
    }

    /**
     * Lights the rear, and only the rear. The lock is let go at once: staying lit is the
     * window's own business ([RearAwake]).
     */
    @Suppress("DEPRECATION")
    fun wake(): Boolean {
        val display = displays.getDisplay(Panel.DISPLAY_ID) ?: return false
        return try {
            context.createDisplayContext(display).getSystemService(PowerManager::class.java)
                .newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP, WAKE_TAG)
                .acquire(WAKE_HOLD_MS)
            true
        } catch (e: Exception) {
            Log.w(TAG, "could not wake the rear: ${e.message}")
            false
        }
    }

    /** What the window answered a ping with; null when nothing answered (no window, or its process is gone). */
    fun ask(): RearActivity.Report? {
        val done = CountDownLatch(1)
        var report: RearActivity.Report? = null
        val result = object : BroadcastReceiver() {
            override fun onReceive(c: Context?, intent: Intent?) {
                if (resultCode == Activity.RESULT_OK) report = RearActivity.Report.parse(resultData)
                done.countDown()
            }
        }
        context.sendOrderedBroadcast(
            Intent(RearActivity.ACTION_PING).setPackage(context.packageName),
            null, result, replies, Activity.RESULT_CANCELED, null, null,
        )
        done.await(PING_TIMEOUT_MS, TimeUnit.MILLISECONDS)
        return report
    }

    /** Whether the window is up and showing on the rear, as far as it can be told ([RearPresence]). Blocks. */
    fun isAlive(): Boolean = RearPresence.alive(ask(), Panel.DISPLAY_ID, rearAwake())

    private companion object {
        const val TAG = "ReartamaHost"
        const val WAKE_TAG = "reartama:wake"
        const val WAKE_HOLD_MS = 1_000L
        const val PING_TIMEOUT_MS = 1_500L

        /** Ping answers land here, so a caller may wait for one on any other thread. */
        val replies: Handler by lazy { Handler(HandlerThread("rear-ping").apply { start() }.looper) }
    }
}

/** Pure reading of a window's [RearActivity.Report]: is the pet where it should be? */
object RearPresence {
    /**
     * False only when the window is definitely not showing on a rear that is lit: nothing
     * answered, or it is stopped behind something that is not the camera it opened itself.
     * A dark rear stops the window too, and that is not a fault. On another display it is the
     * window's own to say (ACTION_STRANDED) and to end.
     */
    fun alive(report: RearActivity.Report?, rearDisplayId: Int, rearLit: Boolean): Boolean {
        if (report == null) return false
        if (report.displayId != rearDisplayId) return true
        if (report.started || report.cameraOut) return true
        return !rearLit
    }
}
