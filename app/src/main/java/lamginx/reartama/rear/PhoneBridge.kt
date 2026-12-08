package lamginx.reartama.rear

import android.content.Context
import android.media.AudioManager
import android.util.Log
import android.webkit.JavascriptInterface

/**
 * The JS interface `AndroidPhone`: what the pet's world asks of the phone. The page is our own,
 * but the activity is exported, so nothing here trusts its arguments beyond logging them.
 */
class PhoneBridge(private val context: Context, private val geometry: RearGeometry) {

    @JavascriptInterface
    fun geometry(): String = geometryJson(geometry)

    @JavascriptInterface
    fun openCamera() {
        Log.i(TAG, "openCamera (wired in a later task)")
    }

    @JavascriptInterface
    fun openNotification(key: String) {
        Log.i(TAG, "openNotification (wired in a later task)")
    }

    @JavascriptInterface
    fun dismissNotification(key: String) {
        Log.i(TAG, "dismissNotification (wired in a later task)")
    }

    @JavascriptInterface
    fun saveBackup(json: String) {
        // Until the backup task: nothing is kept.
    }

    @JavascriptInterface
    fun loadBackup(): String = ""

    @JavascriptInterface
    fun ringerSilent(): Boolean {
        val audio = context.getSystemService(AudioManager::class.java) ?: return false
        return audio.ringerMode != AudioManager.RINGER_MODE_NORMAL
    }

    companion object {
        private const val TAG = "ReartamaPhoneBridge"

        /** The strip along the bottom edge the system keeps for its own gestures. */
        const val BOTTOM_BLOCKED_PX = 93

        fun geometryJson(g: RearGeometry): String =
            """{"widthPx":${g.widthPx},"heightPx":${g.heightPx},"cutoutPx":${g.cutoutPx},""" +
                """"cornerPx":${g.cornerPx},"bottomBlockedPx":$BOTTOM_BLOCKED_PX}"""
    }
}
