package lamginx.reartama.rear

import android.app.Activity
import android.app.ActivityOptions
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.res.Configuration
import android.graphics.Color
import android.hardware.display.DisplayManager
import android.view.Display
import android.view.GestureDetector
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.ViewGroup
import android.view.WindowInsets
import android.view.WindowInsetsController
import android.view.WindowManager
import android.widget.FrameLayout
import kotlinx.serialization.json.JsonPrimitive
import lamginx.reartama.Panel
import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.AppLanguage
import lamginx.reartama.service.TextEntry

/**
 * The pet's window on the rear display: the Tamaweb game in a [PetWebView] (over the lock, across
 * the lens cutout). The display's power is HyperOS's own: its rear timeout dims and sleeps it.
 * HyperOS's double-tap sleep is turned off for this window; the game's Settings menu has a sleep
 * of its own instead ([beginSleep]). [EXTRA_PAYLOAD] is untrusted (the activity is exported) and is
 * never read: game state arrives by broadcast and `evaluateJavascript`.
 *
 * Runs in its own process (`:rear`), so it keeps its lifecycle when the app's process is
 * backgrounded; the app's service places it and keeps it placed ([RearHost]), and it keeps its
 * own display lit ([RearAwake]) and at the user's brightness.
 */
class RearActivity : Activity() {

    private lateinit var root: FrameLayout
    /** Put to sleep from the Settings menu: dimmed, deaf to taps until a double tap. Main thread only. */
    private var sleeping = false
    private var veil: View? = null
    private var idleVeil: View? = null
    /** The rest of the double tap that ended the sleep is not the game's either. */
    private var swallowGesture = false
    private var strandedSinceMs = -1L
    private var lastEscapeMs = 0L
    private var receiverRegistered = false
    private lateinit var geometry: RearGeometry
    private lateinit var phoneBridge: PhoneBridge
    private var web: PetWebView? = null
    private var language: AppLanguage = AppLanguage.EN
    private var started = false
    private var rearLit = true
    private var running = true
    private var awake: RearAwake? = null

