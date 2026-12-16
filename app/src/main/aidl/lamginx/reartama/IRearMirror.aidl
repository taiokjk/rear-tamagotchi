package lamginx.reartama;

import android.view.Surface;

/**
 * The shell service's screen mirror, and nothing else of it: this is the one binder the rear
 * window's process is handed (it also hosts the game's WebView, so it gets no more than this).
 */
interface IRearMirror {
    /**
     * Mirror the main display into surface through a virtual display of width x height. One
     * mirror at a time: a start replaces the one running. client is any binder of the caller's;
     * when it dies the mirror is stopped. False when the virtual display could not be made.
     */
    boolean start(in Surface surface, int width, int height, IBinder client) = 1;

    /**
     * Release the virtual display if it is still client's (one started since by another client
     * is left running). Nothing of client's is captured after this returns.
     */
    void stop(IBinder client) = 2;
}
