package lamginx.reartama.rear

import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.hardware.display.DisplayManager
import android.os.Binder
import android.os.Bundle
import android.os.IBinder
import android.os.Parcel
import android.os.SystemClock
import android.util.Log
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

    @Volatile private var dozing: Boolean? = null

    /** The service just connected: supervision can ask it real questions again. Binder thread. */
    @Volatile var onConnected: () -> Unit = {}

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
            .daemon(false).processNameSuffix("rear").debuggable(false).version(6)
    }

    private val connection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, binder: IBinder?) {
            service = if (binder != null && binder.pingBinder()) IRearService.Stub.asInterface(binder) else null
            // A new shell process starts awake (dozing false); only what this process KNOWS is
            // pushed, or its default would overwrite the shell's true while the rear slept.
            dozing?.let { d -> runCatching { service?.setDozing(d) } }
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
        if (status().ready) bind() else { bindWanted = true; armBinderListener(); requestBinder() }
    }

    /**
     * Asks the Shizuku manager for the server's binder. Shizuku's server pushes it only when the
     * app's uid starts or a process gains a foreground activity; this main process restarted
     * under a uid the `:rear` window kept alive, and it has no activity, so it is never pushed
     * (measured 2026-12-11: no binder for minutes after a restart, every bind "binder haven't
     * been received"). The manager answers REQUEST_BINDER (rish's route) on [binderReceiver].
     */
    private fun requestBinder() {
        if (pingShizuku()) return
        val now = SystemClock.elapsedRealtime()
        if (now - lastBinderRequest < BINDER_REQUEST_GAP_MS) return
        lastBinderRequest = now
        try {
            context.sendBroadcast(
                Intent(ACTION_REQUEST_BINDER)
                    .setPackage(SHIZUKU_MANAGER)
                    .addFlags(Intent.FLAG_INCLUDE_STOPPED_PACKAGES)
                    .putExtra("data", Bundle().apply { putBinder("binder", binderReceiver) }),
            )
        } catch (e: Exception) {
            Log.w(TAG, "could not ask the Shizuku manager for its binder: ${e.message}")
        }
    }

    @Volatile private var lastBinderRequest = -BINDER_REQUEST_GAP_MS

    private val binderReceiver = object : Binder() {
        override fun onTransact(code: Int, data: Parcel, reply: Parcel?, flags: Int): Boolean {
            if (code != 1) return super.onTransact(code, data, reply, flags)
            val binder = runCatching { data.readStrongBinder() }.getOrNull()
            if (binder == null || !binder.pingBinder()) {
                Log.w(TAG, "the Shizuku manager had no live binder to give")
                lastBinderRequest = -BINDER_REQUEST_GAP_MS
                return true
            }
            if (!pingShizuku()) {
                Log.i(TAG, "Shizuku binder received from the manager")
                // Fires the sticky binder listeners: the pending placement and a wanted bind.
                Shizuku.onBinderReceived(binder, context.packageName)
            }
            return true
        }
    }

    private fun pingShizuku() = try { Shizuku.pingBinder() } catch (_: Exception) { false }

    /** The service, binding and waiting for it if need be. Blocks: never from the main thread. */
    fun awaitService(timeoutMs: Long = 6_000, binderWaitMs: Long = timeoutMs): IRearService? {
        service?.let { return it }
        var bindAsked = pingShizuku()
        if (bindAsked) bind() else requestBinder()
        val start = System.currentTimeMillis()
        val deadline = start + timeoutMs
        try {
            while (service == null && System.currentTimeMillis() < deadline) {
                Thread.sleep(100)
                if (!bindAsked && pingShizuku()) { bindAsked = true; bind() }
                // No Shizuku binder by now: its server is not running, and no bind can follow.
                if (!bindAsked && System.currentTimeMillis() - start >= binderWaitMs) break
            }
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
        if (!s.ready) {
            Log.w(TAG, "not ready: $s — queuing")
            pending = payload to light
            armBinderListener()
            requestBinder()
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
        if (displayId < 0) return
        val svc = awaitService() ?: run { pending = payload to light; return }
        try { svc.place(payload, displayId, light) } catch (e: Exception) { lost("place", e) }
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
     * [hide], binding first so the shell's keep-alive is stopped too (it would otherwise put the
     * window straight back). Blocks: never from the main thread. False when the service could
     * not be reached, though the window itself is still told to finish.
     */
    fun hideAndWait(): Boolean {
        context.sendBroadcast(Intent(RearActivity.ACTION_FINISH).setPackage(context.packageName))
        val svc = awaitService() ?: return false
        return try { svc.hide(); true } catch (e: Exception) { lost("hide", e); false }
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

    /** Brings the window to the front of the rear. False when there is none (or unbound). */
    fun raise(): Boolean {
        val display = rearDisplayId()
        val svc = service ?: return false
        if (display < 0) return false
        return try { svc.raise(display) } catch (e: Exception) { lost("raise", e); false }
    }

    fun setDozing(value: Boolean) {
        dozing = value
        runCatching { service?.setDozing(value) }
            .onFailure { Log.w(TAG, "setDozing($value) failed: ${it.message}") }
    }

    /** Starts the front-screen text box. False when unbound or refused. */
    fun openTextEntry(): Boolean {
        val svc = service ?: return false
        return try { svc.openTextEntry() } catch (e: Exception) { lost("openTextEntry", e); false }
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

    /** HyperOS's automatic rear brightness on or off. Blocks while it binds. */
    fun setRearBrightnessAuto(auto: Boolean): Boolean {
        val svc = awaitService() ?: return false
        return try { svc.setRearBrightnessAuto(auto); true } catch (e: Exception) { lost("rear brightness mode", e); false }
    }

    /** The shell's screen mirror (an IRearMirror), for the rear window's process. Blocks while it binds. */
    fun mirrorBinder(): IBinder? {
        val svc = awaitService() ?: return null
        return try { svc.mirror() } catch (e: Exception) { lost("mirror binder", e); null }
    }

    /** Whether the system camera app has the front display; null when the service cannot be asked. */
    fun cameraOnFront(): Boolean? {
        val svc = service ?: run { bindWhenReachable(); return null }
        return try { svc.cameraOnFront() } catch (e: Exception) { lost("cameraOnFront", e); null }
    }

    /** Registers [listener] for the camera app's use of a camera; false when unbound or the shell cannot watch. */
    fun watchCamera(listener: lamginx.reartama.ICameraListener): Boolean {
        val svc = service ?: return false
        return try { svc.watchCamera(listener) } catch (e: Exception) { lost("watchCamera", e); false }
    }

    /** Lets the app draw over other apps, for the camera's button. Blocks while it binds. */
    fun allowOverlay(): Boolean {
        val svc = awaitService() ?: return false
        return try { svc.allowOverlay() } catch (e: Exception) { lost("overlay permission", e); false }
    }

    private companion object {
        const val TAG = "ReartamaBridge"
        const val SHIZUKU_MANAGER = "moe.shizuku.privileged.api"
        const val ACTION_REQUEST_BINDER = "rikka.shizuku.intent.action.REQUEST_BINDER"
        const val BINDER_REQUEST_GAP_MS = 5_000L
    }
}
