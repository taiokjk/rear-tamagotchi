package lamginx.reartama.rear

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.os.SystemClock
import android.provider.Settings
import android.util.Log
import android.view.Display

/**
 * Keeps the rear lit for the pet's two stages, bright and then dimmed ([LitClock]), for a
 * notice's time, and for a mirror as long as it shows ([held]). The off is HyperOS's own: its
 * rear timeout (`subscreen_display_time`, ten seconds stock) after the last user activity.
 *
 * HyperOS does not honour keep-screen-on or a held screen wake lock on the rear (measured
 * 2026-12-16: both asleep at ten seconds, the lock shown DISABLED). What it does honour is the
 * user-activity poke of a screen wake lock let go with ON_AFTER_RELEASE, so that is what keeps
 * it lit, the last one placed so that the timeout ends on the off. HyperOS does not dim the
 * rear either, and nothing an ordinary app may do sleeps it sooner than its timeout, so the
 * window is asked for a veil ([onVeil]): dimming for the second stage, dark where the pet's
 * time is up and the timeout has not yet run out.
 *
 * Main thread only.
 */
class RearAwake(
    private val context: Context,
    display: Display,
    private val wanted: () -> Boolean,
    private val held: () -> Boolean,
    private val onVeil: (LitClock.Veil) -> Unit,
) {

    private val handler = Handler(Looper.getMainLooper())
    private val clock = LitClock(systemTimeout(), now())
    private var running = false
    private var veil = LitClock.Veil.NONE

    @Suppress("DEPRECATION")
    private val lock = runCatching {
        context.applicationContext.createDisplayContext(display).getSystemService(PowerManager::class.java)
            .newWakeLock(PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ON_AFTER_RELEASE, "reartama:awake")
            .apply { setReferenceCounted(false) }
    }.onFailure { Log.w(TAG, "no wake lock for the rear: ${it.message}") }.getOrNull()

    private val tick = Runnable { step() }

    /** [tick] is posted. Without one nothing counts: no poke, no dim, HyperOS's bare timeout. */
    private var counting = false

    private fun later(ms: Long) {
        counting = true
        handler.postDelayed(tick, ms)
    }

    private fun step() {
        handler.removeCallbacks(tick)
        counting = false
        if (!running) return
        if (!wanted()) {
            show(LitClock.Veil.NONE)
            return
        }
        if (held()) {
            poke()
            show(LitClock.Veil.NONE)
            later(LitClock.POKE_MS)
            return
        }
        val s = clock.step(now())
        if (s.poke) poke()
        show(s.veil)
        s.nextMs?.let { later(it) }
    }

    private fun show(next: LitClock.Veil) {
        if (next == veil) return
        veil = next
        onVeil(next)
    }

    /** A touch: both stages start again. True when it found the window veiled dark, which it no longer is. */
    fun activity(): Boolean {
        clock.touch(now())
        // Unveiled and counting, the tick that is posted reads the new time. Not counting (the
        // window was not wanted when it last looked, a Settings sleep since ended), it starts here.
        if (veil == LitClock.Veil.NONE && counting) return false
        val wasDark = veil == LitClock.Veil.DARK
        step()
        return wasDark
    }

    /** What [wanted] or [held] answer has changed. */
    fun refresh() = step()

    /** The rear lit up, or the window came to the front of it: the user's doing unless [quiet] says otherwise. */
    fun shown() { clock.shown(now()); step() }

    /** The app is waking the rear by itself (a notification, the relight after a lock). */
    fun quiet() { clock.quiet(now()); step() }

    /** A notification arrived: the rear is held for the envelope's time. */
    fun notice() { clock.notice(now()); step() }

    fun start() {
        if (running) return
        running = true
        clock.timeoutMs = systemTimeout()
        step()
    }

    fun stop() {
        running = false
        handler.removeCallbacks(tick)
        counting = false
        show(LitClock.Veil.NONE)
    }

    private fun poke() {
        val l = lock ?: return
        runCatching { l.acquire(1_000); l.release() }.onFailure { Log.w(TAG, "poke failed: ${it.message}") }
    }

    private fun now() = SystemClock.elapsedRealtime()

    /** HyperOS's rear timeout: readable, though not writable. */
    private fun systemTimeout(): Long = runCatching {
        Settings.System.getInt(context.contentResolver, SUBSCREEN_TIMEOUT, STOCK_TIMEOUT_MS).toLong()
    }.getOrDefault(STOCK_TIMEOUT_MS.toLong()).coerceIn(MIN_TIMEOUT_MS, MAX_TIMEOUT_MS)

    private companion object {
        const val TAG = "ReartamaAwake"
        const val SUBSCREEN_TIMEOUT = "subscreen_display_time"
        const val STOCK_TIMEOUT_MS = 10_000
        const val MIN_TIMEOUT_MS = 3_000L
        const val MAX_TIMEOUT_MS = 120_000L
    }
}
