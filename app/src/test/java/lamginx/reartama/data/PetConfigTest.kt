package lamginx.reartama.data

import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class PetConfigTest {
    @Test fun `round trips through json`() {
        val config = PetConfig(weatherCity = "Leeds", temperatureUnit = TemperatureUnit.F, rearBrightness = 120)
        val json = Json.encodeToString(config)
        assertEquals(config, Json.decodeFromString<PetConfig>(json))
    }

    @Test fun `defaults are C and no city`() {
        val config = PetConfig()
        assertNull(config.weatherCity)
        assertEquals(TemperatureUnit.C, config.temperatureUnit)
        assertNull(config.rearBrightness)
    }

    @Test fun `fix fields round trip`() {
        val config = PetConfig(lastFixLat = 53.8, lastFixLon = -1.55)
        assertEquals(config, Json.decodeFromString<PetConfig>(Json.encodeToString(config)))
    }

    @Test fun `old json without the fix fields still loads`() {
        val config = Json { ignoreUnknownKeys = true }
            .decodeFromString<PetConfig>("""{"weatherCity":"Leeds","temperatureUnit":"F","rearBrightness":120}""")
        assertEquals("Leeds", config.weatherCity)
        assertNull(config.lastFixLat); assertNull(config.lastFixLon)
        assertEquals(PetConfig.UI_SCALE_DEFAULT, config.rearUiScale)
        assertEquals(true, config.showOnBack)
    }

    @Test fun `removed from back round trips`() {
        val config = PetConfig(showOnBack = false)
        assertEquals(config, Json.decodeFromString<PetConfig>(Json.encodeToString(config)))
    }

    @Test fun `the viewfinder defaults to the 3 to 4 photo band, fitted`() {
        val config = PetConfig()
        assertEquals(0.134f to 0.753f, config.viewfinderBand())
        assertEquals(false, config.viewfinderFill)
    }

    @Test fun `a viewfinder band round trips`() {
        val config = PetConfig(viewfinderTop = 0.2f, viewfinderBottom = 0.9f, viewfinderFill = true)
        val back = Json.decodeFromString<PetConfig>(Json.encodeToString(config))
        assertEquals(config, back)
        assertEquals(0.2f to 0.9f, back.viewfinderBand())
    }

    @Test fun `a band that is not one reads as the default`() {
        val default = PetConfig.VIEWFINDER_TOP_DEFAULT to PetConfig.VIEWFINDER_BOTTOM_DEFAULT
        assertEquals(default, PetConfig(viewfinderTop = 0.8f, viewfinderBottom = 0.3f).viewfinderBand())
        assertEquals(default, PetConfig(viewfinderTop = 0.5f, viewfinderBottom = 0.52f).viewfinderBand())
        assertEquals(default, PetConfig(viewfinderTop = -0.1f, viewfinderBottom = 0.5f).viewfinderBand())
        assertEquals(default, PetConfig(viewfinderTop = 0.1f, viewfinderBottom = 1.2f).viewfinderBand())
        assertEquals(default, PetConfig(viewfinderTop = Float.NaN, viewfinderBottom = 0.5f).viewfinderBand())
    }

    @Test fun `ui scale round trips and is clamped`() {
        val config = PetConfig(rearUiScale = 1.8f)
        assertEquals(config, Json.decodeFromString<PetConfig>(Json.encodeToString(config)))
        assertEquals(1.0f, PetConfig.clampUiScale(0.2f))
        assertEquals(2.5f, PetConfig.clampUiScale(9f))
        assertEquals(PetConfig.UI_SCALE_DEFAULT, PetConfig.clampUiScale(Float.NaN))
    }
}
