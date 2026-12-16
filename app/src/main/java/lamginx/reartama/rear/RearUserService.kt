package lamginx.reartama.rear

import android.content.Context
import android.util.Log
import lamginx.reartama.BuildConfig
import lamginx.reartama.IRearService
import lamginx.reartama.Panel
import lamginx.reartama.rear.SurfaceDump.Where
import java.io.BufferedReader
import java.io.InputStreamReader
import kotlin.system.exitProcess

/**
 * Runs inside Shizuku's shell-privileged process (uid 2000) and keeps the pet's window on the
 * rear display. Ported from Magic Rear's RearUserService, cut to placement, recovery and the
 * two rear settings; its comments keep the device findings the logic rests on.
 */
class RearUserService : IRearService.Stub {

    @Suppress("unused") constructor()

    /** Shizuku 13+ hands a Context of our package here: the display's state is read through it. */
    @Suppress("unused") constructor(context: Context) { this.context = context }

    private var context: Context? = null

    /** Volatile: binder calls and the keep-alive read it off the lock. */
    @Volatile private var placedDisplayId = -1

    /** Last payload shown, so the keep-alive can re-place without the app's help. */
    @Volatile private var lastPayload: String = "{}"
    @Volatile private var keepAlive: Thread? = null

    /**
     * The window was hidden on purpose (hide()) and no place() has come since. hide() only
     * forgets the display and the app sends an async FINISH, so for a moment the task is still
     * listed on the rear — and an isAlive() racing it adopted it again and the keep-alive then
     * re-placed it. Set first thing in hide(), cleared in place().
     */
    @Volatile private var hiddenOnPurpose = false

    /** Consecutive failed attempts to move the window off the main display. */
    private var strandStrikes = 0

    /** When the window was last rebuilt from scratch, for the cooldown below. */
    private var lastReplaceAt = 0L

    /**
     * Whether the window is asleep on purpose. Volatile: the keep-alive reads it and a binder
     * thread writes it.
     */
    @Volatile private var dozing = false

    /** place() and ensureOnRear() both place; two at once moved the same task twice and the second threw. */
    private val placing = Any()

    /**
     * A thread whose body cannot kill the process: anything it throws, an Error too, is logged
     * and that thread's work ends. An uncaught throwable in any thread kills app_process.
     */
    private inline fun guarded(crossinline body: () -> Unit): Thread = Thread {
        try { body() } catch (e: Throwable) { Log.e(TAG, "a shell thread (${Thread.currentThread().name}) failed", e) }
    }

    override fun destroy() {
        keepAlive?.interrupt()
        stopMirror("the service is going")
        stopCameraWatch()
        exitProcess(0)
    }

    // -- the screen mirror -----------------------------------------------------------------

    private val mirrorLock = Any()
    private var mirrorDisplay: android.hardware.display.VirtualDisplay? = null
    private var mirrorClient: android.os.IBinder? = null

    /** A mirror is being shown: the rear is kept awake for it ([syncRearTimeout]). */
    @Volatile private var mirroring = false

    private val mirrorDeath = android.os.IBinder.DeathRecipient { stopMirror("the window's process died") }

    private val mirror = object : lamginx.reartama.IRearMirror.Stub() {
        override fun start(surface: android.view.Surface?, width: Int, height: Int, client: android.os.IBinder?): Boolean =
            startMirror(surface, width, height, client)

        override fun stop(client: android.os.IBinder?) {
            // The viewfinder (main process) and the full mirror (the window's) each stop their own.
            synchronized(mirrorLock) {
                if (mirrorClient !== client) return
                stopMirror("asked")
            }
        }
    }

    override fun mirror(): android.os.IBinder = mirror

    /**
     * Mirrors the main display into [surface], the way scrcpy does: shell uid may create a
     * virtual display that mirrors another (CAPTURE_VIDEO_OUTPUT), with no consent dialog and
     * no MediaProjection session. The virtual display IS the capture: it exists from here to
     * [stopMirror], and nothing reads the screen outside that.
     */
    private fun startMirror(surface: android.view.Surface?, width: Int, height: Int, client: android.os.IBinder?): Boolean {
        synchronized(mirrorLock) {
            releaseMirrorLocked()
            if (surface == null || !surface.isValid || width <= 0 || height <= 0 || client == null) return false
            val display = try {
                // Hidden, and static: `DisplayManager.createVirtualDisplay(name, w, h, displayIdToMirror, surface)`,
                // there since Android 14. A shell process is not held to the hidden-API list, but asking costs nothing.
                runCatching { org.lsposed.hiddenapibypass.HiddenApiBypass.addHiddenApiExemptions("") }
                android.hardware.display.DisplayManager::class.java.getMethod(
                    "createVirtualDisplay",
                    String::class.java, Int::class.javaPrimitiveType, Int::class.javaPrimitiveType,
                    Int::class.javaPrimitiveType, android.view.Surface::class.java,
                ).invoke(null, MIRROR_DISPLAY_NAME, width, height, MAIN_DISPLAY_ID, surface) as? android.hardware.display.VirtualDisplay
            } catch (e: Throwable) {
                Log.e(TAG, "mirror: no virtual display", (e as? java.lang.reflect.InvocationTargetException)?.targetException ?: e)
                null
            } ?: return false
            try {
                client.linkToDeath(mirrorDeath, 0)
            } catch (e: android.os.RemoteException) {
                display.release()
                return false
            }
            mirrorDisplay = display
            mirrorClient = client
            mirroring = true
            Log.i(TAG, "mirror: display $MAIN_DISPLAY_ID -> ${width}x$height (virtual display ${display.display?.displayId})")
        }
        syncRearTimeout()
        return true
    }

