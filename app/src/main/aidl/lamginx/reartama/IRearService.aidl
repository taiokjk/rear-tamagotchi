package lamginx.reartama;

import lamginx.reartama.IRearEvents;

/** Runs inside Shizuku's shell-privileged process (uid 2000). */
interface IRearService {
    // Shizuku-reserved destroy transaction id.
    void destroy() = 16777114;

    /**
     * Place RearActivity on displayId with an initial payload. [light]: true when somebody ASKED
     * for the window (the rear is lit whatever it was); false is a recovery, lit afterwards only
     * if it was lit before, so a rear asleep in a pocket stays asleep. See PlaceLight.
     */
    void place(String payload, int displayId, boolean light) = 1;

    /**
     * Push a new payload to the already-placed activity. Never relaunches. Oneway: the app
     * calls it from its main thread and nothing waits on it.
     */
    oneway void update(String payload) = 2;

    /**
     * Wake the rear, unless the other build's window (release vs dev) is on top of displayId:
     * then nothing, and false. FLAG_TURN_SCREEN_ON does not cover this.
     */
    boolean wakeOwn(int displayId) = 3;

    /** Tell the activity to finish. */
    void hide() = 4;

    /**
     * Whether the window is still there. A definite "on the main display" or "no task" is dead;
     * a dark rear is not (composition cannot tell asleep from broken, so it answers alive).
     */
    boolean isAlive() = 5;

    /**
     * If RearActivity is compositing on the MAIN display, move it back to displayId. The lock
     * hoists it there over the keyguard with no placement in flight, so recovery is callable
     * on its own. True only when it actually moved something.
     */
    boolean ensureOnRear(int displayId) = 6;

    /**
     * Put the system camera on [displayId]. A NAMED action rather than "run this component":
     * this runs at shell uid, and one camera is a feature where an arbitrary component is a lever.
     */
    boolean openCamera(int displayId) = 7;

    /**
     * The window has deliberately let its display go dark. Stand down until told otherwise:
     * a deliberate sleep and a shoved-aside window look identical from here, and re-placing
     * wakes the display.
     */
    void setDozing(boolean dozing) = 8;

    /** Hide HyperOS's rear-screen app from this user (pm uninstall -k, else suspend). */
    boolean removeXiaomiRearApp() = 9;

    /** Bring it back (pm install-existing) and lift a suspension, so restored means running. */
    boolean restoreXiaomiRearApp() = 10;

    /** What the system says about the rear display, for a bug report. */
    String rearReport() = 11;

    // The rear display's own brightness, HyperOS's sub_display_screen_brightness (1 to 255);
    // -1 when it cannot be read. Setting it also puts its mode on manual.
    int rearBrightness() = 12;
    void setRearBrightness(int value) = 13;

    /**
     * Milliseconds since the rear touchscreen last reported a touch (elapsedRealtime), or -1
     * when it has reported none (or is not being read).
     */
    long msSinceRearTouch() = 14;

    // The app process's ear for what the rear decides. Re-sent by the bridge on every
    // (re)connect; oneway.
    oneway void setEvents(IRearEvents events) = 15;
}
