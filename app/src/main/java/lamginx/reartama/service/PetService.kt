package lamginx.reartama.service

import android.app.Activity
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
import lamginx.reartama.Panel
import lamginx.reartama.R
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.WeatherApi
import lamginx.reartama.data.WeatherReading
import lamginx.reartama.rear.MirrorMode
import lamginx.reartama.rear.RearActivity
import lamginx.reartama.rear.RearHost
import lamginx.reartama.ui.CastConsentActivity
import lamginx.reartama.ui.MainActivity
import lamginx.reartama.ui.TextEntryActivity
import okhttp3.OkHttpClient

/**
 * Keeps the pet on the rear display. A foreground service whose whole job is supervision: it
 * places the window ([RearHost], as an ordinary app) and puts it back when it dies or something
 * else takes the rear. HyperOS refuses a placement while the phone is locked, so a window lost
 * then comes back at the unlock. It owns the weather clock and relays readings to the window
 * (a separate process) by package-scoped broadcast.
 *
 * Everything that places goes through [supervise]/[place], so there is one path, not several
 * that could disagree.
 */
class PetService : Service() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private lateinit var host: RearHost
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
            if (displayId == Panel.DISPLAY_ID) seeRear()
        }
    }

    /**
     * Reads whether the rear is awake and acts on a change. Called on its display's changes and,
     * because a rear that naps or wakes with HyperOS's always-on face up may change nothing
     * about its display, on a timer as well ([REAR_POLL_MS]).
     */
    private fun seeRear() {
        when (synchronized(panelPower) { panelPower.see(panelOn()) }) {
            PanelPower.Change.WENT_DARK -> {
                rearWentOffAt = SystemClock.elapsedRealtime()
                PanelAwake.setDozing(true)
            }
            PanelPower.Change.WOKE -> {
                // An awake rear is proof any sleep is over, whoever ended it; cleared here
                // because a window that died while dozing can no longer say so itself.
                dozing = false
                PanelAwake.setDozing(false)
                // HyperOS put its own rear screen over the window as the rear went to sleep
                // (its always-on face): the window goes back on top now that it is awake.
                scope.launch { safely("wake supervise") { supervise() } }
            }
            PanelPower.Change.NONE -> Unit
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
                    // Started again with the rear as its display, which is where the system then puts it.
                    scope.launch { safely("stranded") { if (host.place(light = false)) Log.w(TAG, "window was on the front display, asked back onto the rear") } }
                }
                RearActivity.ACTION_WEATHER_REQUEST, ACTION_UNIT_CHANGED -> sendLatestWeather()
                NotificationRelay.ACTION_WAKE_REAR -> {
                    scope.launch { safely("notification wake") { quietWake() } }
                }
                RearActivity.ACTION_DOZING -> {
                    dozing = intent.getBooleanExtra(RearActivity.EXTRA_DOZING, false)
                    PanelAwake.setDozing(dozing)
                }
                RearActivity.ACTION_MIRROR_BINDER_ASK -> withCast { allowed -> sendMirrorBinder(if (allowed) cast.binder else null) }
                RearActivity.ACTION_MIRROR_STATE -> {
                    viewfinderOn = MirrorMode.parse(intent.getStringExtra(RearActivity.EXTRA_MIRROR_MODE)) == MirrorMode.VIEWFINDER
                    viewfinderButton.setActive(viewfinderOn)
                }
                RearActivity.ACTION_MIRROR_COVERED -> onViewfinderCovered()
                ACTION_VIEWFINDER_CHANGED -> {
                    if (viewfinderButton.showing) viewfinderButton.show(ConfigStore.load(this@PetService).viewfinderBand())
                    if (viewfinderOn) sendViewfinder(on = true)
                }
                Intent.ACTION_SCREEN_OFF -> {
                    // Nobody is looking at a front screen that is off: its capture ends with it.
                    cast.release()
                    cameraKicks.trySend(Unit)
                    relightAfterLock()
                    scope.launch { safely("lock supervise") { supervise() } }
                }
                else -> {
                    cameraKicks.trySend(Unit)
                    scope.launch { safely("screen supervise") { supervise() } }
                }
            }
        }
    }

    // -- the camera's viewfinder button --------------------------------------------------------

    private lateinit var viewfinderButton: ViewfinderButton
    private lateinit var frontWatch: FrontWatch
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

    /** A camera opening or closing is the sign that somebody is framing a picture ([CameraWatch.inUse]). */
    /**
     * HyperOS's camera app opens a camera other apps are not told about (id 5 on a Xiaomi 18 Pro;
     * "ignore the status update of camera: 5"), so [cameraAvailability] never hears of it. What
     * is told is that the flash of a camera they do know went out of reach while it is open,
     * and came back when it closed (measured 2026-12-16). The flashlight itself is not this:
     * a torch switched on is still an available one.
     */
    private val torchAvailability = object : CameraManager.TorchCallback() {
        override fun onTorchModeUnavailable(cameraId: String) = cameraUse("flash of $cameraId", open = true)
        override fun onTorchModeChanged(cameraId: String, enabled: Boolean) = cameraUse("flash of $cameraId", open = false)
    }

    private val cameraAvailability = object : CameraManager.AvailabilityCallback() {
        override fun onCameraUnavailable(cameraId: String) = cameraUse(cameraId, open = true)
        override fun onCameraAvailable(cameraId: String) = cameraUse(cameraId, open = false)
    }

    /** Main thread. A camera [cameraId] opened or closed: the watcher looks at what is in front. */
    private fun cameraUse(cameraId: String, open: Boolean) {
        // Every camera is reported available on registering: only one that was open has closed.
        if (open) { if (!openCameras.add(cameraId)) return } else { if (!openCameras.remove(cameraId)) return }
        camerasOpen = openCameras.size
        lastCameraEventAt = SystemClock.elapsedRealtime()
        if (!open) lastCameraCloseAt = lastCameraEventAt
        // The watcher waits out a lens switch before it calls the camera gone, which keeps a
        // viewfinder up through one. A button with no viewfinder to turn off has nothing to
        // wait for: it goes with the camera, and comes back with it.
        if (camerasOpen == 0 && !viewfinderOn) viewfinderButton.hide()
        else if (open && cameraInFront && !viewfinderButton.showing) viewfinderButton.show(ConfigStore.load(this).viewfinderBand())
        cameraKicks.trySend(Unit)
    }

    /** Follows a camera on and off the main display for as long as [CameraWatch] says to. */
    private suspend fun watchCamera() {
        for (kick in cameraKicks) {
            while (true) {
                // Under a dark screen nobody is framing anything.
                val screenOn = displays.getDisplay(Display.DEFAULT_DISPLAY)?.state == Display.STATE_ON
                val now = SystemClock.elapsedRealtime()
                // With usage access, only the camera app's own camera counts; without, anybody's.
                val front = screenOn && CameraWatch.inUse(camerasOpen, now - lastCameraCloseAt, host.locked) &&
                    frontWatch.read()?.cameraInFront(openedOnRear = { host.ask()?.cameraOut == true }) != false
                if (front != cameraInFront) {
                    Log.i(TAG, "a camera ${if (front) "came to" else "left"} the front ($camerasOpen open)")
                    cameraInFront = front
                    mainHandler.post { onCameraFront(front) }
                }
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
            if (viewfinderOn) { viewfinderHold.dropped(); sendViewfinder(on = false) }
            // A window lost under the camera was left alone until now.
            scope.launch { safely("camera left supervise") { supervise() } }
        }
    }

    private fun onViewfinderTapped() {
        if (viewfinderOn) {
            // Taken as off here too: a window that died mirroring never said it stopped.
            viewfinderOn = false
            viewfinderButton.setActive(false)
            viewfinderHold.dropped()
            sendViewfinder(on = false)
            return
        }
        // Allowed first, so the rear does not sit black behind a prompt on the front.
        withCast { allowed ->
            if (!allowed) return@withCast
            viewfinderHold.asked(SystemClock.elapsedRealtime())
            sendViewfinder(on = true)
            scope.launch {
                // The camera's rear splash is in front of the window: the window comes up over it.
                // It is translucent, so the splash is only paused under it, and the camera lives
                // (a stopped splash finishes the camera).
                // Lit with it: a rear that is dark, or asleep on purpose, is lit for the viewfinder.
                safely("viewfinder raise") { host.place(light = true) }
            }
        }
    }

    private val viewfinderHold = ViewfinderHold()

    /**
     * The window was covered while showing the viewfinder, by the camera's own rear page as a
     * rule ([ViewfinderHold]): it is raised over that again, and shown the viewfinder again in
     * case it was stopped and let it go. Main thread.
     */
    private fun onViewfinderCovered() {
        // Neither is somebody framing a picture: the lock and the dark screen end the capture.
        if (!cast.active || host.locked) return
        if (!viewfinderHold.putBack(SystemClock.elapsedRealtime(), viewfinderOn)) return
        Log.i(TAG, "something came over the viewfinder on the rear: the window is raised again")
        sendViewfinder(on = true)
        scope.launch { safely("viewfinder raise again") { host.place(light = true) } }
    }

    // -- the screen capture the mirror draws -----------------------------------------------------

    private lateinit var cast: ScreenCast

    /** What waits on the capture prompt's answer. Main thread. */
    private var afterConsent: ((Boolean) -> Unit)? = null

    /**
     * Runs [then] with whether there is a capture to mirror with, asking the user for one when
     * there is none: Android's prompt, on the front screen ([CastConsentActivity]), whose answer
     * comes back as [ACTION_CAST_RESULT]. A locked phone shows no prompt, so the answer is no.
     * Main thread.
     */
    private fun withCast(then: (Boolean) -> Unit) {
        if (cast.active) { then(true); return }
        if (host.locked) { Log.i(TAG, "the phone is locked: no capture prompt, no mirror"); then(false); return }
        // One prompt, one waiter: an older ask is told no.
        afterConsent?.invoke(false)
        afterConsent = then
        try {
            startActivity(Intent(this, CastConsentActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: Exception) {
            Log.w(TAG, "the capture prompt could not be opened: ${e.message}")
            afterConsent = null
            then(false)
        }
    }

    /** The prompt's answer. The capture may only be taken up by a media projection foreground service, so it becomes one first. */
    private fun onCastResult(intent: Intent) {
        val code = intent.getIntExtra(EXTRA_CAST_CODE, Activity.RESULT_CANCELED)
        val data = intent.getParcelableExtra(EXTRA_CAST_DATA, Intent::class.java)
        val then = afterConsent
        afterConsent = null
        var allowed = false
        if (code == Activity.RESULT_OK && data != null) {
            try {
                foreground(ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE or ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
                allowed = cast.begin(code, data)
            } catch (e: Exception) {
                Log.w(TAG, "could not take up the screen capture: $e")
            }
            if (!allowed) runCatching { foreground(ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE) }
        } else {
            Log.i(TAG, "screen capture not allowed")
        }
        then?.invoke(allowed)
    }

    /** The capture is over, whoever ended it: a mirror still showing has nothing to show. Main thread. */
    private fun onCastEnded() {
        if (cast.active) return
        runCatching { foreground(ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE) }
        sendBroadcast(Intent(RearActivity.ACTION_MIRROR_STOPPED).setPackage(packageName))
        viewfinderHold.dropped()
        viewfinderOn = false
        viewfinderButton.setActive(false)
    }

    private fun foreground(type: Int) = ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(), type)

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
     * The window asked for the mirror: only that binder is handed over, in a Bundle (an Intent
     * carries a binder no other way). The window's process runs the game's web page, so it gets
     * the two calls it needs and nothing else of the app.
     */
    private fun sendMirrorBinder(binder: IBinder?) {
        // Answered even without one, so the window goes back to the pet now rather than sitting black until it gives up.
        if (binder == null) Log.w(TAG, "nothing to mirror the front screen with")
        sendBroadcast(
            Intent(RearActivity.ACTION_MIRROR_BINDER).setPackage(packageName)
                .putExtra(RearActivity.EXTRA_BINDER, Bundle().apply { putBinder(RearActivity.EXTRA_BINDER, binder) }),
        )
    }

    override fun onCreate() {
        super.onCreate()
        foreground(ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        host = RearHost(applicationContext)
        cast = ScreenCast(this, ::onCastEnded)
        frontWatch = FrontWatch(applicationContext)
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
            addAction(RearActivity.ACTION_MIRROR_COVERED)
            addAction(ACTION_VIEWFINDER_CHANGED)
        }, ContextCompat.RECEIVER_NOT_EXPORTED)

        scope.launch { watchCamera() }
        runCatching { getSystemService(CameraManager::class.java).registerAvailabilityCallback(cameraAvailability, mainHandler) }
            .onFailure { Log.w(TAG, "cannot watch for the camera: $it") }
        runCatching { getSystemService(CameraManager::class.java).registerTorchCallback(torchAvailability, mainHandler) }
            .onFailure { Log.w(TAG, "cannot watch the flash: $it") }

        val api = WeatherApi(OkHttpClient())
        val poll = WeatherPoll(
            fetch = { api.current(it.latitude, it.longitude, it.label, System.currentTimeMillis()) },
            geocode = { api.geocode(it)?.let { p -> WeatherPoll.Target(p.latitude, p.longitude, p.label) } },
            configNow = { ConfigStore.load(this) },
            onReading = ::sendWeather,
        ).also { weather = it }
        scope.launch { poll.run() }

        scope.launch {
            while (isActive) {
                delay(REAR_POLL_MS)
                safely("rear poll") { seeRear() }
            }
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
        if (!host.place(light)) return
        scope.launch { delay(PLACED_SETTLE_MS); sendLatestWeather() }
    }

    /** The one supervision pass: is the window up, and showing on the rear? */
    private fun supervise() {
        val decision = Watchdog.decide(watchdogState, host.isAlive(), dozing)
        watchdogState = decision.state
        if (decision.isNewState) {
            Log.i(TAG, when (decision.state) {
                Watchdog.State.DEAD -> "pet window not present, re-placing"
                Watchdog.State.DOZING -> "window asleep on purpose, watchdog standing down"
                Watchdog.State.ALIVE -> "pet window confirmed alive"
                Watchdog.State.UNKNOWN -> "the window could not be asked"
            })
        }
        // light = false: a recovery. Under the lock it can only raise a window that is still
        // there (RearHost.place); one that is gone is placed when the unlock comes here again.
        // Not under the camera: opened on the front, it puts a page of its own on the
        // rear, and the pet popping up over that some seconds later is nobody's wish. The
        // viewfinder button raises the window when it is wanted, and the camera closing comes here again.
        if (decision.shouldRespawn && !(cameraInFront && !viewfinderOn)) place(light = false)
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
                safely("relight") { quietWake() }
            }
        }
    }

    /**
     * Lights the rear for something that is not the user's doing, and says so to the window
     * first, so it does not take the wake for the user's ([lamginx.reartama.rear.LitClock]).
     * A rear already awake is left alone: a wake there would only start HyperOS's timeout again.
     */
    private fun quietWake() {
        if (host.rearAwake()) return
        sendBroadcast(Intent(RearActivity.ACTION_QUIET_WAKE).setPackage(packageName))
        host.wake()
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
     * Opens the front-screen box: a start from the background, which Android allows this app
     * while it may draw over other apps (Setup's checklist). A refusal is logged.
     */
    private fun openTextEntry(request: TextEntry.Request) {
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

    /** The rear is awake ([RearHost.rearAwake]): its display state does not say so. */
    private fun panelOn(): Boolean = host.rearAwake()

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
            NotificationChannel(CHANNEL, getString(R.string.keep_alive_channel), NotificationManager.IMPORTANCE_MIN).apply {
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
        if (intent?.action == ACTION_CAST_RESULT) { onCastResult(intent); return START_STICKY }
        // The one first placement: lit when asked for ("Show on back"), a quiet recovery when
        // the system or the boot receiver brought the service back.
        val asked = intent?.action == ACTION_SHOW
        scope.launch { safely("placement") { place(light = asked) } }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        displays.unregisterDisplayListener(displayListener)
        runCatching { unregisterReceiver(receiver) }
        runCatching { getSystemService(CameraManager::class.java).unregisterAvailabilityCallback(cameraAvailability) }
        runCatching { getSystemService(CameraManager::class.java).unregisterTorchCallback(torchAvailability) }
        mainHandler.removeCallbacksAndMessages(null)
        viewfinderButton.hide()
        // With the service goes the button that would turn it off.
        if (viewfinderOn) sendViewfinder(on = false)
        cast.release()
        scope.cancel()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "ReartamaPet"
        private const val CHANNEL = "pet_hidden"
        private const val OLD_CHANNEL = "pet"
        private const val NOTIFICATION_ID = 1
        private const val WATCHDOG_INTERVAL_MS = 10_000L
        /** How soon a wake of the rear is noticed; the reading is a cached one and costs next to nothing. */
        private const val REAR_POLL_MS = 500L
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
        /** The capture prompt's answer ([CastConsentActivity]): [EXTRA_CAST_CODE] and [EXTRA_CAST_DATA], its result. */
        const val ACTION_CAST_RESULT = "lamginx.reartama.CAST_RESULT"
        const val EXTRA_CAST_CODE = "code"
        const val EXTRA_CAST_DATA = "data"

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