    private fun stopMirror(why: String) {
        synchronized(mirrorLock) {
            if (mirrorDisplay == null) return
            releaseMirrorLocked()
            Log.i(TAG, "mirror: stopped ($why)")
        }
        syncRearTimeout()
    }

    private fun releaseMirrorLocked() {
        mirroring = false
        runCatching { mirrorClient?.unlinkToDeath(mirrorDeath, 0) }
        mirrorClient = null
        runCatching { mirrorDisplay?.release() }.onFailure { Log.w(TAG, "mirror: release failed: $it") }
        mirrorDisplay = null
    }

    // -- the camera app's use of a camera ------------------------------------------------------

    private val cameraLock = Any()
    private var cameraListener: lamginx.reartama.ICameraListener? = null
    private var cameraOps: android.app.AppOpsManager? = null

    private val cameraListenerDeath = android.os.IBinder.DeathRecipient {
        synchronized(cameraLock) { cameraListener = null }
    }

    private val cameraOpActive = android.app.AppOpsManager.OnOpActiveChangedListener { _, _, packageName, active ->
        if (packageName == FocusDump.CAMERA_PACKAGE) tellCamera(active)
    }

    /**
     * The camera app's CAMERA app-op going active is the one sign of it that does not depend on
     * which camera it opened: HyperOS's camera opens vendor ids hidden from every other app's
     * CameraManager. Watching app-ops takes WATCH_APPOPS, which shell holds.
     */
    override fun watchCamera(listener: lamginx.reartama.ICameraListener?): Boolean {
        val ctx = context ?: return false
        val ops = ctx.getSystemService(android.app.AppOpsManager::class.java) ?: return false
        synchronized(cameraLock) {
            cameraListener?.let { runCatching { it.asBinder().unlinkToDeath(cameraListenerDeath, 0) } }
            cameraListener = listener?.takeIf { runCatching { it.asBinder().linkToDeath(cameraListenerDeath, 0) }.isSuccess }
            if (cameraOps == null) {
                try {
                    ops.startWatchingActive(arrayOf(android.app.AppOpsManager.OPSTR_CAMERA), { it.run() }, cameraOpActive)
                    cameraOps = ops
                } catch (e: Exception) {
                    Log.w(TAG, "cannot watch the camera app-op: $e")
                    return false
                }
            }
        }
        // A camera already in use when the app (re)connects would otherwise go unseen until it closes.
        val inUse = runCatching {
            val uid = ctx.packageManager.getPackageUid(FocusDump.CAMERA_PACKAGE, 0)
            ops.isOpActive(android.app.AppOpsManager.OPSTR_CAMERA, uid, FocusDump.CAMERA_PACKAGE)
        }.getOrDefault(false)
        Log.i(TAG, "watching the camera app (in use now: $inUse)")
        if (inUse) tellCamera(true)
        return true
    }

    private fun tellCamera(inUse: Boolean) {
        val l = synchronized(cameraLock) { cameraListener }
        Log.i(TAG, "camera app ${if (inUse) "using" else "done with"} a camera${if (l == null) ", nobody listening" else ""}")
        if (l == null) return
        try {
            l.cameraInUse(inUse)
        } catch (e: android.os.RemoteException) {
            synchronized(cameraLock) { if (cameraListener === l) cameraListener = null }
        }
    }

    private fun stopCameraWatch() {
        synchronized(cameraLock) {
            cameraOps?.let { ops -> runCatching { ops.stopWatchingActive(cameraOpActive) } }
            cameraOps = null
            cameraListener = null
        }
    }

    /** Whether the system camera app has the front display: what the viewfinder button follows. */
    override fun cameraOnFront(): Boolean = FocusDump.cameraAppFocused(exec(FOCUS_CMD), MAIN_DISPLAY_ID)

    /**
     * "Display over other apps", for the button over the camera: what the user would otherwise
     * switch on in Settings, set from shell.
     */
    override fun allowOverlay(): Boolean {
        exec("appops set $PKG SYSTEM_ALERT_WINDOW allow")
        val now = exec("appops get $PKG SYSTEM_ALERT_WINDOW")
        Log.i(TAG, "overlay permission: $now")
        return now.contains("allow")
    }