    /** When the scene's camera was last started from here, and whether that is what this window is behind now. */
    private var cameraAskedAt = -CAMERA_TAKEOVER_MS
    private var cameraOut = false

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
                ACTION_PING -> if (isOrderedBroadcast) {
                    setResult(RESULT_OK, Report(display?.displayId ?: -1, started, cameraOut).encode(), null)
                }
                ACTION_BRIGHTNESS -> applyBrightness()
                ACTION_UI_SCALE -> {
                    val ui = PetConfig.clampUiScale(intent.getFloatExtra(EXTRA_UI_SCALE, PetConfig.UI_SCALE_DEFAULT))
                    web?.push("setUiScale($ui)")
                }
                ACTION_WEATHER -> {
                    latestWeatherJson = intent.getStringExtra(EXTRA_WEATHER_JSON)
                    phoneState.setWeather(latestWeatherJson, intent.getStringExtra(EXTRA_UNIT))
                }
                // The relay's JSON is an object or array literal, so it is a valid JS expression as it is.
                ACTION_NOTIFICATION -> intent.getStringExtra(EXTRA_JSON)?.let {
                    awake?.notice()
                    web?.push("onNotice($it)")
                }
                ACTION_QUIET_WAKE -> awake?.quiet()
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
                ACTION_MIRROR_VIEWFINDER ->
                    if (intent.getBooleanExtra(EXTRA_MIRROR_ON, false)) {
                        startMirror(
                            MirrorMode.VIEWFINDER,
                            intent.getFloatExtra(EXTRA_MIRROR_TOP, PetConfig.VIEWFINDER_TOP_DEFAULT),
                            intent.getFloatExtra(EXTRA_MIRROR_BOTTOM, PetConfig.VIEWFINDER_BOTTOM_DEFAULT),
                            intent.getBooleanExtra(EXTRA_MIRROR_FILL, false),
                        )
                        window.decorView.removeCallbacks(viewfinderOffIfNotShown)
                        if (!started) window.decorView.postDelayed(viewfinderOffIfNotShown, VIEWFINDER_SHOWN_MS)
                    } else if (mirror.mode == MirrorMode.VIEWFINDER) {
                        // Only its own: the camera closing does not end a full-screen mirror.
                        mirror.hide()
                    }
                ACTION_MIRROR_BINDER -> mirror.onBinder(intent.getBundleExtra(EXTRA_BINDER)?.getBinder(EXTRA_BINDER))
                ACTION_MIRROR_STOPPED -> mirror.hide()
            }
        }
    }

    private lateinit var mirror: RearMirror
    private val edgeSwipe = EdgeSwipe()

    /** The pet gives the window to a mirror of the main display; a sleep ends first, it would veil it. */
    private fun startMirror(mode: MirrorMode, top: Float = 0f, bottom: Float = 1f, fill: Boolean = false) {
        if (sleeping) endSleep()
        mirror.show(mode, top, bottom, fill)
    }

    /**
     * The mirror's gestures, read before anything else sees the touch. With a mirror showing
     * nothing else does see it (the mirror is view-only): a swipe up, or in from a side, ends it.
     * Over the pet only a swipe down from the top edge is taken, and only once it is one: the
     * game has had the touch until then and is told it was cancelled.
     */
    private fun mirrorGesture(ev: MotionEvent): Boolean {
        val gesture = when (ev.actionMasked) {
            MotionEvent.ACTION_DOWN -> { edgeSwipe.down(ev.x, ev.y, root.width, root.height); null }
            MotionEvent.ACTION_MOVE -> edgeSwipe.move(ev.x, ev.y, root.height)
            else -> { edgeSwipe.end(); null }
        }
        if (mirror.mode != MirrorMode.OFF) {
            if (gesture == EdgeSwipe.Gesture.UP || gesture == EdgeSwipe.Gesture.IN_FROM_SIDE) {
                mirror.hide()
                // The rest of this swipe is not the game's.
                swallowGesture = true
            }
            return true
        }
        if (gesture != EdgeSwipe.Gesture.DOWN_FROM_TOP) return false
        val cancel = MotionEvent.obtain(ev).apply { action = MotionEvent.ACTION_CANCEL }
        super.dispatchTouchEvent(cancel)
        cancel.recycle()
        swallowGesture = true
        startMirror(MirrorMode.FULL)
        return true
    }

    /**
     * The scene's camera was tapped: this window starts the system camera on its own display.
     * It is on the rear and in front, so the start is an ordinary foreground one. The camera
     * stacks on top of the window and closes by its own Back; the app's watchdog leaves a
     * camera in front of the window alone ([Report.cameraOut]).
     */
    private fun openCamera() {
        val displayId = display?.displayId ?: Panel.DISPLAY_ID
        try {
            startActivity(
                Intent()
                    .setComponent(ComponentName.unflattenFromString(CAMERA_COMPONENT))
                    .addFlags(CAMERA_FLAGS),
                ActivityOptions.makeBasic().setLaunchDisplayId(displayId).toBundle(),
            )
            cameraAskedAt = SystemClock.elapsedRealtime()
            Log.i(TAG, "camera started from the window on display $displayId")
        } catch (e: Exception) {
            Log.w(TAG, "camera could not be started from the window: $e")
        }
    }

    private val displayListener = object : DisplayManager.DisplayListener {
        override fun onDisplayAdded(displayId: Int) = Unit
        override fun onDisplayRemoved(displayId: Int) = Unit
        override fun onDisplayChanged(displayId: Int) {
            if (displayId == Display.DEFAULT_DISPLAY) mirror.onMainDisplayChanged()
            if (displayId != Panel.DISPLAY_ID) return
            val lit = getSystemService(DisplayManager::class.java)?.getDisplay(displayId)?.state == Display.STATE_ON
            if (lit == rearLit) return
            rearLit = lit
            // A dark rear shows no mirror, so nothing is captured for it.
            if (!lit) mirror.hide()
            // Lit again after going dark asleep: whatever woke it (a tap, a notification), the sleep is over.
            if (lit && sleeping) endSleep()
            if (lit) awake?.shown()
            syncRunning()
        }
    }

    private val wakeTaps by lazy {
        GestureDetector(this, object : GestureDetector.SimpleOnGestureListener() {
            override fun onDoubleTap(e: MotionEvent): Boolean {
                swallowGesture = true
                endSleep()
                return true
            }
        })
    }

    override fun dispatchTouchEvent(ev: MotionEvent): Boolean {
        // A touch on a window veiled dark only lights it: it looked off, so it is not the game's.
        if (awake?.activity() == true) swallowGesture = true
        if (swallowGesture) {
            if (ev.actionMasked == MotionEvent.ACTION_UP || ev.actionMasked == MotionEvent.ACTION_CANCEL) swallowGesture = false
            return true
        }
        if (!sleeping) return mirrorGesture(ev) || super.dispatchTouchEvent(ev)
        wakeTaps.onTouchEvent(ev)
        return true
    }

    /**
     * The Settings menu's sleep. A veil dims the picture (never the backlight: a fixed brightness
     * override is brighter than a panel auto-brightness has turned right down), no touch reaches
     * the game, and the app is told the window is asleep on purpose. The window stops keeping
     * the rear lit ([RearAwake]), so untouched, HyperOS's own timeout turns the display off.
     * A double tap ends it; so does the display lighting up again.
     */
    private fun beginSleep() {
        if (sleeping) return
        sleeping = true
        val v = veil ?: View(this).apply { setBackgroundColor(Color.BLACK); alpha = 0f }.also { veil = it }
        if (v.parent == null) root.addView(v, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        v.animate().cancel()
        v.animate().alpha(VEIL_ALPHA).setDuration(VEIL_IN_MS).start()
        sendDozing(true)
        awake?.refresh()
        Log.i(TAG, "sleep: dimmed, taps off until a double tap")
    }

    private fun endSleep() {
        if (!sleeping) return
        sleeping = false
        veil?.let { v ->
            v.animate().cancel()
            v.animate().alpha(0f).setDuration(VEIL_OUT_MS)
                .withEndAction { if (!sleeping) (v.parent as? ViewGroup)?.removeView(v) }.start()
        }
        sendDozing(false)
        // Kept lit again from here: without this nothing counts until the rear next lights up.
        awake?.refresh()
        Log.i(TAG, "sleep: over")
    }

    /**
     * The idle time's second stage and its end, as [RearAwake] asks: dimmed (HyperOS does not
     * dim the rear itself), then black until HyperOS turns the display off. A mirror is never veiled.
     */
    private fun showIdleVeil(level: LitClock.Veil) {
        val alpha = when (if (mirror.mode == MirrorMode.OFF) level else LitClock.Veil.NONE) {
            LitClock.Veil.NONE -> 0f
            LitClock.Veil.DIM -> IDLE_DIM_ALPHA
            LitClock.Veil.DARK -> 1f
        }
        val v = idleVeil ?: View(this).apply { setBackgroundColor(Color.BLACK); this.alpha = 0f }.also { idleVeil = it }
        v.animate().cancel()
        if (alpha == 0f) {
            // Gone at once: it must not be there when the rear next lights up.
            v.alpha = 0f
            (v.parent as? ViewGroup)?.removeView(v)
            return
        }
        if (v.parent == null) root.addView(v, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        v.animate().alpha(alpha).setDuration(IDLE_VEIL_MS).start()
    }

    private fun sendDozing(dozing: Boolean) {
        sendBroadcast(Intent(ACTION_DOZING).setPackage(packageName).putExtra(EXTRA_DOZING, dozing))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        overridePendingTransition(0, 0)
        // NO keep-screen-on: HyperOS does not honour it on the rear. The rear follows HyperOS's
        // own rear timeout (ten seconds stock), which RearAwake holds off for the pet's two
        // stages after the last touch (ten seconds bright, eight dimmed), for a notice's
        // eight seconds and for a mirror; then it goes off.
        //
        // NO turn-screen-on: a recovery must leave a dark rear dark. Somebody asking for the
        // window lights the rear explicitly instead (RearHost.wake), and only the rear.
        window.addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED)
        setShowWhenLocked(true)
        // The display is LIVE inside the reported cutout: render across its whole width.
        window.attributes = window.attributes.apply {
            layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
        }
        window.setDecorFitsSystemWindows(false)
        blockSystemDoubleTap()
        root = FrameLayout(this).apply { setBackgroundColor(Color.BLACK) }
        setContentView(root, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        geometry = RearGeometry.of(this)
        language = AppLanguage.effective(this)
        phoneBridge = PhoneBridge(
            this,
            geometry,
            onSleep = { runOnUiThread { beginSleep() } },
            onOpenCamera = { runOnUiThread { openCamera() } },
        )
        installWeb(PetWebView(this, geometry, phoneBridge))
        mirror = RearMirror(
            this, root, geometry,
            askBinder = { sendBroadcast(Intent(ACTION_MIRROR_BINDER_ASK).setPackage(packageName)) },
            onMode = {
                sendBroadcast(Intent(ACTION_MIRROR_STATE).setPackage(packageName).putExtra(EXTRA_MIRROR_MODE, it.name))
                // A mirror is lit for as long as it shows; without one the rear is HyperOS's to sleep.
                awake?.refresh()
            },
            keepAwake = { on ->
                if (on) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
            },
        )
        applyBrightness()
        display?.let { d ->
            awake = RearAwake(
                this, d,
                wanted = { started && rearLit && !sleeping },
                held = { mirror.mode != MirrorMode.OFF },
                onVeil = ::showIdleVeil,
            )
        }
        // Not exported: only the app (and this process) may take the window down (RearHost.hide).
        registerReceiver(
            receiver,
            IntentFilter().apply {
                addAction(ACTION_FINISH); addAction(ACTION_WEATHER); addAction(ACTION_UI_SCALE)
                addAction(ACTION_PING); addAction(ACTION_BRIGHTNESS)
                addAction(ACTION_NOTIFICATION); addAction(ACTION_NOTIFICATION_REMOVED); addAction(ACTION_NOTIFICATIONS_ACTIVE)
                addAction(ACTION_QUIET_WAKE)
                addAction(ACTION_TEXT_RESULT)
                addAction(ACTION_MIRROR_VIEWFINDER); addAction(ACTION_MIRROR_BINDER); addAction(ACTION_MIRROR_STOPPED)
            },
            Context.RECEIVER_NOT_EXPORTED,
        )
        receiverRegistered = true
        getSystemService(DisplayManager::class.java)?.registerDisplayListener(displayListener, null)
    }

    /**
     * The user's rear brightness, as this window's own: HyperOS's rear brightness settings are
     * not an ordinary app's to write, a window's brightness is. Automatic leaves it to HyperOS.
     */
    private fun applyBrightness() {
        val config = lamginx.reartama.data.ConfigStore.loadFromOtherProcess(this)
        val level = config.rearBrightness
        window.attributes = window.attributes.apply {
            screenBrightness =
                if (config.rearBrightnessAuto || level == null) WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE
                else level.coerceIn(1, 255) / 255f
        }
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
        if (!running) view.onPause()
        syncTimers(view)
    }

    /** The game runs only while the window is started and the rear is lit; otherwise its timers stop. */
    private fun syncRunning() {
        val want = started && rearLit
        if (want == running) return
        running = want
        val v = web ?: return
        if (want) { syncTimers(v); v.onResume() } else { v.onPause(); syncTimers(v) }
    }

    /**
     * The timers belong to the process, not to this window: a window stopping after its replacement
     * has started must not stop the replacement's page, and a new window must start what the last
     * one stopped.
     */
    private fun syncTimers(view: PetWebView, running: Boolean = this.running) {
        when (TIMERS.set(this, running)) {
            true -> view.resumeTimers()
            false -> view.pauseTimers()
            null -> Unit
        }
    }

    override fun onStart() {
        super.onStart()
        started = true
        // Back in front after HyperOS's own rear screen had the sleeping rear: it is awake again,
        // whatever woke it, and its display may never have read as off (RearHost.rearAwake).
        if (sleeping) endSleep()
        phoneState.start()
        syncRunning()
        awake?.shown()
        awake?.start()
    }

    /**
     * Something came over the window while it shows the viewfinder (the camera's own rear page
     * does, each time the camera comes to the front): the app decides whether to raise it again.
     */
    private fun tellViewfinderCovered() {
        if (mirror.mode != MirrorMode.VIEWFINDER) return
        sendBroadcast(Intent(ACTION_MIRROR_COVERED).setPackage(packageName))
    }

    /**
     * The viewfinder was asked for while the window is stopped: the app raises the window with
     * it. If that does not start it, the rear is not this window's to have (the camera's own
     * rear viewfinder holds it), and the viewfinder is not left on where nobody sees it.
     */
    private val viewfinderOffIfNotShown = Runnable {
        if (!started && mirror.mode == MirrorMode.VIEWFINDER) {
            Log.i(TAG, "the window did not come up with the viewfinder: it is let go")
            mirror.hide()
        }
    }

    override fun onStop() {
        window.decorView.removeCallbacks(coveredIfStillPaused)
        // An activity over the window stops it most of a second after pausing it; the camera's
        // own rear viewfinder (no activity, the system gives it the rear) stops it at once
        // (22 ms, measured 2026-12-19). Only the first is one to be raised over again, told
        // before the mirror goes so the app still knows the viewfinder was up.
        if (coveredTold) tellViewfinderCovered()
        // Not showing, so not mirroring: the capture stops with the window.
        mirror.hide()
        started = false
        awake?.stop()
        phoneState.stop()
        syncRunning()
        super.onStop()
    }

    override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean =
        if (keyCode == KeyEvent.KEYCODE_BACK) true else super.onKeyDown(keyCode, event)

    override fun onKeyUp(keyCode: Int, event: KeyEvent): Boolean {
        if (keyCode != KeyEvent.KEYCODE_BACK) return super.onKeyUp(keyCode, event)
        // HyperOS's own back gesture arrives as this key: it ends a mirror, and is still not the pet's.
        if (mirror.mode != MirrorMode.OFF) mirror.hide()
        return true
    }

    @Deprecated("Back is consumed: the pet is not closed with it")
    override fun onBackPressed() = Unit

    override fun onDestroy() {
        getSystemService(DisplayManager::class.java)?.unregisterDisplayListener(displayListener)
        if (receiverRegistered) runCatching { unregisterReceiver(receiver) }
        // A window that dies asleep can no longer say it woke: the app would stand down for good.
        if (sleeping) { sleeping = false; sendDozing(false) }
        mirror.destroy()
        web?.let { syncTimers(it, running = false); root.removeView(it); it.destroy() }
        web = null
        super.onDestroy()
    }

    private val miuiFlagsField: java.lang.reflect.Field? by lazy {
        // A hidden member: HiddenApiBypass lifts the reflection filter for this process.
        runCatching { org.lsposed.hiddenapibypass.HiddenApiBypass.addHiddenApiExemptions("") }
            .onFailure { Log.w(TAG, "hidden-api exemption failed: ${it.message}") }
        val lp = WindowManager.LayoutParams::class.java
        runCatching { lp.getDeclaredField("miuiFlags").apply { isAccessible = true } }
            .onFailure { Log.w(TAG, "no miuiFlags field on this ROM — HyperOS keeps its double tap: ${it.message}") }
            .getOrNull()
    }

    /**
     * HyperOS's own rear double tap (MiuiSubscreenDoubleTapGesture) sleeps the display before the
     * window hears anything. It skips a focused window whose `miuiFlags` has 0x100, but reads that
     * only when focus changes (onFocusedWindowChanged). The flag is set for the window's whole
     * life (quick taps anywhere in the game would otherwise sleep the display; the Settings menu's
     * sleep replaces the gesture), in onCreate before the window first has focus, and focus is
     * dropped and retaken if it already had it.
     */
    private fun blockSystemDoubleTap() {
        val f = miuiFlagsField ?: return
        val ok = runCatching {
            val attrs = window.attributes
            val cur = f.getInt(attrs)
            val next = cur or MIUI_FLAG_DISABLE_SUBSCREEN_DOUBLE_TAP
            if (next != cur) {
                f.setInt(attrs, next)
                window.attributes = attrs
            }
        }.onFailure { Log.w(TAG, "miuiFlags failed: ${it.message}") }.isSuccess
        if (ok) refocus()
    }

    /**
     * Drops this window's focus for a moment and takes it back, so HyperOS's focus-change hook
     * re-reads `miuiFlags`. (Focus moving to nothing is ignored by the hook; coming back is what counts.)
     * Only has effect while the rear is the focused display, which it is while it is being tapped.
     */
    private fun refocus() {
        if (window.decorView.windowToken == null) return
        window.addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE)
        root.postDelayed({ window.clearFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE) }, REFOCUS_MS)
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
        cameraOut = false
        resumedNow = true
        coveredTold = false
        window.decorView.removeCallbacks(coveredIfStillPaused)
        hideBars()
        armEvictionTimer()
    }

    private var resumedNow = false

    /** This pause was told to the app as something over the viewfinder. */
    private var coveredTold = false

    /**
     * Not told from onPause itself: being raised when already in front (a new intent) pauses and
     * resumes the window in one go, and the app raising it for that would pause it again.
     */
    private val coveredIfStillPaused = Runnable {
        if (!resumedNow && mirror.mode == MirrorMode.VIEWFINDER) {
            coveredTold = true
            tellViewfinderCovered()
        }
    }

    // The display move surfaces here, not necessarily as a fresh onResume — the manifest's
    // configChanges list exists to stop it recreating the activity. Re-armed from both, or a
    // move that lands late leaves the timer running against stale information.
    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        hideBars()
        armEvictionTimer()
        // The language chosen on the front screen arrives here (the manifest keeps a locale change
        // from recreating this window): the page asks for its language as it loads, so load it again.
        val now = AppLanguage.effective(this)
        if (now != language) {
            language = now
            web?.reloadPage()
        }
    }

    override fun onPause() {
        // Paused right after starting the camera: it is the camera in front, and it is left there.
        cameraOut = SystemClock.elapsedRealtime() - cameraAskedAt < CAMERA_TAKEOVER_MS
        window.decorView.removeCallbacks(evictIfStranded)
        resumedNow = false
        coveredTold = false
        window.decorView.removeCallbacks(coveredIfStillPaused)
        window.decorView.postDelayed(coveredIfStillPaused, COVERED_CHECK_MS)
        super.onPause()
    }

    companion object {
        private const val TAG = "ReartamaRearActivity"
        private val TIMERS = SharedTimers()
        /** A pause that is only a new intent is over long before this, and so is the stop the camera's own rear viewfinder brings. */
        private const val COVERED_CHECK_MS = 150L
        /** Raised by the app, the window starts within a few hundred milliseconds. */
        private const val VIEWFINDER_SHOWN_MS = 1_500L
        /** What MiuiSubscreenDoubleTapGesture tests in `miuiFlags` (HyperOS OS4.0.5, read from miui-services.jar). */
        private const val MIUI_FLAG_DISABLE_SUBSCREEN_DOUBLE_TAP = 0x100
        private const val REFOCUS_MS = 150L
        /** How much of the picture the sleep's veil hides, and how long it takes to come and go. */
        private const val VEIL_ALPHA = 0.6f
        private const val VEIL_IN_MS = 900L
        private const val VEIL_OUT_MS = 250L
        private const val IDLE_DIM_ALPHA = 0.6f
        private const val IDLE_VEIL_MS = 300L

        /** App to window: finish. Sent by the app's process, package-scoped. */
        const val ACTION_FINISH = "lamginx.reartama.FINISH"

        /** App to window, ordered: are you there? Answered with a [Report] as the result data. */
        const val ACTION_PING = "lamginx.reartama.PING"

        /** Front app to window: the rear brightness setting changed, read it again. Package-scoped. */
        const val ACTION_BRIGHTNESS = "lamginx.reartama.BRIGHTNESS"

        /** The camera takes the display within this of being started, or it was not the camera. */
        private const val CAMERA_TAKEOVER_MS = 3_000L

        /** Window to app: this window is on the wrong display and wants moving back (Task 3's service handles it). */
        const val ACTION_STRANDED = "lamginx.reartama.STRANDED"

        /**
         * MIUI's camera, and the exact flags its own sub-screen launcher starts it with
         * (NEW_TASK | SINGLE_TOP | EXCLUDE_FROM_RECENTS | RESET_TASK_IF_NEEDED | CLEAR_TASK).
         */
        private const val CAMERA_COMPONENT = "com.android.camera/.Camera"
        private const val CAMERA_FLAGS = 0x30a08000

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

        /**
         * App to window: the app is about to wake the rear by itself (a notification, the relight
         * after a lock), so the rear lighting up is not the user's and does not start the idle
         * time again ([LitClock]). Package-scoped.
         */
        const val ACTION_QUIET_WAKE = "lamginx.reartama.QUIET_WAKE"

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

        /**
         * App to window: the camera's button. [EXTRA_MIRROR_ON] true shows the viewfinder band
         * [EXTRA_MIRROR_TOP] to [EXTRA_MIRROR_BOTTOM] (fractions of the main display's height),
         * filling the rear when [EXTRA_MIRROR_FILL]; false ends a viewfinder mirror. Package-scoped.
         */
        const val ACTION_MIRROR_VIEWFINDER = "lamginx.reartama.MIRROR_VIEWFINDER"
        const val EXTRA_MIRROR_ON = "on"
        const val EXTRA_MIRROR_TOP = "top"
        const val EXTRA_MIRROR_BOTTOM = "bottom"
        const val EXTRA_MIRROR_FILL = "fill"

        /** Window to app: what the window is mirroring now, [EXTRA_MIRROR_MODE] a [MirrorMode] name. */
        const val ACTION_MIRROR_STATE = "lamginx.reartama.MIRROR_STATE"
        const val EXTRA_MIRROR_MODE = "mode"

        /** Window to app: the window was paused or stopped while showing the viewfinder. */
        const val ACTION_MIRROR_COVERED = "lamginx.reartama.MIRROR_COVERED"

        /** Window to app: send the mirror's binder (the user is asked for the screen capture first, if need be). */
        const val ACTION_MIRROR_BINDER_ASK = "lamginx.reartama.MIRROR_BINDER_ASK"

        /** App to window: the binder (an IRearMirror), in a Bundle under [EXTRA_BINDER]; none when there is no capture. Package-scoped. */
        const val ACTION_MIRROR_BINDER = "lamginx.reartama.MIRROR_BINDER"
        const val EXTRA_BINDER = "binder"

        /** App to window: the screen capture ended, so a mirror has nothing more to show. Package-scoped. */
        const val ACTION_MIRROR_STOPPED = "lamginx.reartama.MIRROR_STOPPED"

        /** The payload placed with the start (`am start --es state <payload>`); opaque to the shell. */
        const val EXTRA_PAYLOAD = "state"

        const val STRAND_GRACE_MS = 4_000L
        const val ESCAPE_FLOOR_MS = 1_000L
    }

    /**
     * The window's answer to [ACTION_PING]: the display it is on, whether it is started (showing),
     * and whether what it is behind is the camera it opened itself.
     */
    data class Report(val displayId: Int, val started: Boolean, val cameraOut: Boolean) {
        fun encode(): String = "$displayId,${if (started) 1 else 0},${if (cameraOut) 1 else 0}"

        companion object {
            fun parse(s: String?): Report? {
                val p = s?.split(',') ?: return null
                if (p.size != 3) return null
                return Report(p[0].toIntOrNull() ?: return null, p[1] == "1", p[2] == "1")
            }
        }
    }
}
