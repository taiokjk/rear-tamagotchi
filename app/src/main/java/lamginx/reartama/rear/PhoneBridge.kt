package lamginx.reartama.rear

import android.content.Context
import android.media.AudioManager
import android.content.Intent
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.webkit.JavascriptInterface
import android.webkit.WebStorage
import java.io.File
import lamginx.reartama.BuildConfig
import lamginx.reartama.data.AppLanguage
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.PetConfig
import lamginx.reartama.service.TextEntry

/**
 * The JS interface `AndroidPhone`: what the pet's world asks of the phone. The page is our own,
 * but the activity is exported, so nothing here trusts its arguments beyond logging them.
 */
class PhoneBridge(
    private val context: Context,
    private val geometry: RearGeometry,
    private val onSleep: () -> Unit = {},
    private val onOpenCamera: () -> Unit = {},
) {
    private val cameraThrottle = CameraThrottle()
    private val backup = SaveBackup(File(context.filesDir, "backup"))

    @JavascriptInterface
    fun geometry(): String = geometryJson(geometry)

    /** The menu size chosen on the front screen; boot.js reads it before the game lays out. */
    @JavascriptInterface
    fun uiScale(): Float = PetConfig.clampUiScale(ConfigStore.loadFromOtherProcess(context).rearUiScale)

    /** "vi" or "en": the language the page's i18n.js puts the game in, read once as the page loads. */
    @JavascriptInterface
    fun language(): String = AppLanguage.effective(context).tag

    @JavascriptInterface
    fun openCamera() {
        if (!cameraThrottle.allow(SystemClock.elapsedRealtime())) return
        // The window, in front on the rear, starts the camera itself (RearActivity.openCamera).
        onOpenCamera()
    }

    @JavascriptInterface
    fun openNotification(key: String) {
        relayAction(RearActivity.ACTION_OPEN_NOTIFICATION, key)
    }

    @JavascriptInterface
    fun dismissNotification(key: String) {
        relayAction(RearActivity.ACTION_DISMISS_NOTIFICATION, key)
    }

    /** The key is the page's word only: the relay acts on it only if it holds that key. */
    private fun relayAction(action: String, key: String?) {
        if (key.isNullOrEmpty() || key.length > MAX_KEY) return
        context.sendBroadcast(
            Intent(action).setPackage(context.packageName).putExtra(RearActivity.EXTRA_NOTIFICATION_KEY, key),
        )
    }

    /** The page's field wants text from the front screen. Parsed and re-encoded, so only a clean request travels on. */
    @JavascriptInterface
    fun requestText(json: String?) {
        val request = TextEntry.Request.parse(json) ?: return
        context.sendBroadcast(
            Intent(RearActivity.ACTION_TEXT_REQUEST).setPackage(context.packageName)
                .putExtra(RearActivity.EXTRA_JSON, request.toJson()),
        )
    }

    @JavascriptInterface
    fun cancelText(id: String?) {
        if (id.isNullOrEmpty() || id.length > TextEntry.MAX_ID) return
        context.sendBroadcast(
            Intent(RearActivity.ACTION_TEXT_CANCEL).setPackage(context.packageName)
                .putExtra(RearActivity.EXTRA_TEXT_ID, id),
        )
    }

    @JavascriptInterface
    fun saveBackup(json: String) {
        backup.write(json)
    }

    @JavascriptInterface
    fun loadBackup(): String = backup.read() ?: ""

    /** Debug builds only: drops WebView storage so the restore path can be exercised. */
    @JavascriptInterface
    fun debugWipeStorage() {
        if (!BuildConfig.DEBUG) return
        Handler(Looper.getMainLooper()).post { WebStorage.getInstance().deleteAllData() }
    }

    /** The Settings menu's sleep: the window dims and ignores taps until a double tap (RearActivity.beginSleep). */
    @JavascriptInterface
    fun sleep() {
        onSleep()
    }

    @JavascriptInterface
    fun ringerSilent(): Boolean {
        val audio = context.getSystemService(AudioManager::class.java) ?: return false
        return audio.ringerMode != AudioManager.RINGER_MODE_NORMAL
    }

    companion object {
        private const val TAG = "ReartamaPhoneBridge"
        private const val MAX_KEY = 512

        /** The strip along the bottom edge the system keeps for its own gestures. */
        const val BOTTOM_BLOCKED_PX = 93

        fun geometryJson(g: RearGeometry): String =
            """{"widthPx":${g.widthPx},"heightPx":${g.heightPx},"cutoutPx":${g.cutoutPx},""" +
                """"cornerPx":${g.cornerPx},"bottomBlockedPx":$BOTTOM_BLOCKED_PX}"""
    }
}
