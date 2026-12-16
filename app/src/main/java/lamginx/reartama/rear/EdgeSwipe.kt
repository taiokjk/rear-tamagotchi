package lamginx.reartama.rear

import kotlin.math.abs

/**
 * The rear window's mirror gestures, read off the touch stream without taking anything from it:
 * a swipe down from the top edge, a swipe up from anywhere, a swipe in from a side edge. Each
 * touch gives at most one, on the move that completes it.
 *
 * One finger only: a second finger ends the reading for that touch.
 */
class EdgeSwipe {

    enum class Gesture { DOWN_FROM_TOP, UP, IN_FROM_SIDE }

    private var tracking = false
    private var x0 = 0f
    private var y0 = 0f
    private var fromTop = false
    private var fromLeft = false
    private var fromRight = false

    fun down(x: Float, y: Float, width: Int, height: Int) {
        val edge = height * EDGE
        tracking = width > 0 && height > 0
        x0 = x
        y0 = y
        fromTop = y <= edge
        fromLeft = x <= edge
        fromRight = x >= width - edge
    }

    /** The gesture this move completes, or null. [height] is the window's, as in [down]. */
    fun move(x: Float, y: Float, height: Int): Gesture? {
        if (!tracking) return null
        val dx = x - x0
        val dy = y - y0
        val travel = height * TRAVEL
        val vertical = abs(dy) >= abs(dx) * STRAIGHT
        val horizontal = abs(dx) >= abs(dy) * STRAIGHT
        val gesture = when {
            fromTop && vertical && dy >= travel -> Gesture.DOWN_FROM_TOP
            vertical && dy <= -travel -> Gesture.UP
            fromLeft && horizontal && dx >= travel -> Gesture.IN_FROM_SIDE
            fromRight && horizontal && dx <= -travel -> Gesture.IN_FROM_SIDE
            else -> null
        }
        if (gesture != null) tracking = false
        return gesture
    }

    /** The touch ended, was cancelled, or gained a finger. */
    fun end() { tracking = false }

    companion object {
        /** How close to an edge a swipe must start, as a share of the window's height (36 px of 596). */
        const val EDGE = 0.06f

        /** How far it must go, the same way (131 px of 596): well past a tap's wobble or a short drag. */
        const val TRAVEL = 0.22f

        /** How much longer than it is wide (or the reverse) a swipe must be. */
        const val STRAIGHT = 1.5f
    }
}
