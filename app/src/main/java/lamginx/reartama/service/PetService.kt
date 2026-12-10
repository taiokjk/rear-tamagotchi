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
import android.hardware.display.DisplayManager
import android.os.IBinder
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
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import lamginx.reartama.Panel
import lamginx.reartama.R
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.WeatherApi
import lamginx.reartama.data.WeatherReading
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
                RearActivity.ACTION_OPEN_CAMERA -> {
                    // Not a placement problem, so it skips supervision: second-guessing the
                    // window's position as the camera is about to cover it would fight it.
                    scope.launch { safely("open camera") { if (!bridge.openCamera()) Log.w(TAG, "camera did not open on the rear (bridge unbound or refused)") } }
                }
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
                Intent.ACTION_SCREEN_OFF -> {
                    relightAfterLock()
                    scope.launch { safely("lock supervise") { supervise() } }
                }
                else -> scope.launch { safely("screen supervise") { supervise(afterUnlock = intent?.action == Intent.ACTION_USER_PRESENT) } }
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        bridge = ShizukuBridge(applicationContext)
        displays = getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        panelPower = PanelPower(on = panelOn())
        displays.registerDisplayListener(displayListener, null)

        ContextCompat.registerReceiver(this, receiver, IntentFilter().apply {
            addAction(Intent.ACTION_SCREEN_ON)
            addAction(Intent.ACTION_SCREEN_OFF)
            addAction(Intent.ACTION_USER_PRESENT)
            addAction(RearActivity.ACTION_OPEN_CAMERA)
            addAction(RearActivity.ACTION_TEXT_REQUEST)
            addAction(RearActivity.ACTION_TEXT_CANCEL)
            addAction(RearActivity.ACTION_TEXT_RESULT)
            addAction(RearActivity.ACTION_TEXT_PENDING_ASK)
            addAction(RearActivity.ACTION_STRANDED)
            addAction(RearActivity.ACTION_DOZING)
            addAction(RearActivity.ACTION_WEATHER_REQUEST)
            addAction(ACTION_UNIT_CHANGED)
            addAction(NotificationRelay.ACTION_WAKE_REAR)
        }, ContextCompat.RECEIVER_NOT_EXPORTED)

        val api = WeatherApi(OkHttpClient())
        val poll = WeatherPoll(
            fetch = { api.current(it.latitude, it.longitude, it.label, System.currentTimeMillis()) },
            geocode = { api.geocode(it)?.let { p -> WeatherPoll.Target(p.latitude, p.longitude, p.label) } },
            configNow = { ConfigStore.load(this) },
            onReading = ::sendWeather,
        ).also { weather = it }
        scope.launch { poll.run() }

        // Supervision runs the moment the shell service connects: a null isAlive() is not an answer.
        bridge.onConnected = { scope.launch { safely("connected supervise") { supervise() } } }
        bridge.onCameraClosed = { scope.launch { safely("camera closed") { bridge.ensureOnRear() } } }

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
        scope.launch { delay(PLACED_SETTLE_MS); sendLatestWeather() }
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
        bridge.onCameraClosed = {}
        displays.unregisterDisplayListener(displayListener)
        runCatching { unregisterReceiver(receiver) }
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
