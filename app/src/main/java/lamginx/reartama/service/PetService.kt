package lamginx.reartama.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ServiceInfo
import android.hardware.camera2.CameraManager
import android.hardware.display.DisplayManager
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.Display
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import lamginx.reartama.ICameraListener
import lamginx.reartama.Panel
import lamginx.reartama.R
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.WeatherApi
import lamginx.reartama.data.WeatherReading
import lamginx.reartama.rear.MirrorMode
import lamginx.reartama.rear.RearActivity
import lamginx.reartama.rear.ShizukuBridge
import lamginx.reartama.ui.MainActivity
import lamginx.reartama.ui.TextEntryActivity
import okhttp3.OkHttpClient

/**
 * Keeps the pet on the rear display. A foreground service whose whole job is supervision: it
 * binds the shell service through Shizuku, places the window, and puts it back when it dies, is
 * pushed onto the front display, or the phone locks. It owns the weather clock and relays
 * readings to the window (a separate process) by package-scoped broadcast.
 *
 * Everything that places goes through [supervise]/[place], so there is one path, not several
 * that could disagree.
 */
class PetService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private lateinit var bridge: ShizukuBridge
    private lateinit var displays: DisplayManager
    private var weather: WeatherPoll? = null

    private var watchdogState: Watchdog.State? = null

    /** The one front-box request in flight; a newer one replaces it. */
    @Volatile private var pendingText: TextEntry.Request? = null
    private var textTimeout: Job? = null

    /** The window said it let its display go on purpose (double-tap dim). */
    @Volatile private var dozing = false
    private var panelPower = PanelPower(on = false)
    @Volatile private var rearWentOffAt = 0L

    private val displayListener = object : DisplayManager.DisplayListener {
        override fun onDisplayAdded(displayId: Int) {}
        override fun onDisplayRemoved(displayId: Int) {}

        // Fires on every property change (brightness ramps, 120 to 60 Hz), so only a real
        // power transition is acted on (PanelPower).
        override fun onDisplayChanged(displayId: Int) {
            if (displayId != Panel.DISPLAY_ID) return
            when (panelPower.see(panelOn())) {
                PanelPower.Change.WENT_DARK -> {
                    rearWentOffAt = SystemClock.elapsedRealtime()
                    PanelAwake.setDozing(true)
                }
                PanelPower.Change.WOKE -> {
                    // A lit display is proof any sleep is over, whoever ended it; cleared here
                    // because a window that died while dozing can no longer say so itself.
                    dozing = false
                    bridge.setDozing(false)
                    PanelAwake.setDozing(false)
                    scope.launch { safely("wake supervise") { supervise() } }
                }
                PanelPower.Change.NONE -> Unit
            }
        }
    }

    private val receiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            when (intent?.action) {
                RearActivity.ACTION_TEXT_REQUEST -> {
                    val request = TextEntry.Request.parse(intent.getStringExtra(RearActivity.EXTRA_JSON)) ?: return
                    // One pending request: a newer one replaces an older one, and the box shows it.
                    pendingText = request
                    armTextTimeout(request.id)
                    scope.launch { safely("open text entry") { openTextEntry(request) } }
                }
                RearActivity.ACTION_TEXT_CANCEL -> {
                    val id = intent.getStringExtra(RearActivity.EXTRA_TEXT_ID) ?: return
                    // The same broadcast reaches an open TextEntryActivity, which closes itself.
                    if (pendingText?.id == id) pendingText = null
                }
                RearActivity.ACTION_TEXT_PENDING_ASK -> sendPendingText()
                RearActivity.ACTION_TEXT_RESULT -> {
                    if (pendingText?.id == intent.getStringExtra(RearActivity.EXTRA_TEXT_ID)) pendingText = null
                }
                RearActivity.ACTION_STRANDED -> {
                    scope.launch { safely("stranded") { if (bridge.ensureOnRear()) Log.w(TAG, "window was on the front display, moved back") } }
                }
                RearActivity.ACTION_WEATHER_REQUEST, ACTION_UNIT_CHANGED -> sendLatestWeather()
                NotificationRelay.ACTION_WAKE_REAR -> {
                    scope.launch { safely("notification wake") { bridge.wakeOwn() } }
                }
                RearActivity.ACTION_DOZING -> {
                    dozing = intent.getBooleanExtra(RearActivity.EXTRA_DOZING, false)
                    bridge.setDozing(dozing)
                    PanelAwake.setDozing(dozing)
                }
                RearActivity.ACTION_MIRROR_BINDER_ASK -> scope.launch { safely("mirror binder") { sendMirrorBinder() } }
                RearActivity.ACTION_MIRROR_STATE -> {
                    viewfinderOn = MirrorMode.parse(intent.getStringExtra(RearActivity.EXTRA_MIRROR_MODE)) == MirrorMode.VIEWFINDER
                    viewfinderButton.setActive(viewfinderOn)
                }
                ACTION_VIEWFINDER_CHANGED -> {
                    if (viewfinderButton.showing) viewfinderButton.show(ConfigStore.load(this@PetService).viewfinderBand())
                    if (viewfinderOn) sendViewfinder(on = true)
                }
                Intent.ACTION_SCREEN_OFF -> {
                    cameraKicks.trySend(Unit)
                    relightAfterLock()
                    scope.launch { safely("lock supervise") { supervise() } }
                }
                else -> {
                    cameraKicks.trySend(Unit)
                    scope.launch { safely("screen supervise") { supervise(afterUnlock = intent?.action == Intent.ACTION_USER_PRESENT) } }
                }
            }
        }
    }

    // -- the camera's viewfinder button --------------------------------------------------------

    private lateinit var viewfinderButton: ViewfinderButton
    private val mainHandler = Handler(Looper.getMainLooper())

    /** The rear window said it is showing the viewfinder. */
    @Volatile private var viewfinderOn = false

    /** The camera app has the main display, as last read; the button is up while it does. */
    @Volatile private var cameraInFront = false

    @Volatile private var camerasOpen = 0
    @Volatile private var lastCameraEventAt = 0L
    @Volatile private var lastCameraCloseAt = 0L
    private val openCameras = HashSet<String>()

    /** Wakes [watchCamera]; one kept while it is busy, so none is lost to its stopping. */
    private val cameraKicks = Channel<Unit>(Channel.CONFLATED)

    /**
     * A camera opening or closing is the only cheap sign that the camera app may have come or
     * gone; which app has the screen is the shell's to say, and it is asked only around these.
     */
    private val cameraAvailability = object : CameraManager.AvailabilityCallback() {
        override fun onCameraUnavailable(cameraId: String) = cameraUse(cameraId, open = true)
        override fun onCameraAvailable(cameraId: String) = cameraUse(cameraId, open = false)
    }

    /**
     * The shell's word on the camera app's use of a camera. The callback above misses the camera
     * app on HyperOS: it opens vendor camera ids that this app's CameraManager does not list.
     */
    private val shellCameraListener = object : ICameraListener.Stub() {
        override fun cameraInUse(inUse: Boolean) {
            mainHandler.post { cameraUse(SHELL_CAMERA_ID, inUse) }
        }
    }

    /** Main thread. A camera [cameraId] opened or closed: the watcher looks at what is in front. */
    private fun cameraUse(cameraId: String, open: Boolean) {
        // Every camera is reported available on registering: only one that was open has closed.
        if (open) { if (!openCameras.add(cameraId)) return } else { if (!openCameras.remove(cameraId)) return }
        camerasOpen = openCameras.size
        lastCameraEventAt = SystemClock.elapsedRealtime()
        if (!open) lastCameraCloseAt = lastCameraEventAt
        cameraKicks.trySend(Unit)
    }

    /** Follows the camera app on and off the main display for as long as [CameraWatch] says to. */
    private suspend fun watchCamera() {
        for (kick in cameraKicks) {
            while (true) {
                // Under a dark screen the camera may still hold the focus; nobody is framing anything.
                val screenOn = displays.getDisplay(Display.DEFAULT_DISPLAY)?.state == Display.STATE_ON
                val front = if (screenOn) bridge.cameraOnFront() else false
                // No answer (the shell is not bound yet) changes nothing; it is asked again.
                if (front != null && front != cameraInFront) {
                    Log.i(TAG, "camera app ${if (front) "came to" else "left"} the front ($camerasOpen camera(s) open)")
                    cameraInFront = front
                    mainHandler.post { onCameraFront(front) }
                }
                val now = SystemClock.elapsedRealtime()
                if (!screenOn || !CameraWatch.keepPolling(camerasOpen, now - lastCameraCloseAt, cameraInFront)) break
                delay(CameraWatch.pollDelay(now - lastCameraEventAt))
            }
        }
    }

    private fun onCameraFront(front: Boolean) {
        if (front) {
            viewfinderButton.show(ConfigStore.load(this).viewfinderBand())
        } else {
            viewfinderButton.hide()
            // The camera closed: its viewfinder leaves the rear with it.
            if (viewfinderOn) sendViewfinder(on = false)
        }
    }

    private fun onViewfinderTapped() {
        if (viewfinderOn) {
            // Taken as off here too: a window that died mirroring never said it stopped.
            viewfinderOn = false
            viewfinderButton.setActive(false)
            sendViewfinder(on = false)
            return
        }
        sendViewfinder(on = true)
        scope.launch {
            // The camera's rear splash is in front of the window: the window comes up over it.
            // It is translucent, so the splash is only paused under it, and the camera lives
            // (a stopped splash finishes the camera).
            safely("viewfinder raise") { bridge.raise() }
            // A rear that is dark, or asleep on purpose, is lit for it.
            safely("viewfinder wake") { bridge.wakeOwn() }
        }
    }

    private fun sendViewfinder(on: Boolean) {
        val config = ConfigStore.load(this)
        val (top, bottom) = config.viewfinderBand()
        sendBroadcast(
            Intent(RearActivity.ACTION_MIRROR_VIEWFINDER).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_MIRROR_ON, on)
                .putExtra(RearActivity.EXTRA_MIRROR_TOP, top)
                .putExtra(RearActivity.EXTRA_MIRROR_BOTTOM, bottom)
                .putExtra(RearActivity.EXTRA_MIRROR_FILL, config.viewfinderFill),
        )
    }

    /**
     * The window asked for the shell's mirror: only that binder is handed over, in a Bundle (an
     * Intent carries a binder no other way). The window's process runs the game's web page, so
     * it gets the two calls it needs and none of the rest of the shell service.
     */
    private fun sendMirrorBinder() {
        val binder = bridge.mirrorBinder()
        // Answered even without one, so the window goes back to the pet now rather than sitting black until it gives up.
        if (binder == null) Log.w(TAG, "no shell service to mirror with (is Shizuku running?)")
        sendBroadcast(
            Intent(RearActivity.ACTION_MIRROR_BINDER).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_BINDER, Bundle().apply { putBinder(RearActivity.EXTRA_BINDER, binder) }),
        )
    }

    override fun onCreate() {
        super.onCreate()
        ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        bridge = ShizukuBridge(applicationContext)
        displays = getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        panelPower = PanelPower(on = panelOn())
        displays.registerDisplayListener(displayListener, null)
        viewfinderButton = ViewfinderButton(this, ::onViewfinderTapped)

        ContextCompat.registerReceiver(this, receiver, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_USER_PRESENT)
            addAction(RearActivity.ACTION_TEXT_REQUEST)
            addAction(RearActivity.ACTION_TEXT_CANCEL)
            addAction(RearActivity.ACTION_TEXT_RESULT)
            addAction(RearActivity.ACTION_TEXT_PENDING_ASK)
            addAction(RearActivity.ACTION_STRANDED)
            addAction(RearActivity.ACTION_DOZING)
            addAction(RearActivity.ACTION_WEATHER_REQUEST)
            addAction(ACTION_UNIT_CHANGED)
            addAction(NotificationRelay.ACTION_WAKE_REAR)
            addAction(RearActivity.ACTION_MIRROR_BINDER_ASK)
            addAction(RearActivity.ACTION_MIRROR_STATE)
            addAction(ACTION_VIEWFINDER_CHANGED)
        }, ContextCompat.RECEIVER_NOT_EXPORTED)

        scope.launch { watchCamera() }
        runCatching { getSystemService(CameraManager::class.java).registerAvailabilityCallback(cameraAvailability, mainHandler) }
            .onFailure { Log.w(TAG, "cannot watch for the camera: $it") }

        val api = WeatherApi(OkHttpClient())
        val poll = WeatherPoll(
            fetch = { api.current(it.latitude, it.longitude, it.label, System.currentTimeMillis()) },
            geocode = { api.geocode(it)?.let { p -> WeatherPoll.Target(p.latitude, p.longitude, p.label) } },
            configNow = { ConfigStore.load(this) },
            onReading = ::sendWeather,
        ).also { weather = it }
        scope.launch { poll.run() }

        // Supervision runs the moment the shell service connects: a null isAlive() is not an answer.
        bridge.onConnected = {
            // A shell that died with the camera in use never said it closed; the new one says again if it is.
            mainHandler.post { cameraUse(SHELL_CAMERA_ID, open = false) }
            scope.launch {
                safely("camera watch") { if (!bridge.watchCamera(shellCameraListener)) Log.w(TAG, "the shell cannot watch the camera app") }
                // One look at what is in front: a camera opened before this shell existed raises no event of its own.
                lastCameraEventAt = SystemClock.elapsedRealtime()
                cameraKicks.trySend(Unit)
            }
            scope.launch { safely("connected supervise") { supervise() } }
        }

        scope.launch {
            while (isActive) {
                delay(WATCHDOG_INTERVAL_MS)
                safely("watchdog") { supervise() }
            }
        }
    }

    /** Places the window. [light]: somebody asked (the rear is lit); false is a recovery. */
    private fun place(light: Boolean) {
        val id = bridge.rearDisplayId()
        if (id < 0) { Log.w(TAG, "no rear display on this phone"); return }
        bridge.place(PAYLOAD, id, light)
        applyRearBrightness()
        scope.launch { delay(PLACED_SETTLE_MS); sendLatestWeather() }
    }

    /** The user's rear brightness choice, made HyperOS's: automatic, or their manual level. */
    private fun applyRearBrightness() {
        val config = ConfigStore.load(this)
        val level = config.rearBrightness
        when {
            config.rearBrightnessAuto -> bridge.setRearBrightnessAuto(true)
            level != null -> bridge.setRearBrightness(level)
        }
    }

    /** The one supervision pass: is the window up, and on the rear? */
    private fun supervise(afterUnlock: Boolean = false) {
        val decision = Watchdog.decide(watchdogState, bridge.isAlive(), dozing)
        watchdogState = decision.state
        if (decision.isNewState) {
            Log.i(TAG, when (decision.state) {
                Watchdog.State.DEAD -> "pet window not present, re-placing"
                Watchdog.State.DOZING -> "window asleep on purpose, watchdog standing down"
                Watchdog.State.ALIVE -> "pet window confirmed alive"
                Watchdog.State.UNKNOWN -> "not bound to the shell yet, asking again once it connects"
            })
        }
        if (decision.shouldRespawn) {
            // light = false: a recovery. The rear is lit afterwards only if it was lit before.
            place(light = false)
        }
        if (decision.state == Watchdog.State.ALIVE || afterUnlock) {
            if (bridge.ensureOnRear()) Log.w(TAG, "window was on the front display, moved back")
        }
    }

    /**
     * Locking the front also sleeps the rear. The pet is meant to stay up, so light it again a
     * moment later, but only if it went dark with the front and was not asleep on purpose,
     * both read now, before the sleep changes them.
     */
    private fun relightAfterLock() {
        val lockedAt = SystemClock.elapsedRealtime()
        val dozingAtLock = dozing
        scope.launch {
            delay(RELIGHT_AFTER_LOCK_MS)
            val together = kotlin.math.abs(rearWentOffAt - lockedAt) <= WENT_DARK_TOGETHER_MS
            if (LockRelight.relight(together, dozingAtLock)) {
                Log.i(TAG, "front locked and took the rear with it, lighting it again")
                safely("relight") { bridge.wakeOwn() }
            }
        }
    }

    private fun sendWeather(reading: WeatherReading) {
        sendBroadcast(
            Intent(RearActivity.ACTION_WEATHER)
                .setPackage(packageName)
                .putExtra(RearActivity.EXTRA_WEATHER_JSON, reading.toJson())
                .putExtra(RearActivity.EXTRA_UNIT, ConfigStore.load(this).temperatureUnit.name),
        )
    }

    /**
     * Opens the front-screen box. Through Shizuku when bound (shell uid may start it from the
     * background); otherwise a plain start from this foreground service, which Android may block
     * as a background activity launch, so a refusal is logged.
     */
    private fun openTextEntry(request: TextEntry.Request) {
        if (bridge.openTextEntry()) return
        Log.w(TAG, "shell service could not open the text box, trying a plain start")
        try {
            startActivity(
                Intent(this, TextEntryActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            )
        } catch (e: Exception) {
            Log.w(TAG, "plain start of the text box failed for ${request.id}: ${e.message}")
            // Nothing can show the box, so nothing will answer: drop the request rather than hold it.
            if (pendingText?.id == request.id) pendingText = null
        }
    }

    private fun armTextTimeout(id: String) {
        textTimeout?.cancel()
        textTimeout = scope.launch {
            delay(TEXT_TIMEOUT_MS)
            if (pendingText?.id != id) return@launch
            pendingText = null
            Log.i(TAG, "text request $id timed out unanswered")
            // Closes the box, and answers the page as a Cancel so it forgets the request too.
            sendBroadcast(
                Intent(RearActivity.ACTION_TEXT_CANCEL).setPackage(packageName)
                    .putExtra(RearActivity.EXTRA_TEXT_ID, id),
            )
            sendBroadcast(
                Intent(RearActivity.ACTION_TEXT_RESULT).setPackage(packageName)
                    .putExtra(RearActivity.EXTRA_TEXT_ID, id)
                    .putExtra(RearActivity.EXTRA_TEXT_OK, false)
                    .putExtra(RearActivity.EXTRA_TEXT, ""),
            )
        }
    }

    /** Answers the box's ask: the pending request, or an empty reply so the box closes itself. */
    private fun sendPendingText() {
        val request = pendingText
        sendBroadcast(
            Intent(RearActivity.ACTION_TEXT_PENDING).setPackage(packageName).apply {
                if (request != null) putExtra(RearActivity.EXTRA_JSON, request.toJson())
            },
        )
    }

    private fun sendLatestWeather() { WeatherPoll.latest?.let(::sendWeather) }

    private inline fun safely(what: String, block: () -> Unit) {
        try { block() } catch (e: CancellationException) { throw e } catch (e: Exception) { Log.e(TAG, "$what failed", e) }
    }

    private fun panelOn(): Boolean = displays.getDisplay(Panel.DISPLAY_ID)?.state == Display.STATE_ON

    /**
     * A foreground service must be handed a notification, but nobody should see it: the app does
     * not hold POST_NOTIFICATIONS, so Android 13+ keeps it out of the shade (the service stays in
     * the foreground all the same). The MIN channel keeps it silent and collapsed should the
     * system show it anyway. A channel's importance cannot be lowered once created, hence the new
     * id and the old channel deleted.
     */
    private fun notification(): Notification {
        val mgr = getSystemService(NotificationManager::class.java)
        runCatching { mgr.deleteNotificationChannel(OLD_CHANNEL) }
        mgr.createNotificationChannel(
            NotificationChannel(CHANNEL, "Keep-alive (hidden)", NotificationManager.IMPORTANCE_MIN).apply {
                setShowBadge(false)
            },
        )
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        return Notification.Builder(this, CHANNEL)
            .setContentTitle("Rear Tamagotchi")
            .setSmallIcon(R.mipmap.ic_launcher_foreground)
            .setContentIntent(open)
            .setOngoing(true)
            .setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_DEFERRED)
            .build()
    }

    // The process can be taken by "close all"; asking for the service back costs nothing.
    override fun onTaskRemoved(rootIntent: Intent?) {
        if (ConfigStore.load(this).showOnBack) runCatching { restart(this) }
        super.onTaskRemoved(rootIntent)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // The one first placement: lit when asked for ("Show on back"), a quiet recovery when
        // the system or the boot receiver brought the service back.
        val asked = intent?.action == ACTION_SHOW
        scope.launch { safely("placement") { place(light = asked) } }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        bridge.onConnected = {}
        displays.unregisterDisplayListener(displayListener)
        runCatching { unregisterReceiver(receiver) }
        runCatching { getSystemService(CameraManager::class.java).unregisterAvailabilityCallback(cameraAvailability) }
        mainHandler.removeCallbacksAndMessages(null)
        viewfinderButton.hide()
        // With the service goes the button that would turn it off.
        if (viewfinderOn) sendViewfinder(on = false)
        scope.cancel()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "ReartamaPet"
        private const val CHANNEL = "pet_hidden"
        private const val OLD_CHANNEL = "pet"
        /** Opaque to the shell; the window gets its config from ConfigStore and weather by broadcast. */
        private const val PAYLOAD = "{}"
        private const val NOTIFICATION_ID = 1
        private const val WATCHDOG_INTERVAL_MS = 10_000L
        /** Past HyperOS's own sleep of the rear after the power button. */
        private const val RELIGHT_AFTER_LOCK_MS = 700L
        private const val WENT_DARK_TOGETHER_MS = 1_500L
        /** Long enough for a fresh window to have registered its weather receiver. */
        private const val PLACED_SETTLE_MS = 1_500L
        /** A text box nobody answers is closed after this, so the pending request cannot linger. */
        private const val TEXT_TIMEOUT_MS = 5 * 60_000L
        const val ACTION_SHOW = "lamginx.reartama.SHOW"
        /** Settings to service: the temperature unit changed, so send the weather again. Package-scoped. */
        const val ACTION_UNIT_CHANGED = "lamginx.reartama.UNIT_CHANGED"
        /** Settings to service: the viewfinder's band or its fill changed. Package-scoped. */
        const val ACTION_VIEWFINDER_CHANGED = "lamginx.reartama.VIEWFINDER_CHANGED"

        /** The shell's report of the camera app, kept beside the camera ids CameraManager lists. */
        private const val SHELL_CAMERA_ID = "shell:camera-app"

        /** Starts (or re-places) the pet, lit: somebody asked. */
        fun start(c: Context) {
            c.startForegroundService(Intent(c, PetService::class.java).setAction(ACTION_SHOW))
        }

        /** Starts it without lighting the rear: boot and task removal. */
        fun restart(c: Context) {
            c.startForegroundService(Intent(c, PetService::class.java))
        }

        /** Stops the service, so its watchdog no longer puts the window back. "Remove from back". */
        fun stop(c: Context) {
            c.stopService(Intent(c, PetService::class.java))
        }
    }
}