    /**
     * Whether the window is actually THERE — composited on the rear display, not merely
     * recorded as a task.
     *
     * This used to be `taskId() > 0`, and that is the hole the panel kept falling into:
     * observed on device with RearActivity's window reporting mDisplayId=1 while
     * SurfaceFlinger composited it on NEITHER display, and the rear showed MIUI's
     * SubScreenLauncher. The task existed the whole time, so the watchdog read ALIVE and never
     * respawned. Composition is the only signal on this device that answers "is the user
     * looking at it".
     *
     * Only a DEFINITE false counts as dead. `null` (composited nowhere) is ambiguous: it is
     * what a silently-dead window looks like, but ALSO what a blanked display looks like,
     * because SurfaceFlinger stops listing HWC layers for a display that is not being
     * composed. Treating unknown as dead made every screen-off a respawn through `am start`
     * on display 0 — the takeover this whole area exists to prevent. Ambiguity resolves to
     * "leave it alone".
     */
    override fun isAlive(): Boolean {
        if (taskId() <= 0) return false
        return when (panelWhere()) {
            // There, with its task: this service may not be the one that placed it (see [adoptPlaced]).
            Where.REAR, Where.NOWHERE -> { adoptPlaced(Panel.DISPLAY_ID, "isAlive"); true }
            // Behind the camera this window's own button opened: kept there on purpose. Read as
            // dead, the app's watchdog re-placed the window over the camera and closed it.
            Where.DISPLACED -> cameraInFront(Panel.DISPLAY_ID)
            Where.MAIN -> false
        }
    }

    /**
     * The window found on the rear by a service that did not put it there — the app was
     * reinstalled, or this process restarted, with the window left up. The app then only
     * update()s it (it reads alive), so place() never runs, [placedDisplayId] stays -1, and
     * with it the touch watch and the keep-alive. Measured on device after a reinstall. So
     * whatever finds the window placed adopts it here. Once only, and never a window hidden on
     * purpose ([hiddenOnPurpose]): its task lingers a moment after hide().
     */
    private fun adoptPlaced(displayId: Int, why: String) {
        if (displayId < 0 || placedDisplayId >= 0 || hiddenOnPurpose) return
        synchronized(placing) {
            if (placedDisplayId >= 0 || hiddenOnPurpose) return
            placedDisplayId = displayId
            Log.i(TAG, "the window is already on display $displayId ($why) — adopting it")
            startKeepAlive(displayId)
            // hide() sets the flag before it tears down, off this lock: one that came in since
            // the look above is undone here.
            if (hiddenOnPurpose) {
                placedDisplayId = -1
                keepAlive?.interrupt()
                keepAlive = null
                return
            }
        }
    }

    override fun hide() {
        // First: nothing may adopt the window back from here (adoptPlaced). The window's own
        // ACTION_FINISH is the app's to send (ShizukuBridge.hide).
        hiddenOnPurpose = true
        placedDisplayId = -1
        // A hidden window is one nobody wants back: the keep-alive would otherwise read the
        // empty rear as "taken" and re-place it within a tick.
        keepAlive?.interrupt()
        keepAlive = null
        setRearTimeout(STOCK_REAR_TIMEOUT_MS)
    }

    override fun setDozing(dozing: Boolean) {
        this.dozing = dozing
        if (keepAlive != null) syncRearTimeout()
        Log.i(TAG, if (dozing) "standing down — the window is asleep on purpose" else "resuming")
    }

    /**
     * Wake the rear, unless the other build's window is on top of [displayId]: then nothing,
     * and false. What the app lights on its own goes through this.
     */
    /**
     * Brings the window's task to the front of [displayId], over the camera's rear splash. Only
     * an existing task is raised (no payload is sent, so none is started from here), and the
     * other build's window is left where it is.
     *
     * A dark rear is lit FIRST, and the raise waits: the camera answers the rear lighting up
     * with a fresh splash on top (its SubScreenStateBroadcastReceiver, "start selfie display";
     * measured 2026-12-14: rear on 11:41:38.84, splash started 38.87), which buried a window
     * raised before it. Looked at once more afterwards, and raised again if it was buried anyway.
     */
    override fun raise(displayId: Int): Boolean {
        if (taskId() <= 0 || otherBuildOnTop(displayId)) return false
        if (rearLit(displayId) != true) {
            wake(displayId)
            Thread.sleep(RAISE_AFTER_WAKE_MS)
        }
        var ok = false
        for (attempt in 1..2) {
            val out = exec("am start --display $displayId -n $PKG/$ACTIVITY")
            ok = !out.contains("Error", ignoreCase = true) && !out.contains("Exception", ignoreCase = true)
            if (!ok) { Log.w(TAG, "raise refused: ${out.take(200)}"); return false }
            Thread.sleep(RAISE_SETTLE_MS)
            val top = FocusDump.focusedComponent(exec(FOCUS_CMD), displayId)
            if (top == null || top.startsWith("$PKG/")) break
            Log.i(TAG, "raise: $top came up over the window — raising again")
        }
        Log.i(TAG, "raised the window on display $displayId")
        return ok
    }

