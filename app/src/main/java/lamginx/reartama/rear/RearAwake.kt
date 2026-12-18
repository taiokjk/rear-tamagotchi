package lamginx.reartama.rear

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.util.Log
import android.view.Display

/**
 * Keeps the rear lit for the pet. HyperOS's own rear timeout (`subscreen_display_time`, ten
 * seconds stock) cannot be written by an ordinary app, and it does not honour keep-screen-on or
 * a held screen wake lock on the rear (measured 2026-12-16: both asleep at ten seconds, the lock
 * shown DISABLED). What it does honour is the user-activity poke of a screen wake lock let go
 * with ON_AFTER_RELEASE, so one is taken and let go every [POKE_MS] while the pet should be lit.
 * Left alone for [IDLE_MS] the pokes stop, and HyperOS dims and sleeps the rear by itself.
 */
class RearAwake(context: Context, display: Display, private val wanted: () -> Boolean) {

    private val handler = Handler(Looper.getMainLooper())
    private var lastActivityAt = SystemClock.elapsedRealtime()
    private var running = false

    @Suppress("DEPRECATION")
    private val lock = runCatching {
        context.applicationContext.createDisplayContext(display).getSystemService(PowerManager::class.java)
            .newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ON_AFTER_RELEASE, "reartama:awake")
            .apply { setReferenceCounted(false) }
    }.onFailure { Log.w(TAG, "no wake lock for the rear: ${it.message}") }.getOrNull()

    private val tick = object : Runnable {
        override fun run() {
            if (!running) return
            if (keepLit(wanted(), SystemClock.elapsedRealtime() - lastActivityAt)) poke()
            handler.postDelayed(this, POKE_MS)
        }
    }

    /** A touch, or the rear lighting up: the idle clock starts again. */
    fun activity() { lastActivityAt = SystemClock.elapsedRealtime() }

    fun start() {
        if (running) return
        running = true
        handler.post(tick)
    }

    fun stop() {
        running = false
        handler.removeCallbacks(tick)
    }

    private fun poke() {
        val l = lock ?: return
        runCatching { l.acquire(1_000); l.release() }.onFailure { Log.w(TAG, "poke failed: ${it.message}") }
    }

    companion object {
        private const val TAG = "ReartamaAwake"

        /** Well inside HyperOS's stock ten seconds, and before its dim (the last 30%). */
        const val POKE_MS = 5_000L

        /** The pet's rear timeout: five minutes after the last touch or wake. */
        const val IDLE_MS = 5 * 60_000L

        /** Whether the rear is to be kept lit: the window wants it, and it was used recently enough. */
        fun keepLit(wanted: Boolean, idleMs: Long): Boolean = wanted && idleMs < IDLE_MS
    }
}
