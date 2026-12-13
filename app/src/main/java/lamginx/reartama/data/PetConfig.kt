package lamginx.reartama.data

import kotlinx.serialization.Serializable

/**
 * What the user chooses on the front screen.
 *
 * @param weatherCity null means "use the phone's coarse location"
 * @param rearBrightness null means "leave the rear display's brightness alone"
 * @param lastFixLat the phone's last coarse fix, taken by the front app while it was in the
 *   foreground (a background service cannot read location); used when no city is typed
 * @param rearUiScale rear-display px per CSS px for the game's menus and popups (the game art
 *   keeps its own integer scale); clamped to [UI_SCALE_MIN]..[UI_SCALE_MAX]
 */
@Serializable
data class PetConfig(
    val weatherCity: String? = null,
    val temperatureUnit: TemperatureUnit = TemperatureUnit.C,
    val rearBrightness: Int? = null,
    /** HyperOS's automatic rear brightness; [rearBrightness] applies only when this is off. */
    val rearBrightnessAuto: Boolean = true,
    val lastFixLat: Double? = null,
    val lastFixLon: Double? = null,
    val rearUiScale: Float = UI_SCALE_DEFAULT,
    /** False after "Remove from back": boot and task removal then leave the rear alone. */
    val showOnBack: Boolean = true,
) {
    companion object {
        const val UI_SCALE_MIN = 1.0f
        const val UI_SCALE_MAX = 2.5f
        const val UI_SCALE_STEP = 0.1f
        const val UI_SCALE_DEFAULT = 1.5f

        fun clampUiScale(v: Float): Float = if (v.isNaN()) UI_SCALE_DEFAULT else v.coerceIn(UI_SCALE_MIN, UI_SCALE_MAX)
    }
}