    override fun wakeOwn(displayId: Int): Boolean {
        if (otherBuildOnTop(displayId)) return false
        // Already lit: nothing to do, and the injected WAKEUP key would count as user activity,
        // restarting HyperOS's rear timeout on every notification so the rear never times out.
        if (rearLit(displayId) == true) return true
        wake(displayId)
        return true
    }

    private fun wake(displayId: Int) {
        // An explicit wake is somebody deciding the window should be lit, which ends the sleep
        // by definition. Not gated on `dozing`: that would make the notification that wakes a
        // dozing window the one thing that cannot.
        dozing = false
        // Required, for a placement that is to end lit. The activity may be created on display
        // 0, where the screen is already on, so FLAG_TURN_SCREEN_ON has nothing to act on;
        // without this the task is placed and focused but the rear stays state=OFF.
        exec("input -d $displayId keyevent KEYCODE_WAKEUP")
    }

    /**
     * Whether [displayId] is lit right now. Read before a placement, since afterwards nothing
     * can tell a rear that was lit from one the placement lit. Null when it cannot be read (no
     * Context — Shizuku before 13 — or no such display), which PlaceLight takes as dark.
     */
    private fun rearLit(displayId: Int): Boolean? = runCatching {
        context?.getSystemService(android.hardware.display.DisplayManager::class.java)
            ?.getDisplay(displayId)?.state?.let { it == android.view.Display.STATE_ON }
    }.getOrNull()

    /**
     * Place the window, and end with the rear lit only as [PlaceLight] says: when [light] was
     * asked for, or when it was lit already and the window is not letting it go. It used to end
     * with an unconditional wake, and every recovery lit the rear — measured as a rear lit in a
     * pocket after HyperOS restarted the app.
     */
    override fun place(payload: String, displayId: Int, light: Boolean) = synchronized(placing) {
        if (displayId < 0) return@synchronized
        // THE OTHER BUILD HAS THE REAR: a recovery does not take it. Release and dev can both be
        // installed, each with a shell of its own, and each re-placed itself over the other every
        // few seconds. Only a placement somebody asked for in THIS install takes it over.
        if (!light && otherBuildOnTop(displayId)) return@synchronized
        // FIRST, before anything is started or moved: once the start has gone through, a lit rear
        // and a rear it lit look the same.
        val lightIt = PlaceLight.wake(light, rearLit(displayId), dozing)
        hiddenOnPurpose = false
        lastPayload = payload
        setRearTimeout(PET_REAR_TIMEOUT_MS)
        startKeepAlive(displayId)
        // The cheap path — already placed, just push new numbers — must ALSO require that the
        // window is genuinely composited. Checking only "same display and the task exists" is
        // how a silently-dead window became unrecoverable: the task outlives composition, so
        // every later place() broadcast an update to a window nobody was drawing.
        if (placedDisplayId == displayId && taskId() > 0 && panelWhere() == Where.REAR) {
            // Already up: only a light request wakes it, and a recovery never does.
            if (lightIt) wake(displayId)
            return
        }
        // Straight onto the rear display first: the manifest's miui.rear.policy makes HyperOS
        // allow it, so the window never touches the front screen. HyperOS still aborts the
        // start while the keyguard is locked, for every app outside its own list — then no task
        // appears, and the old way is taken: start on the front screen, move the task across.
        exec("am start --display $displayId -n $PKG/$ACTIVITY --es state ${shellQuote(payload)}")
        var task = pollTaskId()
        // A start HyperOS aborts still leaves a task record for a moment, so one look is not
        // proof; the second, a beat later, is.
        if (task > 0 && panelWhere() == Where.REAR) {
            Thread.sleep(DIRECT_START_SETTLE_MS)
            task = taskId()
        }
        if (task > 0 && panelWhere() == Where.REAR) {
            Log.d(TAG, "task=$task started on display $displayId directly")
        } else {
            if (task <= 0) {
                Log.i(TAG, "start on display $displayId was refused (keyguard?) — starting on the front and moving")
                exec("am start -n $PKG/$ACTIVITY --es state ${shellQuote(payload)}")
                task = pollTaskId()
                if (task <= 0) { Log.e(TAG, "RearActivity task never appeared"); return@synchronized }
            }
            val moved = moveToDisplay(task, displayId)
            Log.d(TAG, "move task=$task -> display=$displayId : $moved")
        }
        // A command that did not complain proves only that it was accepted. Composition is the
        // check that has never lied; a failed move is corrected by moving again, never by
        // tearing the window down — ensureOnRear() runs every keep-alive tick and will move it
        // later, whereas a finished activity has to be relaunched through display 0.
        if (panelWhere() == Where.MAIN) {
            Log.w(TAG, "compositing on the MAIN display — re-issuing the move")
            moveToDisplay(task, displayId)
            if (lightIt) wake(displayId)
        }
        placedDisplayId = displayId
        if (lightIt) wake(displayId) else Log.i(TAG, "placed on display $displayId — the rear left dark, as it was")
    }

