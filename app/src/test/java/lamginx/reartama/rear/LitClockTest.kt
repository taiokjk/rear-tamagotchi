package lamginx.reartama.rear

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LitClockTest {
    private val timeout = 10_000L
    private val bright = 10_000L
    private val dim = 8_000L
    private val idle = bright + dim
    private val notice = 8_000L

    private fun clock(start: Long = 0L) = LitClock(timeout, start, brightMs = bright, dimMs = dim, noticeMs = notice)

    /** Runs the clock as [RearAwake] does, from [from] until it asks for nothing more or [to] is reached. */
    private class Run(val pokes: List<Long>, val veils: List<Pair<Long, LitClock.Veil>>) {
        fun veilAt(t: Long) = veils.last { it.first <= t }.second
        /** When HyperOS turns the rear off, given the activity it last saw before the pokes. */
        fun offAt(lastSeen: Long, timeout: Long) = maxOf(lastSeen, pokes.maxOrNull() ?: lastSeen) + timeout
    }

    private fun run(c: LitClock, from: Long, to: Long = from + 60_000): Run {
        val pokes = ArrayList<Long>()
        val veils = ArrayList<Pair<Long, LitClock.Veil>>()
        var now = from
        while (now <= to) {
            val s = c.step(now)
            if (s.poke) pokes.add(now)
            if (veils.lastOrNull()?.second != s.veil) veils.add(now to s.veil)
            now += s.nextMs ?: break
        }
        return Run(pokes, veils)
    }

    @Test fun `left alone it is bright, then dimmed, then off`() {
        val c = clock()
        assertEquals(idle, c.litUntil())
        val r = run(c, 0)
        assertEquals(listOf(0L to LitClock.Veil.NONE, bright to LitClock.Veil.DIM, idle to LitClock.Veil.DARK), r.veils)
        // HyperOS turns it off on the deadline: the last poke is its timeout before that.
        assertEquals(idle, r.offAt(0, timeout))
        assertTrue(r.pokes.all { it <= idle - timeout })
    }

    @Test fun `a touch starts both stages again, from the dim too`() {
        val c = clock()
        assertEquals(LitClock.Veil.DIM, c.step(bright + 3_000).veil)
        c.touch(bright + 3_000)
        val r = run(c, bright + 3_000)
        assertEquals(LitClock.Veil.NONE, r.veilAt(bright + 3_000))
        assertEquals(LitClock.Veil.DIM, r.veilAt(2 * bright + 3_000))
        assertEquals(bright + 3_000 + idle, r.offAt(bright + 3_000, timeout))
    }

    @Test fun `ten seconds left, a notice comes - eight bright, two more, off`() {
        val c = clock()
        val at = idle - 10_000
        run(c, 0, at)
        c.notice(at)
        assertEquals(idle, c.litUntil())
        val r = run(c, at)
        assertEquals(LitClock.Veil.NONE, r.veilAt(at + notice - 1))
        assertEquals(LitClock.Veil.DIM, r.veilAt(at + notice))
        assertEquals(LitClock.Veil.DARK, r.veilAt(idle))
    }

    @Test fun `ten seconds left - the off is still HyperOS's on the deadline`() {
        val c = clock()
        val at = idle - 10_000
        val before = run(c, 0, at - 1)
        c.notice(at)
        val after = run(c, at)
        assertEquals(idle, Run(before.pokes + after.pokes, after.veils).offAt(0, timeout))
    }

    @Test fun `two seconds left, a notice comes - eight bright, then off at once`() {
        val c = clock()
        val at = idle - 2_000
        val before = run(c, 0, at - 1)
        assertEquals(LitClock.Veil.DIM, before.veilAt(at - 1))
        c.notice(at)
        assertEquals(at + notice, c.litUntil())
        val after = run(c, at)
        assertEquals(LitClock.Veil.NONE, after.veilAt(at))
        assertEquals(LitClock.Veil.NONE, after.veilAt(at + notice - 1))
        assertEquals(LitClock.Veil.DARK, after.veilAt(at + notice))
        // HyperOS is still lit under the dark veil, and for no longer than its timeout less the notice.
        val off = Run(before.pokes + after.pokes, after.veils).offAt(0, timeout)
        assertTrue(off >= at + notice && off <= at + timeout)
    }

    @Test fun `a notice early in the bright stage changes nothing`() {
        val c = clock()
        c.notice(1_000)
        assertEquals(idle, c.litUntil())
        assertEquals(listOf(0L to LitClock.Veil.NONE, bright to LitClock.Veil.DIM, idle to LitClock.Veil.DARK), run(c, 0).veils)
    }

    @Test fun `a notice that wakes a sleeping rear lights it for the notice only`() {
        val c = clock()
        val later = 100_000L
        c.quiet(later)
        c.notice(later + 20)
        c.shown(later + 150)
        assertEquals(later + 150 + notice, c.litUntil())
        val r = run(c, later + 150)
        assertEquals(listOf(later + 150 to LitClock.Veil.NONE, later + 150 + notice to LitClock.Veil.DARK), r.veils)
        assertTrue(r.offAt(later + 150, timeout) <= later + 150 + timeout)
    }

    @Test fun `the word that a wake is quiet may come after the rear lit`() {
        val c = clock()
        val later = 100_000L
        c.shown(later)
        c.shown(later + 40)
        assertEquals(later + 40 + idle, c.litUntil())
        c.quiet(later + 200)
        c.notice(later + 220)
        assertEquals(later + 220 + notice, c.litUntil())
    }

    @Test fun `a quiet wake with nothing to show is lit for HyperOS's own time, bright`() {
        val c = clock()
        val later = 100_000L
        c.quiet(later)
        c.shown(later + 100)
        val r = run(c, later + 100)
        assertEquals(listOf(later + 100 to LitClock.Veil.NONE, later + 100 + timeout to LitClock.Veil.DARK), r.veils)
        assertTrue(r.pokes.isEmpty())
    }

    @Test fun `a wake nobody called quiet is the user's`() {
        val c = clock()
        val later = 100_000L
        // An old quiet word does not reach it, nor does one that comes long after.
        c.quiet(later - LitClock.QUIET_MS - 1)
        c.shown(later)
        assertEquals(later + idle, c.litUntil())
        c.quiet(later + LitClock.LATE_QUIET_MS + 1)
        assertEquals(later + idle, c.litUntil())
    }

    @Test fun `a touch after a quiet wake is not undone`() {
        val c = clock()
        val later = 100_000L
        c.shown(later)
        c.touch(later + 100)
        c.quiet(later + 200)
        assertEquals(later + 100 + idle, c.litUntil())
    }

    @Test fun `a touch on a dark veil lights it again`() {
        val c = clock()
        val later = 100_000L
        c.quiet(later)
        c.notice(later)
        c.shown(later)
        assertEquals(LitClock.Veil.DARK, c.step(later + notice + 500).veil)
        c.touch(later + notice + 600)
        assertEquals(LitClock.Veil.NONE, c.step(later + notice + 600).veil)
    }

    @Test fun `a notice in the dim stage is bright for its time`() {
        val c = clock()
        run(c, 0, bright + 1_000)
        c.notice(bright + 1_000)
        val r = run(c, bright + 1_000)
        assertEquals(LitClock.Veil.NONE, r.veilAt(bright + 1_000))
        assertEquals(LitClock.Veil.DARK, r.veilAt(bright + 1_000 + notice))
        assertEquals(bright + 1_000 + notice, c.litUntil())
    }

    @Test fun `a second notice adds its own time and takes none away`() {
        val c = clock()
        val later = 100_000L
        c.quiet(later)
        c.notice(later)
        c.shown(later)
        c.notice(later + 6_000)
        assertEquals(later + 6_000 + notice, c.litUntil())
        val r = run(c, later)
        assertEquals(LitClock.Veil.NONE, r.veilAt(later + 6_000 + notice - 1))
        assertEquals(LitClock.Veil.DARK, r.veilAt(later + 6_000 + notice))
    }

    @Test fun `with a short timeout it is poked along, the last one ending on the deadline`() {
        val c = LitClock(timeoutMs = 6_000, start = 0, brightMs = bright, dimMs = dim, noticeMs = notice)
        val r = run(c, 0)
        assertEquals(idle - 6_000, r.pokes.last())
        assertTrue((listOf(0L) + r.pokes).zipWithNext().all { (a, b) -> b - a <= 3_000 })
        assertFalse(r.pokes.isEmpty())
    }
}
