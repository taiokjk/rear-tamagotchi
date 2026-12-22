package lamginx.reartama.rear

/**
 * How long the rear is lit for the pet, as arithmetic on times handed in. Two stages after the
 * user's last doing (a touch, a wake): bright for [brightMs], then dimmed for [dimMs], then off.
 *
 * A notice holds the rear bright for the envelope's time and takes nothing from the idle time,
 * which goes on counting under it: the rear goes off at the later of the two. One that ends
 * inside the idle time leaves it as it was; one that outlasts it ends in the off.
 *
 * The off is HyperOS's own: it sleeps the rear [timeoutMs] after the last user activity it saw,
 * and a poke is such an activity, the one thing it honours from an app on the rear. So the last
 * poke is placed [timeoutMs] before the off. Where that moment is already past (a notice late in
 * the idle time, or one that woke a sleeping rear) the poke overshoots, HyperOS knowing no time
 * shorter than its own, and from the off until HyperOS catches up the window is veiled dark.
 *
 * A wake is the user's unless the app says it was its own ([quiet]: a notification, the relight
 * after a lock). That word and the rear lighting ([shown]) come from two processes in either
 * order, so each looks a little way back for the other ([QUIET_MS], [LATE_QUIET_MS]).
 */
class LitClock(
    var timeoutMs: Long,
    start: Long,
    private val brightMs: Long = BRIGHT_MS,
    private val dimMs: Long = DIM_MS,
    private val noticeMs: Long = NOTICE_MS,
) {
    enum class Veil { NONE, DIM, DARK }

    /** [poke] now, show [veil], and come back in [nextMs]; null when only an event changes anything. */
    data class Step(val poke: Boolean, val veil: Veil, val nextMs: Long?)

    private var activityAt = start
    /** The last user activity HyperOS saw, as far as is known here: a touch, a wake, a poke. */
    private var systemAt = start
    /** Bright until then whatever the idle time says: a notice, or a wake of the app's own. */
    private var holdUntil = NEVER
    private var noticeAt = NEVER
    private var quietAt = NEVER
    private var shownAt = NEVER
    /** The activity time a [shown] replaced, for as long as a [quiet] may still give it back. */
    private var beforeShown: Long? = null

    fun touch(now: Long) {
        activityAt = now
        systemAt = now
        beforeShown = null
    }

    /** The rear lit up, or the window came to the front of it. */
    fun shown(now: Long) {
        systemAt = now
        if (now - quietAt in 0..QUIET_MS) {
            // Lit for what the app woke it for: a notice's time, or with nothing to show, HyperOS's own.
            holdUntil = if (now - noticeAt in 0..QUIET_MS) now + noticeMs else maxOf(holdUntil, now + timeoutMs)
            return
        }
        if (beforeShown == null || now - shownAt > LATE_QUIET_MS) {
            beforeShown = activityAt
            shownAt = now
        }
        activityAt = now
    }

    /** The app is waking the rear itself: that wake is not the user's. */
    fun quiet(now: Long) {
        quietAt = now
        beforeShown?.let {
            if (now - shownAt in 0..LATE_QUIET_MS) {
                activityAt = it
                holdUntil = maxOf(holdUntil, shownAt + timeoutMs)
            }
        }
        beforeShown = null
    }

    fun notice(now: Long) {
        noticeAt = now
        // The one a wake of the app's own was for has the whole of that wake; any other only adds.
        holdUntil = if (now - quietAt in 0..QUIET_MS) now + noticeMs else maxOf(holdUntil, now + noticeMs)
    }

    private fun dimFrom() = activityAt + brightMs

    fun litUntil(): Long = maxOf(dimFrom() + dimMs, holdUntil)

    fun step(now: Long): Step {
        val until = litUntil()
        if (now >= until) return Step(poke = false, veil = Veil.DARK, nextMs = null)
        val veil = if (now < holdUntil || now < dimFrom()) Veil.NONE else Veil.DIM

        val spacing = minOf(POKE_MS, timeoutMs / 2)
        val poke = systemAt + timeoutMs < until && (now >= until - timeoutMs || now >= systemAt + spacing)
        if (poke) systemAt = now

        var next = until
        if (systemAt + timeoutMs < until) next = minOf(next, until - timeoutMs, systemAt + spacing)
        if (dimFrom() > now) next = minOf(next, dimFrom())
        if (holdUntil > now) next = minOf(next, holdUntil)
        return Step(poke, veil, (next - now).coerceAtLeast(1))
    }

    companion object {
        private const val NEVER = Long.MIN_VALUE / 4

        /** Bright for this long after the user's last doing. */
        const val BRIGHT_MS = 10_000L

        /** Then dimmed for this long, then off. */
        const val DIM_MS = 8_000L

        /** The envelope's window (notice-machine.js `windowMs`). */
        const val NOTICE_MS = 8_000L

        /** Between pokes: well inside HyperOS's stock ten seconds. */
        const val POKE_MS = 5_000L

        /**
         * How long after the word that the app is lighting the rear a showing is still that wake's:
         * the rear lights within a tenth of a second, the window is raised over HyperOS's own rear
         * screen some time after.
         */
        const val QUIET_MS = 5_000L

        /** The word overtaken by the lighting it announces arrives within this; later, it is about another wake. */
        const val LATE_QUIET_MS = 1_000L
    }
}