    /** The front-screen text box, started on display 0 from shell uid so the background-start rules do not stop it. */
    override fun openTextEntry(): Boolean {
        val out = exec("am start --display 0 -n $PKG/$TEXT_ENTRY_ACTIVITY")
        val ok = !out.contains("Error", ignoreCase = true) && !out.contains("Exception", ignoreCase = true)
        if (!ok) Log.w(TAG, "text entry launch refused: ${out.take(200)}")
        return ok
    }

    /**
     * A camera has the rear's focus now — the one the window opened, or the user's: in front of
     * the window on purpose.
     * Includes the gallery the camera opens by itself for the picture just taken (measured
     * 2026-11-16), and the rear half of a camera opened on the front ([FocusDump.cameraHoldsRear]).
     */
    private fun cameraInFront(displayId: Int): Boolean =
        FocusDump.cameraHoldsRear(exec(FOCUS_CMD), displayId, MAIN_DISPLAY_ID)

    // -- recovery --------------------------------------------------------------------------

    /**
     * Pulls a stranded window back onto the rear display. Separate from place() because the
     * strand does not only happen at placement time: locking the device makes the system hoist
     * this activity onto the primary display over the keyguard — it holds FLAG_SHOW_WHEN_LOCKED,
     * so that is the system doing exactly what it was asked — and no placement is in flight.
     *
     * Deliberately does nothing unless the window is definitely on the MAIN display. An unknown
     * answer (asleep, layer not drawn, unparseable dump) must not move a task: this runs every
     * watchdog tick, and a check that acts on uncertainty would shove a correctly-placed window
     * around the display topology. DISPLACED is not this function's problem either: the task is
     * already on the rear, merely behind something, and moving a task to the display it is on
     * does not raise it. That needs a full placement — see the keep-alive.
     */
    override fun ensureOnRear(displayId: Int): Boolean = synchronized(placing) {
        if (displayId < 0) return@synchronized false
        val where = panelWhere()
        if (where != Where.MAIN) {
            strandStrikes = 0
            if (where == Where.REAR) adoptPlaced(displayId, "ensureOnRear")
            return false
        }
        val task = taskId()
        if (task <= 0) return false
        strandStrikes++
        Log.w(TAG, "task $task compositing on the MAIN display (strike $strandStrikes) — moving it back")
        // A recovery like any other (see [place]): the lock is what hoists the window onto the
        // front, and the rear went dark with that lock — moved back, it stays dark.
        val lightIt = PlaceLight.wake(false, rearLit(displayId), dozing)
        moveToDisplay(task, displayId)
        if (lightIt) wake(displayId)
        adoptPlaced(displayId, "ensureOnRear")

        // Last resort. If repeated moves will not get it off the main display, the window is
        // sitting on top of whatever the user is doing, and no amount of patience improves
        // that. Tearing it down is the lesser harm — the app re-places it afterwards.
        if (strandStrikes >= MAX_STRAND_STRIKES) {
            Log.e(TAG, "still on the main display after $strandStrikes moves — finishing")
            strandStrikes = 0
            hide()
        }
        return true
    }

    /**
     * Whether SurfaceFlinger is actually COMPOSITING RearActivity on the rear panel — see
     * [SurfaceDump] for why composition is the signal, and what each answer means.
     */
    private fun panelWhere(): Where {
        val rear = rearPhysicalId()
        return SurfaceDump.where(exec("dumpsys SurfaceFlinger"), PKG) { id ->
            if (rear != null) id == rear else id.endsWith(REAR_PHYSICAL_ID_SUFFIX)
        }
    }

    /** The rear display's physical id, once read. It belongs to the panel, so it never changes. */
    @Volatile private var knownRearId: String? = null
    private var warnedNoRearId = false

