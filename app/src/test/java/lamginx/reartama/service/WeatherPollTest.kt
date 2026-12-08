package lamginx.reartama.service

import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.WeatherApi
import lamginx.reartama.data.WeatherReading
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.withTimeoutOrNull
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

// Robolectric: run()'s exception guard logs through android.util.Log, which the plain JVM stub rejects.
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class WeatherPollTest {
    private val leeds = PetConfig(weatherCity = "Leeds")
    private val reading = WeatherReading(14f, 61, true, "Leeds, UK", 1L)
    private val place = WeatherPoll.Target(53.8, -1.55, "Leeds, UK")

    @Before fun awake() { PanelAwake.setDozing(false); WeatherPoll.latest = null }
    @After fun restore() { PanelAwake.setDozing(false); WeatherPoll.latest = null }

    private fun poll(
        config: PetConfig = leeds,
        geocode: (String) -> WeatherPoll.Target? = { place },
        fetch: (WeatherPoll.Target) -> WeatherReading? = { reading },
        onReading: (WeatherReading) -> Unit = {},
    ) = WeatherPoll(fetch = fetch, geocode = geocode, configNow = { config }, onReading = onReading)

    @Test fun `a typed city is geocoded and is the target`() = runBlocking {
        assertEquals(place, poll().target())
    }

    private val withFix = PetConfig(lastFixLat = 51.5, lastFixLon = -0.1, lastFixAt = 5L)

    @Test fun `a city that does not resolve is no target, even with a stored fix`() = runBlocking {
        assertNull(poll(config = withFix.copy(weatherCity = "Nowhere"), geocode = { null }).target())
    }

    @Test fun `the typed city wins over a stored fix`() = runBlocking {
        assertEquals(place, poll(config = withFix.copy(weatherCity = "Leeds")).target())
    }

    @Test fun `a blank city uses the stored fix, labelled Here`() = runBlocking {
        val t = poll(config = withFix.copy(weatherCity = "  ")).target()!!
        assertEquals("Here", t.label); assertEquals(51.5, t.latitude, 1e-9); assertEquals(-0.1, t.longitude, 1e-9)
    }

    @Test fun `no city and no stored fix is no target`() = runBlocking {
        assertNull(poll(config = PetConfig()).target())
    }

    @Test fun `a resolved city is geocoded once, not every tick`() = runBlocking {
        var lookups = 0
        val p = poll(geocode = { lookups++; place })
        p.tick(); p.tick()
        assertEquals(1, lookups)
    }

    @Test fun `a tick fetches for the target, keeps the reading, and tells the service`() = runBlocking {
        var told: WeatherReading? = null
        poll(onReading = { told = it }).tick()
        assertEquals(reading, WeatherPoll.latest); assertEquals(reading, told)
    }

    @Test fun `a failed fetch keeps the last reading and says nothing`() = runBlocking {
        WeatherPoll.latest = reading
        var told = 0
        poll(fetch = { null }, onReading = { told++ }).tick()
        assertEquals(reading, WeatherPoll.latest); assertEquals(0, told)
    }

    @Test fun `no target is no fetch`() = runBlocking {
        var fetched = 0
        poll(config = PetConfig(), fetch = { fetched++; reading }).tick()
        assertEquals(0, fetched)
    }

    @Test fun `while the window is dark the loop parks before fetching`() = runBlocking {
        PanelAwake.setDozing(true)
        var fetched = 0
        val p = poll(fetch = { fetched++; reading })
        assertNull(withTimeoutOrNull(300) { p.run() })
        assertEquals(0, fetched)
    }

    @Test fun `a tick that throws is logged and skipped, not fatal to the loop`() = runBlocking {
        var calls = 0
        val p = poll(fetch = { calls++; if (calls == 1) throw RuntimeException("boom") else reading })
        WeatherPoll.nudge()
        withTimeoutOrNull(300) { p.run() }
        assertEquals(reading, WeatherPoll.latest)
    }

    @Test fun `a nudge buffered while dark does not also fire the moment the window wakes`() = runBlocking {
        PanelAwake.setDozing(true)
        WeatherPoll.nudge()
        var fetched = 0
        val p = poll(fetch = { fetched++; reading })
        launch { delay(100); PanelAwake.setDozing(false) }
        withTimeoutOrNull(400) { p.run() }
        assertEquals(1, fetched)
    }

    @Test fun `end to end against a mock Open-Meteo`() = runBlocking {
        val server = MockWebServer(); server.start()
        try {
            server.enqueue(MockResponse().setBody("""{"current":{"temperature_2m":9.5,"weather_code":3,"is_day":0}}"""))
            val api = WeatherApi(OkHttpClient(), forecastUrl = server.url("/"), geocodeUrl = server.url("/"))
            var told: WeatherReading? = null
            poll(fetch = { api.current(it.latitude, it.longitude, it.label, 7L) }, onReading = { told = it }).tick()
            assertEquals(9.5f, told!!.temperatureC, 0.001f)
            assertEquals(false, told!!.isDay)
        } finally { server.shutdown() }
    }
}
