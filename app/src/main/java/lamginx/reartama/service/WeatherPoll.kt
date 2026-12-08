package lamginx.reartama.service

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.location.LocationManager
import android.os.CancellationSignal
import android.util.Log
import lamginx.reartama.data.PetConfig
import lamginx.reartama.data.WeatherReading
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.isActive
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.coroutines.resume

/**
 * The weather clock: one reading every five minutes while the display is lit. Parks on
 * [PanelAwake] so a dark display costs nothing; [nudge] cuts the wait short after a settings
 * change. A bad tick is logged and skipped, never fatal to the loop.
 *
 * The fetch, geocode and location read are handed in as functions so the loop runs on the JVM
 * without a network or a LocationManager.
 */
class WeatherPoll(
    private val fetch: (Target) -> WeatherReading?,
    private val fix: suspend () -> Pair<Double, Double>?,
    private val geocode: (String) -> Target?,
    private val configNow: () -> PetConfig,
    private val onReading: (WeatherReading) -> Unit,
) {
    data class Target(val latitude: Double, val longitude: Double, val label: String)

    private var resolved: Pair<String, Target>? = null

    suspend fun run() {
        while (currentCoroutineContext().isActive) {
            // Checked before the gate: a nudge that piled up while dark is answered by the tick
            // this wake is about to run, so it must not also win the wait and buy a second reading.
            val wasDark = !PanelAwake.isAwake()
            PanelAwake.awaitAwake()
            if (wasDark) nudges.tryReceive()
            try {
                tick()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.e(TAG, "weather tick failed", e)
            }
            withTimeoutOrNull(WEATHER_MS) { nudges.receive() }
        }
    }

    suspend fun tick() {
        val target = target() ?: return
        // A failed fetch keeps the last reading: a stale fact beats a blank sky.
        val reading = fetch(target) ?: return
        latest = reading
        onReading(reading)
    }

    /**
     * The typed city (geocoded once, then remembered) or, when none is typed, the phone's
     * coarse fix. A typed city that does not resolve is no target: it must not silently report
     * the weather of somewhere else.
     */
    suspend fun target(): Target? {
        val city = configNow().weatherCity?.trim()?.takeIf { it.isNotEmpty() }
        if (city != null) {
            resolved?.takeIf { it.first == city }?.let { return it.second }
            val target = geocode(city) ?: return null
            resolved = city to target
            return target
        }
        val here = fix() ?: return null
        return Target(here.first, here.second, "Here")
    }

    companion object {
        private const val TAG = "ReartamaWeather"
        const val WEATHER_MS = 300_000L

        /** The last reading, for re-sending to a freshly placed window. Null until the first lands. */
        @Volatile var latest: WeatherReading? = null

        private val nudges = Channel<Unit>(Channel.CONFLATED)

        fun nudge() { nudges.trySend(Unit) }
    }
}

/**
 * The phone's coarse position, or null: no permission, no provider, or nothing within ten
 * seconds. The current fix is asked for first; the last known one is the fallback, because a
 * stale position is still the right city.
 */
fun deviceFix(context: Context): suspend () -> Pair<Double, Double>? = {
    val lm = context.getSystemService(LocationManager::class.java)
    val allowed = context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) ==
        PackageManager.PERMISSION_GRANTED
    if (lm == null || !allowed) null else try {
        val current = withTimeoutOrNull(10_000L) {
            suspendCancellableCoroutine { cont ->
                val signal = CancellationSignal()
                cont.invokeOnCancellation { signal.cancel() }
                lm.getCurrentLocation(LocationManager.FUSED_PROVIDER, signal, context.mainExecutor) { loc ->
                    if (cont.isActive) cont.resume(loc)
                }
            }
        }
        val loc = current ?: lm.getLastKnownLocation(LocationManager.FUSED_PROVIDER)
        loc?.let { it.latitude to it.longitude }
    } catch (e: SecurityException) {
        null
    } catch (e: IllegalArgumentException) {
        null   // the fused provider is missing on this device
    }
}
