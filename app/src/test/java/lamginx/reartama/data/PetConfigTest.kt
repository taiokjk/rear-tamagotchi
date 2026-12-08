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
}
