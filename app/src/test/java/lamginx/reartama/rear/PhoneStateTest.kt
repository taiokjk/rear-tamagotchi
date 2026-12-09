package lamginx.reartama.rear

import lamginx.reartama.data.Condition
import lamginx.reartama.data.WeatherReading
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PhoneStateTest {
    private val now = 10_000_000_000L

    private fun reading(fetchedAt: Long, code: Int = 61) = WeatherReading(12.5f, code, true, "X", fetchedAt)

    @Test fun `weatherWord maps every condition`() {
        val expected = mapOf(
            Condition.CLEAR_DAY to "clear", Condition.CLEAR_NIGHT to "clear",
            Condition.PARTLY to "cloudy", Condition.OVERCAST to "cloudy",
            Condition.FOG to "fog",
            Condition.DRIZZLE to "rain", Condition.RAIN to "rain", Condition.SHOWERS to "rain",
            Condition.SNOW to "snow", Condition.THUNDER to "storm",
        )
        assertEquals(Condition.entries.toSet(), expected.keys)
        for ((c, w) in expected) assertEquals(c.name, w, PhoneState.weatherWord(c))
    }

    @Test fun `toJson matches the wire form exactly`() {
        assertEquals(
            """{"wifiLevel":2,"cellLevel":-1,"airplane":true,"weather":null,"tempC":null,"unit":"C","batteryPct":-1,"charging":false}""",
            PhoneState(2, -1, true, null, null, "C").toJson(),
        )
        assertEquals(
            """{"wifiLevel":0,"cellLevel":4,"airplane":false,"weather":"rain","tempC":12.5,"unit":"F","batteryPct":87,"charging":true}""",
            PhoneState(0, 4, false, "rain", 12.5f, "F", 87, true).toJson(),
        )
    }

    @Test fun `battery percent is scaled and out of range is unknown`() {
        assertEquals(50, PhoneState.batteryPercent(50, 100))
        assertEquals(87, PhoneState.batteryPercent(174, 200))
        assertEquals(-1, PhoneState.batteryPercent(-1, 100))
        assertEquals(-1, PhoneState.batteryPercent(5, 0))
        assertEquals(100, PhoneState.compose(0, 0, false, null, now, "C", 100, true).batteryPct)
        assertEquals(-1, PhoneState.compose(0, 0, false, null, now, "C", 140, false).batteryPct)
    }

    @Test fun `stale weather is dropped`() {
        val s = PhoneState.compose(3, 4, false, reading(now - WeatherReading.MAX_AGE_MS - 1), now, "C")
        assertNull(s.weather)
        assertNull(s.tempC)
    }

    @Test fun `fresh weather is kept`() {
        val s = PhoneState.compose(3, 4, false, reading(now - WeatherReading.MAX_AGE_MS), now, "C")
        assertEquals("rain", s.weather)
        assertEquals(12.5f, s.tempC)
    }

    @Test fun `no reading means no weather and unknown units fall back to C`() {
        val s = PhoneState.compose(-1, -1, true, null, now, "K")
        assertNull(s.weather)
        assertEquals("C", s.unit)
    }

    @Test fun `wifi dBm maps to 0 to 3`() {
        assertEquals(0, PhoneState.wifiLevel(-120))
        assertEquals(0, PhoneState.wifiLevel(-100))
        assertEquals(1, PhoneState.wifiLevel(-85))
        assertEquals(2, PhoneState.wifiLevel(-70))
        assertEquals(3, PhoneState.wifiLevel(-55))
        assertEquals(3, PhoneState.wifiLevel(-30))
    }

    @Test fun `cell level maps, no measurements is no service`() {
        assertEquals(-1, PhoneState.cellLevel(0, false))
        assertEquals(0, PhoneState.cellLevel(0, true))
        assertEquals(4, PhoneState.cellLevel(4, true))
        assertEquals(4, PhoneState.cellLevel(9, true))
    }

    @Test fun `PetService json parses back to the same condition`() {
        val night = PhoneState.parseReading(WeatherReading(3f, 0, false, "", 5L).toJson())!!
        assertEquals(Condition.CLEAR_NIGHT, night.condition)
        val storm = PhoneState.parseReading(WeatherReading(3f, 96, true, "", 5L).toJson())!!
        assertEquals(Condition.THUNDER, storm.condition)
        assertEquals(5L, storm.fetchedAt)
    }

    @Test fun `malformed weather json is null`() {
        assertNull(PhoneState.parseReading(null))
        assertNull(PhoneState.parseReading("nope"))
        assertNull(PhoneState.parseReading("""{"tempC":1,"condition":"HAIL","isDay":true,"fetchedAt":1}"""))
    }
}
