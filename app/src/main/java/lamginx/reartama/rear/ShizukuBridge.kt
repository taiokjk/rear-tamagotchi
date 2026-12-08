package lamginx.reartama.rear

import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.hardware.display.DisplayManager
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.util.Log
import lamginx.reartama.IRearEvents
import lamginx.reartama.IRearService
import lamginx.reartama.Panel
import rikka.shizuku.Shizuku

/**
 * The app process's side of the shell service (RearUserService): Shizuku permission, the
 * binding, and one method per AIDL call. Every call is a no-op returning a safe default while
 * the service is unbound, and a call that throws drops the binding so the next one rebinds.
 *
 * The blocking ones (those that [awaitService]) must not run on the main thread.
 */
class ShizukuBridge(private val context: Context) {

    data class Status(val running: Boolean, val granted: Boolean, val rearDisplayId: Int) {
        val ready get() = running && granted && rearDisplayId >= 0
    }

    @Volatile private var service: IRearService? = null

    /** A placement asked for before the service was reachable: done as soon as it is. */
    private var pending: Pair<String, Boolean>? = null

    /** Bind once Shizuku's binder arrives, for a bind asked for before it did. */
    @Volatile private var bindWanted = false
    private var binderListenerArmed = false

    /** The last payload, pushed again to a service that (re)connects. */
    @Volatile private var lastPayload: String? = null

    @Volatile private var dozing: Boolean? = null

    private val mainHandler = Handler(Looper.getMainLooper())

    /** The camera opened from the scene is gone and the pet's window is back on top. Main thread. */
    @Volatile var onCameraClosed: () -> Unit = {}

    /** Something covers the pet's window on the rear (true) or no longer does. Main thread. */
    @Volatile var onPanelCovered: (Boolean) -> Unit = {}

    /** The service just connected: supervision can ask it real questions again. Binder thread. */
    @Volatile var onConnected: () -> Unit = {}

    private val events = object : IRearEvents.Stub() {
        override fun onCameraClosed() {
            mainHandler.post { this@ShizukuBridge.onCameraClosed() }
        }

        override fun onPanelCovered(covered: Boolean) {
            mainHandler.post { this@ShizukuBridge.onPanelCovered(covered) }
        }
    }

    /**
     * The binder arrives after the app starts (Shizuku starting later, or being started by the
     * user): whatever was waiting for it goes then. Registered once, sticky, so a binder already
     * there fires at once.
     */
    private fun armBinderListener() {
        if (binderListenerArmed) return
        binderListenerArmed = true
        try {
            Shizuku.addBinderReceivedListenerSticky {
                pending?.let { (p, light) -> pending = null; place(p, light) }
                if (bindWanted) { bindWanted = false; bind() }
            }
        } catch (e: Exception) {
            binderListenerArmed = false
            Log.e(TAG, "could not register the Shizuku binder listener", e)
        }
    }

    private val args by lazy {
        Shizuku.UserServiceArgs(ComponentName(context.packageName, RearUserService::class.java.name))
            .daemon(false).processNameSuffix("rear").debuggable(false).version(1)
    }

