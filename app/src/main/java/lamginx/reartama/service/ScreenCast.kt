package lamginx.reartama.service

import android.content.Context
import android.content.Intent
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Binder
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.Process
import android.util.Log
import android.view.Surface
import lamginx.reartama.IRearMirror

/**
 * The capture of the main display that the rear window's mirror draws, as an ordinary app has
 * it: Android's screen capture (MediaProjection), which the user allows in a system prompt
 * ([lamginx.reartama.ui.CastConsentActivity]) and the system shows in the status bar.
 *
 * One allowance is one projection, and a projection makes its virtual display once (Android 14):
 * that display is kept and handed each mirror's Surface in turn, so a mirror put straight back
 * needs no second prompt. It ends when the system or the user stops it (the status bar, and
 * locking the phone), on [release], and by itself once no mirror has used it for [IDLE_MS]:
 * a mirror turned off ends it, and the next one asks again.
 *
 * [begin] needs the service already in the foreground as a media projection one.
 */
class ScreenCast(context: Context, private val onEnded: () -> Unit) {

    private val manager = context.getSystemService(MediaProjectionManager::class.java)
    private val main = Handler(Looper.getMainLooper())
    private val lock = Any()
    private var projection: MediaProjection? = null
    private var display: VirtualDisplay? = null
    private var client: IBinder? = null

    private val idle = Runnable {
        Log.i(TAG, "no mirror for a while: the capture is let go")
        release()
    }

    private val clientDeath = IBinder.DeathRecipient { stopFor(synchronized(lock) { client }) }

    private val callback = object : MediaProjection.Callback() {
        override fun onStop() = release()
    }

    val active: Boolean get() = synchronized(lock) { projection != null }

    /** What the rear window's process is handed: these two calls and nothing else of the app. */
    val binder: IBinder = object : IRearMirror.Stub() {
        override fun start(surface: Surface?, width: Int, height: Int, client: IBinder?): Boolean {
            if (Binder.getCallingUid() != Process.myUid()) return false
            if (surface == null || client == null || width <= 0 || height <= 0) return false
            synchronized(lock) {
                val p = projection ?: return false
                main.removeCallbacks(idle)
                unlinkClient()
                return try {
                    val d = display
                    if (d == null) {
                        display = p.createVirtualDisplay(
                            NAME, width, height, DPI, DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, surface, null, null,
                        )
                    } else {
                        d.resize(width, height, DPI)
                        d.surface = surface
                    }
                    this@ScreenCast.client = client
                    runCatching { client.linkToDeath(clientDeath, 0) }
                    true
                } catch (e: Exception) {
                    Log.w(TAG, "the main display could not be mirrored: $e")
                    false
                }
            }
        }

        override fun stop(client: IBinder?) {
            if (Binder.getCallingUid() != Process.myUid()) return
            stopFor(client)
        }
    }

    /** Takes up the user's allowance ([resultCode] and [data] of the prompt). False when the system gave no capture for it. */
    fun begin(resultCode: Int, data: Intent): Boolean {
        val p = try { manager.getMediaProjection(resultCode, data) } catch (e: Exception) {
            Log.w(TAG, "no capture for the allowance: $e")
            null
        } ?: return false
        release()
        p.registerCallback(callback, main)
        synchronized(lock) { projection = p }
        main.postDelayed(idle, IDLE_MS)
        Log.i(TAG, "screen capture allowed")
        return true
    }

    /** Ends the capture; nothing is captured after this returns. [onEnded] is told if there was one. */
    fun release() {
        val p = synchronized(lock) {
            val p = projection ?: return
            projection = null
            unlinkClient()
            runCatching { display?.release() }
            display = null
            p
        }
        main.removeCallbacks(idle)
        runCatching { p.unregisterCallback(callback) }
        runCatching { p.stop() }
        Log.i(TAG, "screen capture ended")
        main.post(onEnded)
    }

    /** The mirror of [who] is over: the display keeps no Surface, and the capture waits for the next one. */
    private fun stopFor(who: IBinder?) {
        synchronized(lock) {
            if (who == null || client != who) return
            unlinkClient()
            runCatching { display?.surface = null }
            if (projection != null) {
                main.removeCallbacks(idle)
                main.postDelayed(idle, IDLE_MS)
            }
        }
    }

    private fun unlinkClient() {
        runCatching { client?.unlinkToDeath(clientDeath, 0) }
        client = null
    }

    private companion object {
        const val TAG = "ReartamaCast"
        const val NAME = "reartama mirror"
        const val DPI = 320

        /**
         * Short: for as long as there is a capture, Android hides what notifications say (its
         * screen share protection), mirror or no mirror. Long enough for a mirror that is taken
         * down and put straight back (laid out again, or raised over the camera's rear page
         * again) to go on without a second prompt.
         */
        const val IDLE_MS = 3_000L
    }
}
