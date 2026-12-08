package lamginx.reartama.rear

import android.content.Context
import android.util.Log
import lamginx.reartama.BuildConfig
import lamginx.reartama.IRearEvents
import lamginx.reartama.IRearService
import lamginx.reartama.Panel
import lamginx.reartama.rear.SurfaceDump.Where
import java.io.BufferedReader
import java.io.InputStreamReader
import kotlin.system.exitProcess

/**
 * Runs inside Shizuku's shell-privileged process (uid 2000) and keeps the pet's window on the
 * rear display. Ported from Magic Rear's RearUserService, cut to placement, recovery, the
 * camera and the two rear settings; its comments keep the device findings the logic rests on.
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

    @Volatile private var events: IRearEvents? = null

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
        stopTouchWatch()
        stopCameraWatch()
        exitProcess(0)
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
        syncTouchWatch()
    }

    override fun hide() {
        // First: nothing may adopt the window back from here (adoptPlaced). The window's own
        // ACTION_FINISH is the app's to send (ShizukuBridge.hide).
        hiddenOnPurpose = true
        placedDisplayId = -1
        syncTouchWatch()
        // A hidden window is one nobody wants back: the keep-alive would otherwise read the
        // empty rear as "taken" and re-place it within a tick.
        keepAlive?.interrupt()
        keepAlive = null
    }

    /**
     * Oneway (IRearService): the app calls it from its main thread, and this may run an exec
     * that would take that thread with it.
     */
    override fun update(payload: String) {
        // Kept like place()'s, so a later re-place does not bring back an older payload.
        lastPayload = payload
        // Only update()d, a window this service did not place would never be recorded
        // ([adoptPlaced]). One `am stack list`, and only until it is.
        if (placedDisplayId < 0) {
            val list = exec("am stack list")
            val task = StackList.parseTaskId(list, PKG, OwnPanel.ACTIVITY)
            if (task > 0 && StackList.displayOf(list, task) == Panel.DISPLAY_ID) adoptPlaced(Panel.DISPLAY_ID, "update")
        }
    }

    override fun setDozing(dozing: Boolean) {
        this.dozing = dozing
        syncTouchWatch()
        Log.i(TAG, if (dozing) "standing down — the window is asleep on purpose" else "resuming")
    }

    /**
     * Wake the rear, unless the other build's window is on top of [displayId]: then nothing,
     * and false. What the app lights on its own goes through this.
     */
    override fun wakeOwn(displayId: Int): Boolean {
        if (otherBuildOnTop(displayId)) return false
        wake(displayId)
        return true
    }

    private fun wake(displayId: Int) {
        // An explicit wake is somebody deciding the window should be lit, which ends the sleep
        // by definition. Not gated on `dozing`: that would make the notification that wakes a
        // dozing window the one thing that cannot.
        dozing = false
        syncTouchWatch()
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
        startKeepAlive(displayId)
        // The cheap path — already placed, just push new numbers — must ALSO require that the
        // window is genuinely composited. Checking only "same display and the task exists" is
        // how a silently-dead window became unrecoverable: the task outlives composition, so
        // every later place() broadcast an update to a window nobody was drawing.
        if (placedDisplayId == displayId && taskId() > 0 && panelWhere() == Where.REAR) {
            // A status update is not a reason to wake a display somebody deliberately let go.
            update(payload)
            if (lightIt) wake(displayId)
            syncTouchWatch()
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
        syncTouchWatch()
    }

    // -- camera ----------------------------------------------------------------------------

    /**
     * Launch the system camera onto the rear display.
     *
     * The component and flags are MIUI's own, read off a live trace of opening the rear camera
     * by hand: com.xiaomi.subscreencenter starts com.android.camera/.Camera with these flags and
     * no extras, and the camera then brings up its own companion UI on the front by itself.
     * Launching straight at the rear works for the camera where it does not for this app's own
     * window, because the restriction is on the caller, not the display; from shell uid it is
     * simply allowed. The window is not dismissed first: the camera stacks on top of it, and
     * closing the camera reveals it again (measured, not assumed).
     *
     * A NAMED action rather than "run this component": this runs at shell uid, and one camera
     * is a feature where an arbitrary component is a lever.
     */
    override fun openCamera(displayId: Int): Boolean {
        if (displayId < 0) return false
        val out = exec("am start --display $displayId -f $CAMERA_FLAGS -n $CAMERA_COMPONENT")
        val ok = !out.contains("Error", ignoreCase = true)
        if (!ok) Log.w(TAG, "camera launch refused: ${out.take(200)}")
        if (ok) {
            cameraLaunched = true
            cameraWasOnTop = false
            cameraLaunchedAt = android.os.SystemClock.elapsedRealtime()
            // NO TAP BY THE LENSES (the owner, 2026-11-16): a swipe in from the right edge or a
            // pull from the bottom closes it. Its fingers are read even with the window asleep
            // under it ([touchWanted]).
            syncTouchWatch()
        }
        return ok
    }

    /**
     * The camera we started, and whether we have yet seen it in front of the window.
     *
     * NOTHING EVER CLOSED IT. The camera was left on the rear: dismissing it takes its UI away
     * and hands the display back, but the process stays resident with its task still stacked
     * under the window. The pair of flags is what makes closing it safe: the window on top is
     * not on its own evidence the camera is finished with, since it is on top for the whole
     * time before the camera has come up too. Only a window on top AFTER the camera was seen in
     * front of it means the user has closed it.
     */
    @Volatile private var cameraLaunched = false
    @Volatile private var cameraWasOnTop = false

    /**
     * When [cameraLaunched] was set (elapsedRealtime ms: the camera's clocks run on through deep
     * sleep, which uptime does not): a launch never seen in front is forgotten after
     * [CAMERA_UNSEEN_MS].
     */
    @Volatile private var cameraLaunchedAt = 0L

    /** The camera we opened has the rear's focus now: in front of the window because we put it there. */
    private fun cameraInFront(displayId: Int): Boolean =
        cameraLaunched && FocusDump.focusedPackage(exec(FOCUS_CMD), displayId) in CAMERA_FRONTS

    /**
     * What is in front of the window because the camera is: the camera, and the gallery it opens
     * by itself for the picture just taken (measured 2026-11-16: ExternalPhotoPageActivity
     * started by the camera three seconds after it opened, and the keep-alive re-placed the
     * window over it).
     */
    private val CAMERA_FRONTS = setOf(CAMERA_PACKAGE, "com.miui.gallery")

    /** The camera is (as far as we know) the rear's top app, bounded in time so a close nobody saw cannot hold forever. */
    private fun cameraUp() = cameraLaunched &&
        android.os.SystemClock.elapsedRealtime() - cameraLaunchedAt < CAMERA_WATCH_MS

    /** Seen in front: the window is covered, said once. */
    private fun markCameraSeen() {
        if (!cameraLaunched || cameraWasOnTop) return
        cameraWasOnTop = true
        runCatching { events?.onPanelCovered(true) }
    }

    /**
     * The window in front, and the camera we launched never seen ahead of it for
     * [CAMERA_UNSEEN_MS]: opened and closed between two ticks, or closed by its own Back.
     *
     * NOT SEEN IS NOT GONE. Opened and Backed out of inside one tick (1.3 s, seen 2026-10-30:
     * Xiaomi's edge Back, which the camera answers by moving its own task back) left both its
     * tasks alive — the front-screen half waiting on the front the next time the phone was
     * turned over. So a camera with tasks still stacked is closed as a seen one is
     * ([closeCamera]); with none, there is nothing to do.
     */
    private fun forgetUnseenCamera() {
        if (!cameraLaunched || cameraWasOnTop) return
        if (android.os.SystemClock.elapsedRealtime() - cameraLaunchedAt < CAMERA_UNSEEN_MS) return
        if (StackList.taskIdsOf(exec("am stack list"), CAMERA_PACKAGE).isNotEmpty()) {
            Log.i(TAG, "camera: never seen in front, but its tasks are still there — closing it")
            closeCamera()
            return
        }
        Log.i(TAG, "camera: launched but never seen in front, and the window is — forgotten")
        cameraLaunched = false
        syncTouchWatch()
        runCatching { events?.onCameraClosed() }
    }

    /**
     * The camera was closed on the rear: both its halves go, then its process.
     *
     * THE FRONT HALF STAYED. The camera opened on the rear brings up a companion on the front
     * (MainScreenSelfieActivity, a task of its own), and closing the camera on the rear does not
     * always take it along: measured on OS4.0.5.0, when the camera leaves the rear by moving its
     * own task back rather than through our Back, the companion stays focused on the front, and
     * that kept the process foreground, so the `am kill` below declined and the camera was
     * waiting on the front the next time the phone was turned over. Its tasks are removed first
     * — the same as swiping them away in recents, which ends a recording the way Home does —
     * and with no task left nothing is foreground any more.
     *
     * `am kill` rather than `am force-stop` after that: kill declines to touch a process the
     * system considers foreground, so a recording still being written out keeps its process.
     * Getting this wrong costs somebody their video; too gently costs one resident process.
     */
    private fun closeCamera() {
        cameraLaunched = false
        cameraWasOnTop = false
        val tasks = StackList.taskIdsOf(exec("am stack list"), CAMERA_PACKAGE)
        Log.i(TAG, "camera dismissed and the window is back — removing its tasks $tasks and releasing it")
        for (task in tasks) exec("am stack remove $task")
        exec("am kill $CAMERA_PACKAGE")
        syncTouchWatch()
        runCatching { events?.onPanelCovered(false) }
        runCatching { events?.onCameraClosed() }
    }

    private val cameraWorker by lazy {
        java.util.concurrent.Executors.newSingleThreadExecutor { r ->
            Thread({
                try { r.run() } catch (e: Throwable) { Log.e(TAG, "a shell worker (camera) failed", e) }
            }, "rear-camera").apply { isDaemon = true }
        }
    }

    private fun stopCameraWatch() {
        runCatching { cameraWorker.shutdownNow() }
    }

    /**
     * The camera we opened closed from the rear by a pull or a swipe: Back to it, and its task
     * gone if Back is not enough ([sendCameraBack]). Off the touch reader.
     */
    private fun closeCameraFromBack(why: String) {
        Log.i(TAG, "camera close: $why")
        runCatching { cameraWorker.execute { sendCameraBack(rearDisplay()) } }
    }

    /**
     * Back to the camera if it has the rear's focus. False when the watch is over — the window
     * has the focus again, so the camera is gone. Anything else in focus, a system warning say,
     * gets no Back and the watch goes on.
     */
    private fun sendCameraBack(displayId: Int): Boolean {
        val before = exec(FOCUS_CMD)
        val focused = FocusDump.focusedPackage(before, displayId)
        // The camera this Back is for: its task, and which opening of it this is.
        val backTask = FocusDump.focusedTask(before, displayId)
        val backLaunch = cameraLaunchedAt
        if (focused != CAMERA_PACKAGE) {
            val over = focused == PKG
            Log.i(TAG, "camera close: display $displayId has $focused in focus, not the camera — no Back" +
                if (over) "; the window is back, the watch ends" else "; still watching")
            // The camera is over: released if it was seen up, else only forgotten.
            if (over) { if (cameraWasOnTop) closeCamera() else { cameraLaunched = false; syncTouchWatch() } }
            return !over
        }
        Log.i(TAG, "camera close: Back to display $displayId")
        exec("input -d $displayId keyevent KEYCODE_BACK")
        // Seen in front, so the window coming back next releases its process.
        if (cameraLaunched) markCameraSeen()
        // AND IF BACK WAS NOT ENOUGH, THE TASK GOES. The camera decides what Back does: its
        // pocket warning takes it, so does a recording it stops first. If it still has the
        // display a moment later its task is removed — the same as swiping it away in recents:
        // the activity is paused, stopped and destroyed, a recording finishes the way it does
        // when Home is pressed, and the front-screen half goes with it.
        guarded {
            try { Thread.sleep(BACK_SETTLE_MS) } catch (_: InterruptedException) { return@guarded }
            val dump = exec(FOCUS_CMD)
            if (FocusDump.focusedPackage(dump, displayId) != CAMERA_PACKAGE) return@guarded
            val task = FocusDump.focusedTask(dump, displayId) ?: return@guarded
            // ONLY THE CAMERA THE BACK WAS SENT TO. Closed and opened again inside this wait, the
            // camera in focus is the NEW one, and it was removed a fraction of a second after it
            // opened (the owner, 2026-11-16: "it dismisses itself after half a second").
            if (task != backTask || cameraLaunchedAt != backLaunch) {
                Log.i(TAG, "camera close: the camera in focus is not the one Back was sent to (opened again) — left alone")
                return@guarded
            }
            Log.i(TAG, "camera close: still up after Back — removing its task $task")
            exec("am stack remove $task")
        }.apply { isDaemon = true; name = "camera-close-settle"; start() }
        return true
    }

    // -- the rear touchscreen --------------------------------------------------------------

    private val touchWatch = java.util.concurrent.atomic.AtomicReference<Process?>(null)
    private val touchLock = Any()
    @Volatile private var rearTouch: Triple<String, Int, Int>? = null

    /** No rear touchscreen found: not asked again before this uptime. */
    @Volatile private var rearTouchRetryAt = 0L
    private var warnedNoRearTouch = false

    /** When the rear touchscreen last reported anything (elapsedRealtime); 0 before the first. */
    @Volatile private var lastRearTouchAt = 0L

    override fun msSinceRearTouch(): Long =
        lastRearTouchAt.let { if (it == 0L) -1L else android.os.SystemClock.elapsedRealtime() - it }

    private fun touchWanted() = placedDisplayId >= 0 && (!dozing || cameraUp())

    /** The watch running if and only if [touchWanted]. Any thread. */
    private fun syncTouchWatch() = synchronized(touchLock) {
        val running = touchWatch.get()?.isAlive == true
        when {
            touchWanted() && !running -> startTouchWatch()
            !touchWanted() && running -> stopTouchWatch()
        }
    }

    /** Under [touchLock]. */
    private fun startTouchWatch() {
        stopTouchWatch()
        val device = rearTouch ?: run {
            if (android.os.SystemClock.uptimeMillis() < rearTouchRetryAt) return
            RearTouchDevice.find(exec("getevent -pl")).also { d ->
                if (d != null) rearTouch = d
                else {
                    rearTouchRetryAt = android.os.SystemClock.uptimeMillis() + TOUCH_RETRY_MS
                    if (!warnedNoRearTouch) {
                        warnedNoRearTouch = true
                        Log.w(TAG, "no rear touchscreen in getevent — the camera closes from the front only")
                    }
                }
            }
        } ?: return
        val (path, maxX, maxY) = device
        val proc = try {
            ProcessBuilder("sh", "-c", "exec getevent $path").redirectErrorStream(true).start()
        } catch (e: Exception) { Log.w(TAG, "getevent failed: ${e.message}"); return }
        touchWatch.set(proc)
        // Its pull band starts where this rear's lenses end, in panel units.
        val gestures = CameraGestures(geometry.cutoutUnits)
        guarded {
            val touches = RearTouches(maxX, maxY)
            val startedAt = android.os.SystemClock.uptimeMillis()
            var seen = 0
            try {
                proc.inputStream.bufferedReader().useLines { lines ->
                    for (line in lines) {
                        val now = android.os.SystemClock.uptimeMillis()
                        for (e in touches.feed(line, now)) {
                            seen++
                            lastRearTouchAt = android.os.SystemClock.elapsedRealtime()
                            if (!cameraUp()) continue
                            when (gestures.feed(e)) {
                                CameraGestures.Close.PULL -> closeCameraFromBack("a pull from the bottom")
                                CameraGestures.Close.BACK -> closeCameraFromBack("a swipe in from the edge")
                                CameraGestures.Close.NONE -> Unit
                            }
                        }
                    }
                }
            } catch (_: java.io.IOException) {
                // The stream closing under us is how stopTouchWatch() ends this.
            } catch (e: Throwable) {
                Log.w(TAG, "touch watch stopped", e)
            } finally {
                runCatching { proc.destroy() }
                val lived = android.os.SystemClock.uptimeMillis() - startedAt
                // A watch that ended at once, or read nothing, may have had a stale device path
                // (input devices renumber): the next start asks getevent again.
                if (lived < TOUCH_SHORT_LIFE_MS || seen == 0) rearTouch = null
                // Not respawned at once after a quick death, so a getevent that cannot run is not
                // restarted in a loop: the keep-alive tick does it.
                if (touchWatch.compareAndSet(proc, null)) {
                    Log.w(TAG, "the touch watch died after $lived ms, $seen events")
                    if (lived >= TOUCH_SHORT_LIFE_MS) syncTouchWatch()
                }
            }
        }.apply { isDaemon = true; name = "rear-touches"; start() }
    }

    private fun stopTouchWatch() {
        val proc = touchWatch.getAndSet(null) ?: return
        runCatching { proc.destroy() }
    }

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

    /**
     * The rear display as it really is (RearGeometry). Read the first time anything needs it and
     * kept: display 1 as the window manager has it first, `dumpsys display`'s device line for
     * what that does not say and for the density, the 17 Pro's for the rest. Kept only once a
     * source has said its size (RearGeometry.known): with neither read, the 17 Pro's stands in
     * and the rear is asked again after [GEOMETRY_RETRY_MS].
     */
    private val geometry: RearGeometry
        get() {
            knownGeometry?.let { return it }
            val now = android.os.SystemClock.uptimeMillis()
            fallbackGeometry?.takeIf { now < geometryRetryAt }?.let { return it }
            synchronized(geometryLock) {
                knownGeometry?.let { return it }
                fallbackGeometry?.takeIf { now < geometryRetryAt }?.let { return it }
                val display = runCatching {
                    context?.getSystemService(android.hardware.display.DisplayManager::class.java)
                        ?.getDisplay(Panel.DISPLAY_ID)?.let(RearGeometry::reading)
                }.onFailure { Log.w(TAG, "rear geometry: display ${Panel.DISPLAY_ID} unreadable: ${it.message}") }.getOrNull()
                val dump = runCatching {
                    rearPhysicalId()?.let { DisplayDump.device(exec("dumpsys display | grep 'DisplayDeviceInfo'"), it) }
                }.getOrNull()
                val g = RearGeometry.resolve(display, dump)
                val known = RearGeometry.known(display, dump)
                if (known || fallbackGeometry == null) {
                    Log.i(TAG, "rear geometry: ${g.widthPx}x${g.heightPx}, lenses to x ${g.cutoutPx}, corner ${g.cornerPx}, " +
                        "${g.dpi} dpi — display said $display, dumpsys $dump" +
                        if (known) "" else " — neither said its size: the 17 Pro's for now, asked again later")
                }
                if (known) knownGeometry = g
                else { fallbackGeometry = g; geometryRetryAt = now + GEOMETRY_RETRY_MS }
                return g
            }
        }
    @Volatile private var knownGeometry: RearGeometry? = null
    @Volatile private var fallbackGeometry: RearGeometry? = null
    @Volatile private var geometryRetryAt = 0L
    private val geometryLock = Any()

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

    private fun rearDisplay() = placedDisplayId.takeIf { it >= 0 } ?: Panel.DISPLAY_ID

    /** Single-quote for `sh -c`, escaping embedded single quotes. */
    private fun shellQuote(s: String): String = "'" + s.replace("'", "'\\''") + "'"

    // -- settings and reports --------------------------------------------------------------

    /**
     * The facts a bug report about the rear display needs, from the shell: the firmware, every
     * package that could own the rear screen and its state, the launcher components registered
     * for it, the rear-display settings, and what the window and power managers say about
     * display 1. Bounded by `head` everywhere; it is pasted into a chat, not a file.
     */
    override fun rearReport(): String = exec(REPORT)

    override fun rearBrightness(): Int =
        exec("settings get system sub_display_screen_brightness").trim().toIntOrNull() ?: -1

    override fun setRearBrightness(value: Int) {
        val v = value.coerceIn(1, 255)
        // Manual first, or an automatic mode would take the value straight back.
        exec("[ \"$(settings get secure sub_display_screen_brightness_mode)\" = 0 ] || settings put secure sub_display_screen_brightness_mode 0; settings put system sub_display_screen_brightness $v")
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

    override fun setEvents(events: IRearEvents?) {
        this.events = events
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
                    // The touch watch's safety net: a getevent that died is restarted here.
                    syncTouchWatch()
                    // NOTHING TO RECOVER ON A DISPLAY THAT IS OFF ON PURPOSE. Every reading
                    // below is about where the window is composited, and a dark display
                    // composites nothing of ours and often something of MIUI's — which reads as
                    // "taken" and gets the window re-placed, and re-placing wakes it. The window
                    // woke itself ten seconds after every deliberate sleep before this.
                    if (dozing) continue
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
                        Where.DISPLACED -> {
                            // If we put the camera there, note that it actually arrived.
                            markCameraSeen()
                            // THE CAMERA WE OPENED IS NOT A STRANGER: re-placing the window
                            // over it closed it ("it dismisses itself after 5-10 seconds",
                            // the owner, 2026-11-16; measured: opened 02:41:21.307, re-placed
                            // 21.942). Anything else in front is what this branch is for.
                            if (!cameraInFront(displayId)) replace(displayId, "rear display taken")
                        }

                        // Composited nowhere AND no task: genuinely gone, relaunch. The task
                        // check is what makes this safe — "composited nowhere" on its own is
                        // also what a blanked display reports, and relaunching on that turned
                        // every screen-off into an `am start` on display 0.
                        Where.NOWHERE -> if (taskId() <= 0) replace(displayId, "no window and no task")

                        // Back in front, and the camera was ahead of us until now: somebody
                        // closed it. Nothing else did.
                        Where.REAR -> {
                            adoptPlaced(displayId, "keep-alive")
                            if (cameraLaunched && cameraWasOnTop) closeCamera() else forgetUnseenCamera()
                        }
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

        /** The rear's size unread: how long the 17 Pro's stands in before it is asked again. */
        const val GEOMETRY_RETRY_MS = 60_000L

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

        /** The shortest gap between two full rebuilds. See [replace]. */
        const val REPLACE_COOLDOWN_MS = 15_000L

        /** Corrective moves to try before evicting a window stuck on the main display. */
        const val MAX_STRAND_STRIKES = 3

        /** No rear touchscreen found: how long before getevent is asked again. */
        const val TOUCH_RETRY_MS = 60_000L

        /** A touch watch that ends sooner than this is suspect: its device path is asked again. */
        const val TOUCH_SHORT_LIFE_MS = 1_000L

        /** MIUI's camera, and the exact flags its own sub-screen launcher uses. */
        const val CAMERA_COMPONENT = "com.android.camera/.Camera"

        /** The same app, without the component, for releasing it again. */
        const val CAMERA_PACKAGE = "com.android.camera"

        /** NEW_TASK | SINGLE_TOP | EXCLUDE_FROM_RECENTS | RESET_TASK_IF_NEEDED | CLEAR_TASK */
        const val CAMERA_FLAGS = "0x30a08000"

        /** The longest a camera is held to be up, in case its end is never seen. */
        const val CAMERA_WATCH_MS = 30 * 60_000L

        /** How long Back gets to close the camera before its task is removed instead. */
        const val BACK_SETTLE_MS = 900L

        /** A camera launch not seen in front of the window by then, with the window in front, is over. */
        const val CAMERA_UNSEEN_MS = 5_000L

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

        private val REPORT = """
echo "device: $(getprop ro.product.marketname) / $(getprop ro.product.model) / $(getprop ro.product.device)"
echo "os: HyperOS $(getprop ro.mi.os.version.name) $(getprop ro.mi.os.version.incremental) | android $(getprop ro.build.version.release) | region $(getprop ro.miui.region) | build $(getprop ro.build.version.incremental)"
echo "rear display: $(wm size -d 1 2>/dev/null | tr -d '\n') $(wm density -d 1 2>/dev/null | tr -d '\n')"
echo "physical ids: $(dumpsys display 2>/dev/null | grep -E 'mDisplayId=|mPrimaryDisplayDevice=' | head -8 | tr -s ' ' | tr '\n' ' ')"
echo "composited: $(dumpsys SurfaceFlinger 2>/dev/null | grep -oE 'Display [0-9]+ \((active|inactive)\) HWC layers' | tr '\n' ' ')"
echo "props: cover_mode=$(getprop persist.sys.dual_screen_cover_mode_enable) multidisplay_type=$(getprop persist.sys.muiltdisplay_type)"
echo "settings: subscreen_display_time=$(settings get system subscreen_display_time) rear_doze_always_on=$(settings get secure rear_doze_always_on) doze_always_on=$(settings get secure doze_always_on) stay_on_while_plugged_in=$(settings get global stay_on_while_plugged_in)"
echo
echo "packages that could own the rear screen:"
for p in $(pm list packages -u 2>/dev/null | sed 's/package://' | grep -iE 'subscreen|mirror|rearscreen|backscreen|tgwgroup' | sort -u); do
  st=$(dumpsys package ${'$'}p 2>/dev/null | grep -E 'User 0:|installed=|suspended=' | head -1 | tr -s ' ')
  echo "  ${'$'}p:${'$'}st"
done
echo
echo "rear launcher components registered:"
dumpsys package 2>/dev/null | grep -oiE '[a-z0-9_.]+/[a-z0-9_.]*Sub[sS]creen[a-zA-Z]*Launcher[a-zA-Z]*' | sort -u | head -8
echo
echo "rear-display settings:"
for ns in system global secure; do settings list ${'$'}ns 2>/dev/null | grep -iE 'subscreen|sub_screen|rear_display|back_screen|rearscreen' | grep -v theme_rear_widget | sed "s/^/  ${'$'}ns: /"; done
echo
echo "hold-screen window per display:"
dumpsys window 2>/dev/null | grep -E 'Display: mDisplayId=|mHoldScreenWindow' | tr '\n' ' ' | sed 's/  Display:/\n  Display:/g'; echo
echo "power groups:"
dumpsys power 2>/dev/null | sed -n '/Secondary display power state/,/mAlwaysWakeUp/p'
echo
echo "the window's own log:"
logcat -d 2>/dev/null | grep -E 'ReartamaRear' | tail -25
"""
    }
}
