package lamginx.reartama.service

/**
 * Whether a viewfinder that something came over on the rear is put back on top of it.
 *
 * The camera puts a page of its own on the rear each time it comes to the front, and it does so
 * late: tapped right after the camera opened, the capture prompt pauses the camera first, and
 * its page only goes up once the prompt is gone, over the viewfinder that had just started
 * (measured 2026-12-19). The window is then raised again, a few times at most: something that
 * keeps coming back is left to have the rear.
 *
 * Pure; times are elapsed milliseconds.
 */
class ViewfinderHold {
    private var askedAt = NEVER
    private var tries = 0
    private var lastTryAt = NEVER

    /** The user asked for the viewfinder. */
    fun asked(now: Long) {
        askedAt = now
        tries = 0
    }

    /** The viewfinder is no longer wanted: turned off, or the camera or the capture is gone. */
    fun dropped() {
        askedAt = NEVER
    }

    /**
     * Something came over the window. [showing]: the window had said the viewfinder is up; just
     * after [asked] it may not have said so yet.
     */
    fun putBack(now: Long, showing: Boolean): Boolean {
        if (!showing && (askedAt == NEVER || now - askedAt >= ASKED_MS)) return false
        if (lastTryAt != NEVER && now - lastTryAt >= QUIET_MS) tries = 0
        if (tries >= MAX_TRIES) return false
        tries++
        lastTryAt = now
        return true
    }

    companion object {
        private const val NEVER = Long.MIN_VALUE

        /** The capture prompt, and the window saying it shows, are well within this of the tap. */
        const val ASKED_MS = 5_000L
        const val MAX_TRIES = 3
        const val QUIET_MS = 10_000L
    }
}
