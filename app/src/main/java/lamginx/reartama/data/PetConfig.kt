package lamginx.reartama.data

import kotlinx.serialization.Serializable

/**
 * What the user chooses on the front screen.
 *
 * @param weatherCity null means "use the phone's coarse location"
 * @param rearBrightness null means "leave the rear display's brightness alone"
 * @param lastFixLat the phone's last coarse fix, taken by the front app while it was in the
 *   foreground (a background service cannot read location); used when no city is typed
 */
@Serializable
data class PetConfig(
    val weatherCity: String? = null,
    val temperatureUnit: TemperatureUnit = TemperatureUnit.C,
    val rearBrightness: Int? = null,
    val lastFixLat: Double? = null,
    val lastFixLon: Double? = null,
    val lastFixAt: Long? = null,
)
