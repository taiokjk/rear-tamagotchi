package lamginx.reartama.rear

import kotlin.math.abs

/**
 * What a finger on the rear means while the camera we opened is up: a swipe in from the right
 * edge (Xiaomi's own Back band) or a pull up from the very bottom closes it. Nothing of ours can
 * be drawn over the camera on the rear, so these are read from the raw touchscreen
 * ([RearTouches], in panel units).
 *
 * The same rules as the reference's EdgeGestures, cut to the two that close a camera: the
 * bottom band is [EDGE] high and starts right of [usableLeft] (the lens column's edge in panel
 * units, [RearGeometry.cutoutUnits]); a pull counts once it has gone up [SLOP] more than
 * sideways. The Back band starts at [BACK_LEFT] and counts on a lift that travelled left at
 * least [BACK_TRAVEL] further than it travelled vertically. Where they meet, the pull wins.
 */
class CameraGestures(private val usableLeft: Float) {
    enum class Close { NONE, PULL, BACK }

    private enum class Kind { NONE, PULL, BACK }

    private var kind = Kind.NONE
    private var pulled = false
    private var downX = 0f
    private var downY = 0f

    /** Whether this event completes a closing gesture, and which; said once per gesture. */
    fun feed(e: RearTouches.Event): Close = when (e) {
        is RearTouches.Down -> {
            downX = e.x; downY = e.y; pulled = false
            kind = when {
                e.y >= lamginx.reartama.Panel.HEIGHT - EDGE && e.x >= usableLeft -> Kind.PULL
                e.x >= BACK_LEFT -> Kind.BACK
                else -> Kind.NONE
            }
            Close.NONE
        }
        is RearTouches.Move -> {
            // Said once, as the pull commits: the reference closed the camera as the pull began.
            if (kind != Kind.PULL || pulled) Close.NONE
            else when {
                downY - e.y >= SLOP && downY - e.y > abs(e.x - downX) -> { pulled = true; Close.PULL }
                abs(e.x - downX) >= SLOP -> { kind = Kind.NONE; Close.NONE }
                else -> Close.NONE
            }
        }
        is RearTouches.Up -> {
            val out = when (kind) {
                Kind.PULL -> Close.NONE
                Kind.BACK -> if ((downX - e.x) - abs(e.y - downY) >= BACK_TRAVEL) Close.BACK else Close.NONE
                Kind.NONE -> Close.NONE
            }
            kind = Kind.NONE; pulled = false
            out
        }
    }

    companion object {
        const val SLOP = 16f
        const val EDGE = 64f
        /** Where Xiaomi's SubScreenGestureBack band starts, in panel units (17 Pro: x 842-904). */
        const val BACK_LEFT = 842f
        const val BACK_TRAVEL = 60f
    }
}
