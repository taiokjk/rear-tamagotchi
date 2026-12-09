package lamginx.reartama.rear

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.float
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.long
import kotlinx.serialization.json.put
import lamginx.reartama.data.Condition
import lamginx.reartama.data.WeatherReading

/**
 * Everything the scene shows of the phone's surroundings, as the page takes it. The one source of
 * truth: the whole of it is serialised for every push, because a push can be lost (page not yet
 * loaded, renderer rebuilt) and a delta could not be recovered.
 *
 * [wifiLevel] 0–3, or −1 when off or disconnected. [cellLevel] 0–4, or −1 for no service.
 * [weather] is a [weatherWord], or null when unknown or stale. [tempC] is always Celsius; [unit]
 * is only how the scene writes it. [batteryPct] is 0–100, or −1 when unknown.
 */
data class PhoneState(
    val wifiLevel: Int,
    val cellLevel: Int,
    val airplane: Boolean,
    val weather: String?,
    val tempC: Float?,
    val unit: String,
    val batteryPct: Int = -1,
    val charging: Boolean = false,
) {
    fun toJson(): String = buildJsonObject {
        put("wifiLevel", wifiLevel)
        put("cellLevel", cellLevel)
        put("airplane", airplane)
        put("weather", weather)
        put("tempC", tempC)
        put("unit", unit)
        put("batteryPct", batteryPct)
        put("charging", charging)
    }.toString()

    companion object {
        val EMPTY = PhoneState(-1, -1, false, null, null, "C", -1, false)

        fun weatherWord(c: Condition): String = when (c) {
            Condition.CLEAR_DAY, Condition.CLEAR_NIGHT -> "clear"
            Condition.PARTLY, Condition.OVERCAST -> "cloudy"
            Condition.FOG -> "fog"
            Condition.DRIZZLE, Condition.RAIN, Condition.SHOWERS -> "rain"
            Condition.SNOW -> "snow"
            Condition.THUNDER -> "storm"
        }

        /** A reading older than [WeatherReading.MAX_AGE_MS] (or none) says nothing: weather and temperature go together. */
        fun compose(
            wifiLevel: Int,
            cellLevel: Int,
            airplane: Boolean,
            reading: WeatherReading?,
            nowMs: Long,
            unit: String,
            batteryPct: Int = -1,
            charging: Boolean = false,
        ): PhoneState {
            val fresh = reading?.takeIf { it.isFresh(nowMs) }
            return PhoneState(
                wifiLevel = wifiLevel,
                cellLevel = cellLevel,
                airplane = airplane,
                weather = fresh?.let { weatherWord(it.condition) },
                tempC = fresh?.temperatureC,
                unit = if (unit == "F") "F" else "C",
                batteryPct = if (batteryPct in 0..100) batteryPct else -1,
                charging = charging,
            )
        }

        /** [BatteryManager.EXTRA_LEVEL] over [BatteryManager.EXTRA_SCALE] as a percentage; -1 when either is unusable. */
        fun batteryPercent(level: Int, scale: Int): Int =
            if (level < 0 || scale <= 0) -1 else (level * 100 / scale).coerceIn(0, 100)

        /** Wi-Fi RSSI (dBm) to 0–3: the platform's own linear scale over −100..−55 dBm, in four steps. */
        fun wifiLevel(rssiDbm: Int): Int {
            val min = -100
            val max = -55
            if (rssiDbm <= min) return 0
            if (rssiDbm >= max) return 3
            return (rssiDbm - min) * 3 / (max - min)
        }

        /** [SignalStrength.getLevel] (0–4) to the scene's scale; no cell measurements at all means no service. */
        fun cellLevel(platformLevel: Int, hasCellMeasurements: Boolean): Int =
            if (!hasCellMeasurements) -1 else platformLevel.coerceIn(0, 4)

        /**
         * Reads PetService's [WeatherReading.toJson]; anything malformed is null, never a crash.
         * The wire form carries the derived condition, not the WMO code, so a representative code
         * is chosen that derives the same condition again.
         */
        fun parseReading(json: String?): WeatherReading? {
            if (json == null) return null
            return runCatching {
                val o = Json.parseToJsonElement(json).jsonObject
                val condition = Condition.valueOf(o.getValue("condition").jsonPrimitive.content)
                WeatherReading(
                    temperatureC = o.getValue("tempC").jsonPrimitive.float,
                    code = codeFor(condition),
                    isDay = condition != Condition.CLEAR_NIGHT && o.getValue("isDay").jsonPrimitive.boolean,
                    place = "",
                    fetchedAt = o.getValue("fetchedAt").jsonPrimitive.long,
                )
            }.getOrNull()
        }

        /** The unit riding with the weather broadcast; anything but "C" or "F" keeps [previous]. */
        fun parseUnit(extra: String?, previous: String): String = if (extra == "C" || extra == "F") extra else previous

        private fun codeFor(c: Condition): Int = when (c) {
            Condition.CLEAR_DAY, Condition.CLEAR_NIGHT -> 0
            Condition.PARTLY -> 2
            Condition.OVERCAST -> 3
            Condition.FOG -> 45
            Condition.DRIZZLE -> 51
            Condition.RAIN -> 61
            Condition.SHOWERS -> 80
            Condition.SNOW -> 71
            Condition.THUNDER -> 95
        }
    }
}