    /**
     * The physical id SurfaceFlinger knows the rear display by, read from the system. It was a
     * constant — the tail of the 17 Pro's rear panel id — and on a Pro Max, whose rear display
     * is another panel, nothing matched it: the window on the back read as on the MAIN display,
     * every tick tried to move it to the display it was already on, the system refused, and
     * three refusals finished it as stranded. Null when `dumpsys display` does not say, and then
     * [panelWhere] falls back to the 17 Pro's suffix. Asked again next time rather than
     * remembered as missing: a dump that came back empty once is not a phone without one.
     */
    private fun rearPhysicalId(): String? {
        knownRearId?.let { return it }
        val dump = exec("dumpsys display | grep -E 'mDisplayId=|mPrimaryDisplayDevice='")
        val id = DisplayDump.physicalId(dump, Panel.DISPLAY_ID)
        if (id != null) {
            Log.i(TAG, "rear display ${Panel.DISPLAY_ID} is physical display $id")
            knownRearId = id
        } else if (!warnedNoRearId) {
            warnedNoRearId = true
            Log.w(TAG, "no physical id for display ${Panel.DISPLAY_ID} in dumpsys display — matching the 17 Pro's")
        }
        return id
    }

    private fun pollTaskId(): Int {
        repeat(20) {
            val id = taskId()
            if (id > 0) return id
            Thread.sleep(50)
        }
        return -1
    }

    private fun taskId(): Int = StackList.parseTaskId(exec("am stack list"), PKG, OwnPanel.ACTIVITY)

    /**
     * The other build's window (release vs dev, see [OwnPanel]) is on top of [displayId]: the
     * rear is that install's. Logged on the change only — a recovery asks every tick.
     */
    private fun otherBuildOnTop(displayId: Int): Boolean {
        val other = StackList.otherBuildOnTop(exec("am stack list"), PKG, displayId)
        if (other != otherBuildSeen) {
            otherBuildSeen = other
            Log.i(TAG, if (other) "the other build's window has display $displayId — standing down until asked"
                else "the other build's window no longer has display $displayId")
        }
        return other
    }
    @Volatile private var otherBuildSeen = false

    /** Single-quote for `sh -c`, escaping embedded single quotes. */
    private fun shellQuote(s: String): String = "'" + s.replace("'", "'\\''") + "'"

    // -- settings and reports --------------------------------------------------------------

    override fun rearBrightness(): Int =
        exec("settings get system sub_display_screen_brightness").trim().toIntOrNull() ?: -1

    override fun setRearBrightness(value: Int) {
        val v = value.coerceIn(1, 255)
        // Manual first, or an automatic mode would take the value straight back.
        exec("[ \"$(settings get secure sub_display_screen_brightness_mode)\" = 0 ] || settings put secure sub_display_screen_brightness_mode 0; settings put system sub_display_screen_brightness $v")
    }

    override fun setRearBrightnessAuto(auto: Boolean) {
        exec("settings put secure sub_display_screen_brightness_mode ${if (auto) 1 else 0}")
    }

    /**
     * HyperOS's own rear timeout (PowerManagerServiceImpl reads it for the rear's power group):
     * bright, then DIM for the last 30% of it (at most 18 s, AOSP's dim rule), then the rear
     * dozes. The pet's while it is placed; HyperOS's stock ten seconds again once hidden.
     * Game mode rewrites it (30 s / 10 s), so it is put back on every keep-alive tick.
     */
    /**
     * The placed window's timeout: the pet's, or the short one while it is asleep on purpose
     * (the Settings menu's sleep), so the display it dimmed goes off by itself soon after.
     */
    private fun syncRearTimeout() {
        if (hiddenOnPurpose) return
        setRearTimeout(
            when {
                // The window holds keep-screen-on while it mirrors; this is for a HyperOS that does not honour it on the rear.
                mirroring -> MIRROR_REAR_TIMEOUT_MS
                dozing -> SLEEP_REAR_TIMEOUT_MS
                else -> PET_REAR_TIMEOUT_MS
            },
        )
    }

    private fun setRearTimeout(ms: Int) {
        val cur = exec("settings get system $REAR_TIMEOUT_KEY").trim().toIntOrNull()
        if (cur == ms) return
        exec("settings put system $REAR_TIMEOUT_KEY $ms")
        Log.i(TAG, "rear timeout $cur -> $ms ms")
    }

    override fun removeXiaomiRearApp(): Boolean {
        val out = exec("pm uninstall -k --user 0 ${Panel.XIAOMI_REAR_APP}")
        Log.i(TAG, "remove ${Panel.XIAOMI_REAR_APP}: $out")
        if (out.contains("Success")) return true
        // HyperOS 4 (Android 17) refuses that from shell: "only root can delete system app for a
        // particular user", and `pm disable-user` is refused too ("Cannot disable system
        // packages"). Suspending is still allowed, and a suspended rear-screen app cannot bring
        // its launcher up — measured: the lit rear then shows nothing of Xiaomi's but its two
        // invisible gesture strips. Its launcher may already be up, and suspension does not take
        // down what is running, so it is stopped as well. restoreXiaomiRearApp() lifts it.
        val suspended = exec("pm suspend --user 0 ${Panel.XIAOMI_REAR_APP}")
        Log.i(TAG, "suspend ${Panel.XIAOMI_REAR_APP}: $suspended")
        if (!suspended.contains("suspended state: true")) return false
        exec("am force-stop ${Panel.XIAOMI_REAR_APP}")
        return true
    }

