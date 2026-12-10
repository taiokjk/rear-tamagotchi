package lamginx.reartama.rear

import android.app.Activity
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.res.Configuration
import android.graphics.Color
import android.hardware.display.DisplayManager
import android.view.Display
import android.view.KeyEvent
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.GestureDetector
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.FrameLayout
import kotlinx.serialization.json.JsonPrimitive
import lamginx.reartama.Panel
import lamginx.reartama.data.PetConfig
import lamginx.reartama.service.TextEntry

/**
 * The pet's window on the rear display: the Tamaweb game in a [PetWebView], holding the display
 * the way the window must (keep-screen-on, over the lock, across the lens cutout, HyperOS's own
 * double-tap sleep taken over). [EXTRA_PAYLOAD] is untrusted (the activity is exported) and is
 * never read: game state arrives by broadcast and `evaluateJavascript`.
 *
 * Runs in its own process (`:rear`), so it keeps its lifecycle when the app's process is
 * backgrounded; the shell service (RearUserService) places it and keeps it placed.
 */
class RearActivity : Activity() {

    private lateinit var root: FrameLayout
    private var veil: View? = null
    private val sleepStage = DoubleTapSleep()
    private var systemDoubleTapTakenOver = false
    private var strandedSinceMs = -1L
    private var lastEscapeMs = 0L
    private var receiverRegistered = false
    private lateinit var geometry: RearGeometry
    private lateinit var phoneBridge: PhoneBridge
    private var web: PetWebView? = null
    private var started = false
    private var rearLit = true
    private var darkAfterDim = false
    private var running = true

    /** The latest weather JSON from PetService; [phoneState] folds it into what the page is shown. */
    @Volatile
    var latestWeatherJson: String? = null
        private set

    private val phoneState by lazy { PhoneStateSource(this, onChange = ::pushState) }

