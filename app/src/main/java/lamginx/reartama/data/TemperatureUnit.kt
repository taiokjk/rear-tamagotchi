package lamginx.reartama.data

import kotlinx.serialization.Serializable

/** Celsius or Fahrenheit for the weather shown in the scene. */
@Serializable
enum class TemperatureUnit { C, F }
