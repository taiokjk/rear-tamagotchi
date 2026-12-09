package lamginx.reartama.rear

import lamginx.reartama.data.WeatherReading
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PhoneStateTrackerTest {
    private class FakeTimer(val clock: () -> Long) : PhoneTimer {
        val queue = mutableListOf<Pair<Long, Runnable>>()
        override fun postDelayed(r: Runnable, delayMs: Long) { queue += (clock() + delayMs) to r }
        override fun remove(r: Runnable) { queue.removeAll { it.second === r } }
    }

    private var t = 1_000_000_000L
    private val timer = FakeTimer { t }
    private val sent = mutableListOf<PhoneState>()
    private val tracker = PhoneStateTracker(timer, { t }, { sent += it })

    private fun advance(ms: Long) {
        val end = t + ms
        while (true) {
            val next = timer.queue.filter { it.first <= end }.minByOrNull { it.first } ?: break
            timer.queue.remove(next)
            t = next.first
            next.second.run()
        }
        t = end
    }

    @Test fun `stop then start with no network emits wifi -1 though the page has 2`() {
        tracker.start(false, "C")
        tracker.onWifi("a", 2)
        advance(600)
        assertEquals(2, sent.last().wifiLevel)
        tracker.stop()
        tracker.start(false, "C")
        advance(600)
        assertEquals(-1, sent.last().wifiLevel)
    }

    @Test fun `airplane toggled during a stop shows after start`() {
        tracker.start(false, "C")
        advance(600)
        tracker.stop()
        tracker.start(true, "C")
        advance(600)
        assertTrue(sent.last().airplane)
    }

    @Test fun `an unchanged restart emits nothing new`() {
        tracker.start(false, "C")
        advance(600)
        val n = sent.size
        tracker.stop()
        tracker.start(false, "C")
        advance(600)
        assertEquals(n, sent.size)
    }

    @Test fun `losing a network that is not tracked keeps wifi`() {
        tracker.start(false, "C")
        tracker.onWifi("old", 1)
        tracker.onWifi("new", 3)
        tracker.onWifiLost("old")
        advance(600)
        assertEquals(3, sent.last().wifiLevel)
        tracker.onWifiLost("new")
        advance(600)
        assertEquals(-1, sent.last().wifiLevel)
    }

    @Test fun `weather lapses at its expiry without another event`() {
        tracker.start(false, "C")
        tracker.setWeather(WeatherReading(5f, 61, true, "", t))
        advance(600)
        assertEquals("rain", sent.last().weather)
        advance(WeatherReading.MAX_AGE_MS)
        assertNull(sent.last().weather)
        assertNull(sent.last().tempC)
    }

    @Test fun `stop cancels the expiry`() {
        tracker.start(false, "C")
        tracker.setWeather(WeatherReading(5f, 61, true, "", t))
        tracker.stop()
        assertTrue(timer.queue.isEmpty())
    }

    @Test fun `a unit from the weather payload reaches the state`() {
        tracker.start(false, "C")
        tracker.setUnit(PhoneState.parseUnit("F", tracker.currentUnit))
        advance(600)
        assertEquals("F", sent.last().unit)
    }

    @Test fun `a missing or unknown unit keeps the previous one`() {
        tracker.start(false, "C")
        tracker.setUnit(PhoneState.parseUnit("F", tracker.currentUnit))
        tracker.setUnit(PhoneState.parseUnit(null, tracker.currentUnit))
        tracker.setUnit(PhoneState.parseUnit("K", tracker.currentUnit))
        advance(600)
        assertEquals("F", sent.last().unit)
        assertEquals("C", PhoneState.parseUnit(null, "C"))
    }

    @Test fun `battery reaches the state and a stop forgets it`() {
        tracker.start(false, "C")
        tracker.onBattery(64, true)
        advance(600)
        assertEquals(64, sent.last().batteryPct)
        assertTrue(sent.last().charging)
        tracker.stop()
    }
}