    override fun restoreXiaomiRearApp(): Boolean {
        val out = exec("pm install-existing --user 0 ${Panel.XIAOMI_REAR_APP}")
        Log.i(TAG, "restore ${Panel.XIAOMI_REAR_APP}: $out")
        // Installed is not the same as allowed to run. A phone that kept this app out of the way
        // by SUSPENDING it gets it back still suspended — present, dead, and looking exactly like
        // a failed restore (seen: suspendingPackage=com.android.shell survived the uninstall, the
        // reinstall and a reboot). Shell suspended it, so shell may lift it.
        val lifted = exec("pm unsuspend --user 0 ${Panel.XIAOMI_REAR_APP}")
        Log.i(TAG, "unsuspend ${Panel.XIAOMI_REAR_APP}: $lifted")
        return out.contains("installed for user", ignoreCase = true) || out.contains("Success")
    }

    // -- the keep-alive --------------------------------------------------------------------

    /**
     * Rebuild the window, at most once per [REPLACE_COOLDOWN_MS]. The cooldown is insurance
     * against a fight rather than a normal-path delay: a single takeover is recovered on the
     * very next tick, but if the system is REPEATEDLY bringing its own rear-screen launcher
     * forward, replacing every tick would put the window and HyperOS in a visible tug of war.
     * Deliberately not a strike counter that gives up: the window is meant to be there.
     */
    private fun replace(displayId: Int, why: String) {
        // A keep-alive interrupted by hide() mid-tick must not re-place the hidden window.
        if (Thread.currentThread().isInterrupted || hiddenOnPurpose) return
        val now = android.os.SystemClock.elapsedRealtime()
        if (now - lastReplaceAt < REPLACE_COOLDOWN_MS) return
        lastReplaceAt = now
        Log.w(TAG, "keep-alive: $why — re-placing")
        place(lastPayload, displayId, false)
    }

    /**
     * Keeps the window placed from INSIDE the Shizuku service, on its own thread. The app's own
     * watchdog lives in the app process and dies with it (`adb install`, a low-memory kill,
     * MIUI's background management all leave the window dead with nothing left running to
     * notice — observed exactly that on device). This thread lives in the user-service process at
     * shell uid, which Shizuku manages independently of the app's lifecycle.
     *
     * Only a definite "not composited on the rear" triggers a re-place, so an unparseable dump or
     * a momentary gap does not restart a healthy window.
     */
    private fun startKeepAlive(displayId: Int) {
        if (keepAlive?.isAlive == true) return
        keepAlive = guarded {
            while (!Thread.currentThread().isInterrupted) {
                try {
                    Thread.sleep(KEEPALIVE_MS)
                    syncRearTimeout()
                    // NOTHING TO RECOVER ON A DISPLAY THAT IS OFF ON PURPOSE. Every reading
                    // below is about where the window is composited, and a dark display
                    // composites nothing of ours and often something of MIUI's — which reads as
                    // "taken" and gets the window re-placed, and re-placing wakes it. The window
                    // woke itself ten seconds after every deliberate sleep before this.
                    if (dozing) continue
                    // The same for a rear HyperOS's own timeout put to sleep: nothing of ours is
                    // composited on it, and its always-on display reads as "taken".
                    if (rearLit(displayId) == false) continue
                    // ONE reading per tick: each call is a full `dumpsys SurfaceFlinger`.
                    when (panelWhere()) {
                        // Definitely on the main display: a move is enough, and cheap and
                        // invisible. Never relaunch for this.
                        Where.MAIN -> ensureOnRear(displayId)

                        // Alive, and behind whatever has taken the rear display. A move cannot
                        // fix this — the task is already on the right display, merely not on
                        // top — so it needs the full placement. This is the case that had no
                        // branch: HyperOS puts its own rear-screen launcher up and our window
                        // goes on existing behind it, every check reporting health.
                        // THE CAMERA THE WINDOW OPENED IS NOT A STRANGER: re-placing the window
                        // over it closed it ("it dismisses itself after 5-10 seconds", the
                        // owner, 2026-11-16; measured: opened 02:41:21.307, re-placed 21.942).
                        // Anything else in front is what this branch is for.
                        Where.DISPLACED -> if (!cameraInFront(displayId)) replace(displayId, "rear display taken")

                        // Composited nowhere AND no task: genuinely gone, relaunch. The task
                        // check is what makes this safe — "composited nowhere" on its own is
                        // also what a blanked display reports, and relaunching on that turned
                        // every screen-off into an `am start` on display 0.
                        Where.NOWHERE -> if (taskId() <= 0) replace(displayId, "no window and no task")

                        Where.REAR -> adoptPlaced(displayId, "keep-alive")
                    }
                } catch (e: InterruptedException) {
                    return@guarded
                } catch (e: Throwable) {
                    // Any of it, an Error too: a keep-alive that dies leaves the rear unwatched.
                    Log.e(TAG, "keep-alive tick failed", e)
                }
            }
        }.apply { isDaemon = true; name = "rear-keepalive"; start() }
    }