    private val connection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            service = if (binder != null && binder.pingBinder()) IRearService.Stub.asInterface(binder) else null
            // A new shell process starts awake (dozing false); only what this process KNOWS is
            // pushed, or its default would overwrite the shell's true while the rear slept.
            dozing?.let { d -> runCatching { service?.setDozing(d) } }
            runCatching { service?.setEvents(events) }
            lastPayload?.let { p -> runCatching { service?.update(p) } }
            pending?.let { (p, light) -> pending = null; place(p, light) }
            if (service != null) onConnected()
        }

        override fun onServiceDisconnected(name: ComponentName?) { service = null }
    }

    fun status(): Status {
        val running = try { Shizuku.pingBinder() } catch (_: Exception) { false }
        val granted = try {
            running && !Shizuku.isPreV11() &&
                Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED
        } catch (_: Exception) { false }
        return Status(running, granted, rearDisplayId())
    }

    /** The rear display's id, or -1 when this phone has none (display 1 is the rear on a Xiaomi 17 / 18 Pro). */
    fun rearDisplayId(): Int {
        val dm = context.getSystemService(Context.DISPLAY_SERVICE) as DisplayManager
        return if (dm.getDisplay(Panel.DISPLAY_ID) != null) Panel.DISPLAY_ID else -1
    }

    fun requestPermission(@Suppress("UNUSED_PARAMETER") activity: Activity, requestCode: Int = 4117) {
        if (!Shizuku.pingBinder() || Shizuku.isPreV11()) return
        if (Shizuku.checkSelfPermission() == PackageManager.PERMISSION_GRANTED) { bind(); return }
        Shizuku.requestPermission(requestCode)
    }

    /** Starts the shell-uid service through Shizuku. A no-op once bound. */
    fun bind() {
        if (service != null) return
        try { Shizuku.bindUserService(args, connection) } catch (e: Exception) { Log.e(TAG, "bind failed", e) }
    }

    /**
     * Bind now if Shizuku is reachable, else when its binder arrives. The same recovery whenever
     * a call finds the service gone.
     */
    private fun bindWhenReachable() {
        if (status().ready) bind() else { bindWanted = true; armBinderListener() }
    }

    /** The service, binding and waiting for it if need be. Blocks: never from the main thread. */
    fun awaitService(timeoutMs: Long = 6_000): IRearService? {
        service?.let { return it }
        bind()
        val deadline = System.currentTimeMillis() + timeoutMs
        try {
            while (service == null && System.currentTimeMillis() < deadline) Thread.sleep(100)
        } catch (_: InterruptedException) {
            Thread.currentThread().interrupt()
            return null
        }
        return service
    }

    private fun lost(what: String, e: Exception) {
        Log.e(TAG, "$what failed", e)
        service = null
    }

    /**
     * Places the pet's window on the rear. [light]: somebody asked for it (the rear is lit);
     * false is a recovery (lit only if it was). Queued until Shizuku and the service are
     * reachable.
     */
    fun place(payload: String, light: Boolean = true) {
        val s = status()
        lastPayload = payload
        if (!s.ready) {
            Log.w(TAG, "not ready: $s — queuing")
            pending = payload to light
            armBinderListener()
            return
        }
        val svc = service ?: run { pending = payload to light; bind(); return }
        try { svc.place(payload, s.rearDisplayId, light) } catch (e: Exception) { lost("place", e) }
    }

    /**
     * The same, to an explicit display (the debug "Place now" button): `place(payload, id, light)`
     * as the service sees it. Blocks while the service binds.
     */
    fun place(payload: String, displayId: Int, light: Boolean) {
        lastPayload = payload
        if (displayId < 0) return
        val svc = awaitService() ?: run { pending = payload to light; return }
        try { svc.place(payload, displayId, light) } catch (e: Exception) { lost("place", e) }
    }

    fun update(payload: String) {
        lastPayload = payload
        try { service?.update(payload) } catch (e: Exception) { lost("update", e) }
    }

    /**
     * Takes the window down. The finish is the app's to send (the window's receiver takes
     * nothing from outside the app — once exported for the shell uid, any app on the phone could
     * take it down).
     */
    fun hide() {
        context.sendBroadcast(Intent(RearActivity.ACTION_FINISH).setPackage(context.packageName))
        try { service?.hide() } catch (e: Exception) { Log.e(TAG, "hide failed", e) }
    }

    /**
     * Whether the window is there: true or false when the service says, null when it cannot be
     * asked (unbound — a bind is started, and [onConnected] fires with a real answer).
     */
    fun isAlive(): Boolean? {
        val svc = service ?: run { bindWhenReachable(); return null }
        return try { svc.isAlive() } catch (e: Exception) {
            lost("isAlive", e); bindWhenReachable(); null
        }
    }

    /** Pulls the window back to the rear if it has been hoisted onto the main display. */
    fun ensureOnRear(): Boolean {
        val svc = service ?: return false
        val id = rearDisplayId()
        if (id < 0) return false
        return try { svc.ensureOnRear(id) } catch (e: Exception) { lost("ensureOnRear", e); false }
    }

    /**
     * Lights the rear, unless the other build's window has it. False when nothing was lit (or
     * unbound).
     */
    fun wakeOwn(): Boolean {
        val display = rearDisplayId()
        val svc = service ?: return false
        if (display < 0) return false
        return try { svc.wakeOwn(display) } catch (e: Exception) { lost("wakeOwn", e); false }
    }

    fun setDozing(value: Boolean) {
        dozing = value
        runCatching { service?.setDozing(value) }
            .onFailure { Log.w(TAG, "setDozing($value) failed: ${it.message}") }
    }

    /** Opens the system camera on the rear. False when unbound or refused. */
    fun openCamera(): Boolean {
        val display = rearDisplayId()
        val svc = service ?: return false
        if (display < 0) return false
        return try { svc.openCamera(display) } catch (e: Exception) { lost("openCamera", e); false }
    }

    /**
     * Hides ([installed] false) or restores HyperOS's own rear-screen app. Null when the service
     * could not be reached. Blocks while it binds.
     */
    fun setXiaomiRearApp(installed: Boolean): Boolean? {
        val svc = awaitService() ?: return null
        return try {
            if (installed) svc.restoreXiaomiRearApp() else svc.removeXiaomiRearApp()
        } catch (e: Exception) {
            lost("xiaomi rear app change", e); false
        }
    }

    fun removeXiaomiRearApp(): Boolean = setXiaomiRearApp(false) == true

    fun restoreXiaomiRearApp(): Boolean = setXiaomiRearApp(true) == true

    /** What the system says about the rear, for a bug report; null when unreachable. Blocks. */
    fun rearReport(): String? {
        val svc = awaitService() ?: return null
        return try { svc.rearReport() } catch (e: Exception) { lost("rear report", e); null }
    }

    /** The rear's own brightness (1 to 255), or null when it cannot be read. Blocks. */
    fun rearBrightness(): Int? {
        val svc = awaitService() ?: return null
        return try {
            svc.rearBrightness().takeIf { it in 1..255 }
        } catch (e: Exception) { lost("rear brightness read", e); null }
    }

    /** Sets the rear's own brightness, and its mode to manual. Blocks while it binds. */
    fun setRearBrightness(value: Int): Boolean {
        val svc = awaitService() ?: return false
        return try { svc.setRearBrightness(value); true } catch (e: Exception) { lost("rear brightness write", e); false }
    }

    /** Milliseconds since the rear touchscreen last reported a touch; null when none yet or unbound. */
    fun msSinceRearTouch(): Long? =
        runCatching { service?.msSinceRearTouch() }.getOrNull()?.takeIf { it >= 0 }

    private companion object {
        const val TAG = "ReartamaBridge"
    }
}