    private fun pushState(state: PhoneState) {
        web?.push("onState(${state.toJson()})")
    }

    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.action) {
                ACTION_FINISH -> finish()
                ACTION_UI_SCALE -> {
                    val ui = PetConfig.clampUiScale(intent.getFloatExtra(EXTRA_UI_SCALE, PetConfig.UI_SCALE_DEFAULT))
                    web?.push("setUiScale($ui)")
                }
                ACTION_WEATHER -> {
                    latestWeatherJson = intent.getStringExtra(EXTRA_WEATHER_JSON)
                    phoneState.setWeather(latestWeatherJson, intent.getStringExtra(EXTRA_UNIT))
                }
                // The relay's JSON is an object or array literal, so it is a valid JS expression as it is.
                ACTION_NOTIFICATION -> intent.getStringExtra(EXTRA_JSON)?.let { web?.push("onNotice($it)") }
                ACTION_NOTIFICATIONS_ACTIVE -> intent.getStringExtra(EXTRA_JSON)?.let { web?.push("onNoticesActive($it)") }
                ACTION_NOTIFICATION_REMOVED -> intent.getStringExtra(EXTRA_NOTIFICATION_KEY)?.let {
                    web?.push("onNoticeRemoved(${JsonPrimitive(it)})")
                }
                // Built by kotlinx from the id and the cleaned text, so no raw text reaches the script.
                ACTION_TEXT_RESULT -> intent.getStringExtra(EXTRA_TEXT_ID)?.let { id ->
                    val ok = intent.getBooleanExtra(EXTRA_TEXT_OK, false)
                    val text = TextEntry.clean(intent.getStringExtra(EXTRA_TEXT).orEmpty(), TextEntry.MAX_VALUE)
                    web?.push("onTextResult(${TextEntry.resultJson(id, ok, text)})")
                }
            }
        }
    }

    private val displayListener = object : DisplayManager.DisplayListener {
        override fun onDisplayAdded(displayId: Int) = Unit
        override fun onDisplayRemoved(displayId: Int) = Unit
        override fun onDisplayChanged(displayId: Int) {
            if (displayId != Panel.DISPLAY_ID) return
            val lit = getSystemService(DisplayManager::class.java)?.getDisplay(displayId)?.state == Display.STATE_ON
            if (lit == rearLit) return
            rearLit = lit
            // Dozing means dark ON PURPOSE (the double-tap sleep). It is decided here, from the
            // dim in progress, which the darkening consumes (DozingSignal), so a dim can never
            // leak into a later front lock; a display that merely went off says nothing, and a
            // lit one clears it.
            val wasDimming = sleepStage.dimming
            DozingSignal.onDisplayChange(lit, sleepStage)?.let(::sendDozing)
            if (wasDimming && !lit) darkAfterDim = true
            if (lit && darkAfterDim) { darkAfterDim = false; restoreAfterDarkDim() }
            syncRunning()
        }
    }

    private val doubleTaps by lazy {
        GestureDetector(this, object : GestureDetector.SimpleOnGestureListener() {
            override fun onDoubleTap(e: MotionEvent): Boolean {
                // A second double tap during the dim calls it off; a single touch does not.
                if (sleepStage.dimming) endDim() else beginDim()
                return false
            }
        })
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        overridePendingTransition(0, 0)
        // FLAG_KEEP_SCREEN_ON: the pet is meant to be there permanently, not following the
        // system timeout (without it MIUI powers the rear display down within about five seconds).
        //
        // NO turn-screen-on, and that is a fix rather than an omission. This activity is
        // necessarily created on the MAIN display before being moved to the rear when the
        // keyguard aborts the direct start, so a turn-screen-on flag fires on display 0 and wakes
        // the phone (measured: a relaunch took mWakefulness from Dozing to Awake). The rear is
        // woken explicitly instead, by the shell service, with `input -d <display> keyevent
        // WAKEUP`; that targets one display, the flag could not.
        window.addFlags(
            WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON or WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED,
        )
        setShowWhenLocked(true)
        // The display is LIVE inside the reported cutout: render across its whole width.
        window.attributes = window.attributes.apply {
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
        }
        window.setDecorFitsSystemWindows(false)
        root = FrameLayout(this).apply { setBackgroundColor(Color.BLACK) }
        setContentView(root, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        geometry = RearGeometry.of(this)
        phoneBridge = PhoneBridge(this, geometry)
        installWeb(PetWebView(this, geometry, phoneBridge))
        takeOverDoubleTap()
        // Not exported: only the app (and this process) may take the window down. The shell
        // service never broadcasts to it; the app sends ACTION_FINISH itself (ShizukuBridge.hide).
        registerReceiver(
            receiver,
            IntentFilter().apply {
                addAction(ACTION_FINISH); addAction(ACTION_WEATHER); addAction(ACTION_UI_SCALE)
                addAction(ACTION_NOTIFICATION); addAction(ACTION_NOTIFICATION_REMOVED); addAction(ACTION_NOTIFICATIONS_ACTIVE)
                addAction(ACTION_TEXT_RESULT)
            },
            Context.RECEIVER_NOT_EXPORTED,
        )
        receiverRegistered = true
        getSystemService(DisplayManager::class.java)?.registerDisplayListener(displayListener, null)
    }

    private fun sendDozing(dozing: Boolean) {
        sendBroadcast(Intent(ACTION_DOZING).setPackage(packageName).putExtra(EXTRA_DOZING, dozing))
    }

    private fun installWeb(view: PetWebView) {
        web = view
        view.onReplaced = { web = it; wire(it) }
        if (view.parent == null) root.addView(view, 0, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        wire(view)
    }

    private fun wire(view: PetWebView) {
        view.onPageLoaded = {
            // The service's rebroadcast may have gone out before this page existed: ask again.
            sendBroadcast(Intent(ACTION_WEATHER_REQUEST).setPackage(packageName))
            // A push can be lost (before load, or with a renderer that died): send it all again.
            phoneState.resend()
            // The relay answers with everything it holds: a push before this page existed is lost.
            sendBroadcast(Intent(ACTION_NOTIFICATIONS_SYNC).setPackage(packageName))
        }
        if (!running) { view.onPause(); view.pauseTimers() }
    }

    /** The game runs only while the window is started and the rear is lit; otherwise its timers stop. */
    private fun syncRunning() {
        val want = started && rearLit
        if (want == running) return
        running = want
        val v = web ?: return
        if (want) { v.resumeTimers(); v.onResume() } else { v.onPause(); v.pauseTimers() }
    }

    override fun onStart() {
        super.onStart()
        started = true
        phoneState.start()
        syncRunning()
    }

    override fun onStop() {
        started = false
        phoneState.stop()
        syncRunning()
        super.onStop()
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean =
        if (keyCode == KeyEvent.KEYCODE_BACK) true else super.onKeyDown(keyCode, event)

    override fun onKeyUp(keyCode: Int, event: KeyEvent): Boolean =
        if (keyCode == KeyEvent.KEYCODE_BACK) true else super.onKeyUp(keyCode, event)

    @Deprecated("Back is consumed: the pet is not closed with it")
    override fun onBackPressed() = Unit

    override fun onDestroy() {
        getSystemService(DisplayManager::class.java)?.unregisterDisplayListener(displayListener)
        if (receiverRegistered) runCatching { unregisterReceiver(receiver) }
        web?.let { root.removeView(it); it.destroy() }
        web = null
        super.onDestroy()
    }

    override fun dispatchTouchEvent(ev: MotionEvent): Boolean {
        if (systemDoubleTapTakenOver) doubleTaps.onTouchEvent(ev)
        return super.dispatchTouchEvent(ev)
    }

    /**
     * THE DOUBLE TAP, done the way Xiaomi's own rear screen does it. By default HyperOS itself
     * handles a double tap on the rear display and switches it off on the spot, before the
     * window hears anything. The official app opts its window out of that gesture with a MIUI
     * window flag (read by name at runtime: it is not in the public SDK) and handles the double
     * tap itself — dim first, off after a few seconds, a touch in between calling it off. So does
     * this window. If the flag cannot be set (another ROM, a renamed field) the system keeps the
     * gesture and nothing else changes.
     */
    private fun takeOverDoubleTap() {
        // The flag and MIUI's extraFlags are hidden members: filtered from ordinary reflection
        // since Android 9, visible to the official app only because it is a system app.
        // HiddenApiBypass lifts the filter for this process. (Its 4.3 crashed natively on this
        // Android release; 6.x is the one built for it.)
        runCatching { org.lsposed.hiddenapibypass.HiddenApiBypass.addHiddenApiExemptions("") }
            .onFailure { Log.w(TAG, "hidden-api exemption failed: ${it.message}") }
        val lp = WindowManager.LayoutParams::class.java
        val statics = runCatching {
            org.lsposed.hiddenapibypass.HiddenApiBypass.getStaticFields(lp).filterIsInstance<java.lang.reflect.Field>()
        }.getOrDefault(emptyList())
        val flag = statics.firstOrNull { it.name == "MIUI_FLAG_DISABLE_SUBSCREEN_DOUBLE_TAP" }
            ?.let { f -> runCatching { f.isAccessible = true; f.getInt(null) }.getOrNull() }
        if (flag == null) {
            Log.i(TAG, "no MIUI_FLAG_DISABLE_SUBSCREEN_DOUBLE_TAP on this ROM — the system keeps the double tap")
            return
        }
        // What the gesture actually consults is the window's MIUI *input* flags, which the
        // official app reads and writes through a hidden `miuiFlags` field on the layout params;
        // setExtraFlags, the other MIUI channel, did not reach it.
        val attrs = window.attributes
        val fields = runCatching {
            org.lsposed.hiddenapibypass.HiddenApiBypass.getInstanceFields(lp).filterIsInstance<java.lang.reflect.Field>()
        }.getOrDefault(emptyList())
        val viaMiuiFlags = fields.firstOrNull { it.name == "miuiFlags" }?.let { f ->
            runCatching {
                f.isAccessible = true
                f.setInt(attrs, f.getInt(attrs) or flag)
                window.attributes = attrs
                true
            }.onFailure { Log.w(TAG, "miuiFlags failed: ${it.message}") }.getOrDefault(false)
        } ?: false
        val viaMethod = runCatching {
            org.lsposed.hiddenapibypass.HiddenApiBypass.invoke(android.view.Window::class.java, window, "setExtraFlags", flag, flag)
            true
        }.getOrDefault(false)
        systemDoubleTapTakenOver = viaMiuiFlags || viaMethod
        Log.i(TAG, "double tap: flag=0x${flag.toString(16)} miuiFlags=$viaMiuiFlags setExtraFlags=$viaMethod")
    }

    /**
     * The dim: a veil, never the backlight (a fixed brightness override is BRIGHTER than a panel
     * auto-brightness has turned right down), and the display let go of so that HyperOS powers it
     * down on its own rear timeout. Released NOW, not when the dim ends: releasing the hold makes
     * the window manager drop a wakelock that the power manager counts as fresh user activity,
     * which landed after a power-off and lit the display straight back up.
     */
    private fun beginDim() {
        if (!sleepStage.doubleTap(SystemClock.uptimeMillis())) return
        window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val v = veil ?: View(this).apply {
            setBackgroundColor(Color.BLACK)
            alpha = 0f
            isClickable = false
        }.also { veil = it }
        if (v.parent == null) root.addView(v, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        v.animate().cancel()
        v.animate().alpha(DoubleTapSleep.VEIL_ALPHA).setDuration(DoubleTapSleep.VEIL_IN_MS).start()
        Log.i(TAG, "double tap: dimmed and let go — HyperOS powers the display down on its rear timeout")
    }

    /** The rear woke after going dark under a dim: the dim is spent, so the veil goes and the hold returns. */
    private fun restoreAfterDarkDim() {
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        veil?.let { v ->
            v.animate().cancel()
            v.alpha = 0f
            (v.parent as? ViewGroup)?.removeView(v)
        }
    }

    private fun endDim() {
        sleepStage.reset()
        sendDozing(false)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        veil?.let { v ->
            v.animate().cancel()
            v.animate().alpha(0f).setDuration(DoubleTapSleep.VEIL_OUT_MS)
                .withEndAction { if (!sleepStage.dimming) (v.parent as? ViewGroup)?.removeView(v) }.start()
        }
    }

    // -- stranded: on the wrong display ----------------------------------------------------

    /**
     * Stage 3, if still stranded after [STRAND_GRACE_MS]: finish. Being trapped behind a
     * fullscreen window on the front is worse than losing the pet, and it comes back on its own.
     * The grace period is what stops this firing during normal placement, which is legitimately
     * on display 0 for a moment by design.
     */
    private val evictIfStranded = Runnable {
        if (display?.displayId == Panel.DISPLAY_ID) return@Runnable
        Log.w(TAG, "still on display ${display?.displayId} after the grace period — finishing")
        finish()
    }

    /**
     * Show the way out, and ask to be moved back — but not without limit. THE BROADCAST COSTS A
     * WINDOW TRANSITION: it ends in a request to place this activity on the rear, and
     * system_server builds a Transition for every one. system_server on this phone aborts with
     * "global reference table overflow (max=51200)" from ~40,000 unreleased Transition$Token
     * instances — roughly 25,000 accumulated in the two minutes between two such crashes — so a
     * move that does not take must not arm the next request as fast as the looper will carry it.
     * Not releasing its own tokens is HyperOS's bug; asking for them faster than any display can
     * answer is ours. Showing the system bars stays unthrottled: it is local, and it is the
     * user's way out.
     */
    private fun escapeAndRequestMove() {
        window.insetsController?.show(WindowInsets.Type.systemBars())
        val now = SystemClock.elapsedRealtime()
        if (now - lastEscapeMs < ESCAPE_FLOOR_MS) return
        lastEscapeMs = now
        sendBroadcast(Intent(ACTION_STRANDED).setPackage(packageName))
    }

    private fun armEvictionTimer() {
        window.decorView.removeCallbacks(evictIfStranded)
        if (display?.displayId == Panel.DISPLAY_ID) {
            strandedSinceMs = -1L
            return
        }
        // Wrong display: the way out, and a move requested on EVERY arm, not once.
        escapeAndRequestMove()
        val now = SystemClock.elapsedRealtime()
        if (strandedSinceMs < 0) strandedSinceMs = now
        val remaining = STRAND_GRACE_MS - (now - strandedSinceMs)
        if (remaining <= 0) evictIfStranded.run() else window.decorView.postDelayed(evictIfStranded, remaining)
    }

    private fun hideBars() {
        if (display?.displayId != Panel.DISPLAY_ID) return
        window.insetsController?.apply {
            hide(WindowInsets.Type.systemBars())
            systemBarsBehavior = WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    override fun onResume() {
        super.onResume()
        hideBars()
        armEvictionTimer()
    }

    // The display move surfaces here, not necessarily as a fresh onResume — the manifest's
    // configChanges list exists to stop it recreating the activity. Re-armed from both, or a
    // move that lands late leaves the timer running against stale information.
    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        hideBars()
        armEvictionTimer()
    }

    override fun onPause() {
        window.decorView.removeCallbacks(evictIfStranded)
        super.onPause()
    }

    companion object {
        private const val TAG = "ReartamaRearActivity"

        /** App to window: finish. Sent by the app's process, package-scoped. */
        const val ACTION_FINISH = "lamginx.reartama.FINISH"

        /** Window to app: this window is on the wrong display and wants moving back (Task 3's service handles it). */
        const val ACTION_STRANDED = "lamginx.reartama.STRANDED"

        /** Window to app: the scene's camera was tapped; PetService opens the camera on the rear. */
        const val ACTION_OPEN_CAMERA = "lamginx.reartama.OPEN_CAMERA"

        /** Window to app: a game field wants text typed on the front ([EXTRA_JSON], a TextEntry.Request). */
        const val ACTION_TEXT_REQUEST = "lamginx.reartama.TEXT_REQUEST"

        /** Window to app (and on to the front box): the field is gone, [EXTRA_TEXT_ID]. */
        const val ACTION_TEXT_CANCEL = "lamginx.reartama.TEXT_CANCEL"

        /** Front box to window: [EXTRA_TEXT_ID], [EXTRA_TEXT_OK], [EXTRA_TEXT]. Package-scoped. */
        const val ACTION_TEXT_RESULT = "lamginx.reartama.TEXT_RESULT"

        /** Front box to app: send the pending request again. */
        const val ACTION_TEXT_PENDING_ASK = "lamginx.reartama.TEXT_PENDING_ASK"

        /** App to front box: the pending request ([EXTRA_JSON]). */
        const val ACTION_TEXT_PENDING = "lamginx.reartama.TEXT_PENDING"
        const val EXTRA_TEXT_ID = "text_id"
        const val EXTRA_TEXT_OK = "text_ok"
        const val EXTRA_TEXT = "text"

        /** Window to app: the page is up, send the latest weather again. Package-scoped. */
        const val ACTION_WEATHER_REQUEST = "lamginx.reartama.WEATHER_REQUEST"

        /** App to window: the latest weather reading, extra [EXTRA_WEATHER_JSON]. Package-scoped. */
        const val ACTION_WEATHER = "lamginx.reartama.WEATHER"
        const val EXTRA_WEATHER_JSON = "json"
        /** "C" or "F", the user's temperature unit, sent with every weather broadcast. */
        const val EXTRA_UNIT = "unit"

        /** Relay to window: a notice (extra [EXTRA_JSON], one notice object). Package-scoped. */
        const val ACTION_NOTIFICATION = "lamginx.reartama.NOTIFICATION"

        /** Relay to window: a notice left the front (extra [EXTRA_NOTIFICATION_KEY]). */
        const val ACTION_NOTIFICATION_REMOVED = "lamginx.reartama.NOTIFICATION_REMOVED"

        /** Relay to window: all notices held, [EXTRA_JSON] an array; the answer to a sync. */
        const val ACTION_NOTIFICATIONS_ACTIVE = "lamginx.reartama.NOTIFICATIONS_ACTIVE"

        /** Window to relay: send everything held again. */
        const val ACTION_NOTIFICATIONS_SYNC = "lamginx.reartama.NOTIFICATIONS_SYNC"

        /** Window to relay: open the notice with this key on the front. */
        const val ACTION_OPEN_NOTIFICATION = "lamginx.reartama.OPEN_NOTIFICATION"

        /** Window to relay: dismiss the notice with this key. */
        const val ACTION_DISMISS_NOTIFICATION = "lamginx.reartama.DISMISS_NOTIFICATION"

        /** Front app to window: the menu size changed, extra [EXTRA_UI_SCALE] (a Float). Package-scoped. */
        const val ACTION_UI_SCALE = "lamginx.reartama.UI_SCALE"
        const val EXTRA_UI_SCALE = "ui_scale"

        const val EXTRA_JSON = "json"
        const val EXTRA_NOTIFICATION_KEY = "key"

        /** Window to app: it let its display go (true) or took it back (false). Extra [EXTRA_DOZING]. */
        const val ACTION_DOZING = "lamginx.reartama.DOZING"
        const val EXTRA_DOZING = "dozing"

        /** The payload placed with the start (`am start --es state <payload>`); opaque to the shell. */
        const val EXTRA_PAYLOAD = "state"

        const val STRAND_GRACE_MS = 4_000L
        const val ESCAPE_FLOOR_MS = 1_000L
    }
}
