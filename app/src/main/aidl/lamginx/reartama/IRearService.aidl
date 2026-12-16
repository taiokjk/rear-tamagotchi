package lamginx.reartama;

import lamginx.reartama.ICameraListener;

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
     * The window has deliberately let its display go dark. Stand down until told otherwise:
     * a deliberate sleep and a shoved-aside window look identical from here, and re-placing
     * wakes the display.
     */
    void setDozing(boolean dozing) = 8;

    /** Hide HyperOS's rear-screen app from this user (pm uninstall -k, else suspend). */
    boolean removeXiaomiRearApp() = 9;

    /** Bring it back (pm install-existing) and lift a suspension, so restored means running. */
    boolean restoreXiaomiRearApp() = 10;

    // The rear display's own brightness, HyperOS's sub_display_screen_brightness (1 to 255);
    // -1 when it cannot be read. Setting it also puts its mode on manual.
    int rearBrightness() = 12;
    void setRearBrightness(int value) = 13;

    // HyperOS's rear brightness mode, sub_display_screen_brightness_mode: 1 automatic, 0 manual.
    void setRearBrightnessAuto(boolean auto) = 17;

    /**
     * Start the app's own TextEntryActivity on the main (front) display. A NAMED action: the
     * component is fixed from this service's own package, and no request data travels in the
     * command (the activity reads it from the app's process).
     */
    boolean openTextEntry() = 16;

    /** The screen mirror's own binder (an IRearMirror), for the rear window's process. */
    IBinder mirror() = 18;

    /** Whether the system camera app has the main display's focus right now. */
    boolean cameraOnFront() = 19;

    /** Allow this app to draw over other apps (appops SYSTEM_ALERT_WINDOW), for the camera's button. */
    boolean allowOverlay() = 20;

    /**
     * Tell listener whenever the system camera app starts or stops using a camera (its CAMERA
     * app-op going active), and once now if it already is. One listener: a new one replaces it.
     * False when the shell cannot watch app-ops.
     */
    boolean watchCamera(ICameraListener listener) = 21;

    /**
     * Bring the existing window to the front of displayId (over the camera's rear splash, for
     * the viewfinder). False when there is no window, or the other build's has the display.
     */
    boolean raise(int displayId) = 22;
}