    /**
     * Moves [task] onto [displayId], and reports whether the command itself complained.
     *
     * `am display move-stack`, NOT `service call activity_task <n>`. This app used to issue
     * binder transaction 50 directly, on the basis that 50 was moveRootTaskToDisplay. Transaction
     * numbers are positions in the AIDL, not an ABI, and Android 16 shifted this one; `service
     * call` does no type checking, so the call still returned a success parcel while doing
     * nothing at all, and every downstream check reported a window that was simply never placed.
     * The named command has existed since Android 8, is resolved by name, and prints a stack
     * trace when it is unhappy.
     */
    private fun moveToDisplay(task: Int, displayId: Int): Boolean {
        val out = exec("am display move-stack $task $displayId")
        val failed = out.contains("Exception", ignoreCase = true) || out.contains("Error", ignoreCase = true)
        if (failed) Log.e(TAG, "move task=$task -> display=$displayId refused: $out")
        return !failed
    }

    /** Runs via `sh -c` so PATH resolves am/input in the forked process. */
    private fun exec(cmd: String): String = try {
        val p = ProcessBuilder("sh", "-c", cmd).redirectErrorStream(true).start()
        val out = BufferedReader(InputStreamReader(p.inputStream)).use { it.readText() }
        p.waitFor()
        out.trim()
    } catch (e: InterruptedException) {
        // Kept, so the keep-alive's next sleep sees it and the thread ends as asked.
        Thread.currentThread().interrupt(); ""
    } catch (e: Exception) {
        Log.e(TAG, "exec failed: $cmd", e); ""
    }

    private companion object {
        const val TAG = "ReartamaRear"

        /** After a direct start on the rear display, before believing it took. */
        const val DIRECT_START_SETTLE_MS = 1_200L

        /**
         * Tail of the 17 Pro's rear panel physical display id (local:4630946949513469332). Only
         * the fallback, for when [rearPhysicalId] cannot read the real one.
         */
        const val REAR_PHYSICAL_ID_SUFFIX = "332"

        /**
         * How often the window's presence is checked. A tick is one `dumpsys SurfaceFlinger` —
         * measured at 40 ms — so at six seconds this costs under one per cent of one core; the
         * number is a trade against how long a failure is visible, not against battery.
         */
        const val KEEPALIVE_MS = 6_000L

        /** A rear lit for a raise, to the camera's splash being up on it: 0.4 s measured, with room. */
        const val RAISE_AFTER_WAKE_MS = 1_200L

        /** A raise, to the focus on the rear saying what is on top. */
        const val RAISE_SETTLE_MS = 600L
        const val REAR_TIMEOUT_KEY = "subscreen_display_time"
        /** The pet's rear timeout: five minutes, the last 18 s of it dim. */
        const val PET_REAR_TIMEOUT_MS = 5 * 60_000
        /** While the window is asleep on purpose: off 18 s after the last touch. */
        const val SLEEP_REAR_TIMEOUT_MS = 18_000
        /** While a mirror shows: a day, which is to say awake until the mirror ends. */
        const val MIRROR_REAR_TIMEOUT_MS = 24 * 60 * 60_000
        const val MIRROR_DISPLAY_NAME = "reartama-mirror"
        /** HyperOS's own default (PowerManagerServiceImpl.DEFAULT_SCREEN_OFF_TIMEOUT_REAR_DISPLAY). */
        const val STOCK_REAR_TIMEOUT_MS = 10_000

        /** The shortest gap between two full rebuilds. See [replace]. */
        const val REPLACE_COOLDOWN_MS = 15_000L

        /** Corrective moves to try before evicting a window stuck on the main display. */
        const val MAX_STRAND_STRIKES = 3

        /** The front screen. */
        const val MAIN_DISPLAY_ID = 0

        /** A cheap targeted read: `dumpsys window` in full is megabytes. */
        const val FOCUS_CMD = "dumpsys window displays | grep -E 'mDisplayId=|mFocusedApp='"

        /**
         * This build's own app id. A debug build is lamginx.reartama.dev, installed beside the
         * release, and with the release's id written here a debug build started, fed and finished
         * the RELEASE app's window instead of its own.
         */
        const val PKG = BuildConfig.APPLICATION_ID

        /** In full: `.rear.RearActivity` resolves against PKG, which is not the namespace on a debug build. */
        const val ACTIVITY = "lamginx.reartama.rear.RearActivity"

        /** The front-screen text box, in full for the same reason as [ACTIVITY]. */
        const val TEXT_ENTRY_ACTIVITY = "lamginx.reartama.ui.TextEntryActivity"
    }
}
