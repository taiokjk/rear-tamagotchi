package lamginx.reartama.service

import kotlin.math.abs

/**
 * Where the viewfinder button may sit on the main display: anywhere on the screen but over the
 * viewfinder itself. Over it, the button would be in the mirrored picture; kept out, it is in
 * neither the picture nor (the band being the user's to set) the way of what is being framed.
 * All in main-display pixels; the button is a [size] square with its top-left at (x, y).
 */
object ButtonPlacement {

    /**
     * ([x], [y]) brought onto the screen and out of the band [bandTop] until [bandBottom]: moved
     * to just above or just below it, whichever is nearer and has room. A band that leaves no
     * room either side leaves the button where it is.
     */
    fun settle(x: Int, y: Int, size: Int, screenW: Int, screenH: Int, bandTop: Int, bandBottom: Int): Pair<Int, Int> {
        val sx = x.coerceIn(0, (screenW - size).coerceAtLeast(0))
        val sy = y.coerceIn(0, (screenH - size).coerceAtLeast(0))
        if (sy + size <= bandTop || sy >= bandBottom) return sx to sy
        val above = (bandTop - size).takeIf { it >= 0 }
        val below = bandBottom.takeIf { it + size <= screenH }
        val best = listOfNotNull(above, below).minByOrNull { abs(it - sy) } ?: sy
        return sx to best
    }

    /**
     * Where it starts: [margin] right of the camera's own rear-display button (its right edge at
     * [anchorRight], its middle at [anchorMiddleY]), level with it. That corner of the camera's
     * top strip is otherwise empty, and the two rear-display controls end up side by side.
     */
    fun initial(
        size: Int, margin: Int, anchorRight: Int, anchorMiddleY: Int,
        screenW: Int, screenH: Int, bandTop: Int, bandBottom: Int,
    ): Pair<Int, Int> =
        settle(anchorRight + margin, anchorMiddleY - size / 2, size, screenW, screenH, bandTop, bandBottom)
}

/** Whether somebody is framing a picture on the front, and how long that is worth watching. */
object CameraWatch {
    /**
     * A camera is open on an unlocked phone, or was a moment ago (a lens switch closes it).
     * Locked, an open camera is the face unlock's. Whose camera it is, is [FrontWatch]'s to
     * say, when the user lets it; otherwise the button goes up over anybody's.
     */
    fun inUse(camerasOpen: Int, sinceLastCloseMs: Long, locked: Boolean): Boolean =
        !locked && (camerasOpen > 0 || sinceLastCloseMs < CLOSE_GRACE_MS)

    /** A camera reopens within this of closing when the mode or the lens is switched. */
    const val CLOSE_GRACE_MS = 3_000L

    /** Just after a camera opened or closed the focus is still settling: asked often, then seldom. */
    const val SETTLE_MS = 3_000L
    const val SETTLING_POLL_MS = 400L
    const val STEADY_POLL_MS = 2_000L

    /**
     * Asking goes on while any camera is open, for [CLOSE_GRACE_MS] after the last closed, and
     * for as long as the camera app is still in front (its own pages hold no camera open).
     */
    fun keepPolling(camerasOpen: Int, sinceLastCloseMs: Long, cameraInFront: Boolean): Boolean =
        camerasOpen > 0 || cameraInFront || sinceLastCloseMs < CLOSE_GRACE_MS

    fun pollDelay(sinceLastEventMs: Long): Long =
        if (sinceLastEventMs < SETTLE_MS) SETTLING_POLL_MS else STEADY_POLL_MS
}
