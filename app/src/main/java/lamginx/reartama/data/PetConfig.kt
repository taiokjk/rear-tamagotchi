package lamginx.reartama.data

import kotlinx.serialization.Serializable

/**
 * What the user chooses on the front screen.
 *
 * @param weatherCity null means "use the phone's coarse location"
 * @param rearBrightness null means "leave the rear display's brightness alone"
 */
@Serializable
data class PetConfig(
    val weatherCity: String? = null,
    val temperatureUnit: TemperatureUnit = TemperatureUnit.C,
    val rearBrightness: Int? = null,
)
