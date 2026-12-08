package lamginx.reartama.rear

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.net.wifi.WifiInfo
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.telephony.SignalStrength
import android.telephony.TelephonyCallback
import android.telephony.TelephonyManager
import android.util.Log
import lamginx.reartama.data.ConfigStore
import lamginx.reartama.data.WeatherReading

/**
 * The phone's Wi-Fi, cellular and airplane state plus the latest weather, as one [PhoneState].
 * Event-driven, and listening only between [start] and [stop] (the activity's started window).
 * Changes are coalesced for [DEBOUNCE_MS]; [current] always holds the whole state for a re-push.
 *
 * No READ_PHONE_STATE: [TelephonyCallback.SignalStrengthsListener] needs none, so service state is
 * not read; "no service" is inferred from the signal having no cell measurements, and airplane
 * mode from the setting.
 */
class PhoneStateSource(
    private val context: Context,
    private val onChange: (PhoneState) -> Unit,
    private val now: () -> Long = System::currentTimeMillis,
) {
    private val main = Handler(Looper.getMainLooper())
    private val connectivity = context.getSystemService(ConnectivityManager::class.java)
    private val telephony = context.getSystemService(TelephonyManager::class.java)

    private var wifi = -1
    private var cell = -1
    private var airplane = false
    private var reading: WeatherReading? = null
    private var unit = "C"
    private var running = false
    private var lastSent: PhoneState? = null

    @Volatile
    var current: PhoneState = PhoneState.EMPTY
        private set

    private val wifiCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onCapabilitiesChanged(network: Network, caps: NetworkCapabilities) {
            val info = caps.transportInfo as? WifiInfo
            wifi = if (info == null || info.rssi <= UNKNOWN_RSSI) 0 else PhoneState.wifiLevel(info.rssi)
            changed()
        }

        override fun onLost(network: Network) {
            wifi = -1
            changed()
        }
    }

    private val cellCallback = object : TelephonyCallback(), TelephonyCallback.SignalStrengthsListener {
        override fun onSignalStrengthsChanged(signalStrength: SignalStrength) {
            cell = PhoneState.cellLevel(signalStrength.level, signalStrength.cellSignalStrengths.isNotEmpty())
            changed()
        }
    }

    private val airplaneReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            airplane = readAirplane()
            changed()
        }
    }

    fun start() {
        if (running) return
        running = true
        airplane = readAirplane()
        unit = ConfigStore.load(context).temperatureUnit.name
        runCatching {
            connectivity.registerNetworkCallback(
                NetworkRequest.Builder().addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(),
                wifiCallback,
                main,
            )
        }.onFailure { Log.w(TAG, "wifi callback failed: ${it.message}") }
        runCatching { telephony.registerTelephonyCallback(context.mainExecutor, cellCallback) }
            .onFailure { Log.w(TAG, "telephony callback failed: ${it.message}") }
        context.registerReceiver(airplaneReceiver, IntentFilter(Intent.ACTION_AIRPLANE_MODE_CHANGED), Context.RECEIVER_NOT_EXPORTED)
        publish()
    }

    fun stop() {
        if (!running) return
        running = false
        main.removeCallbacks(emit)
        runCatching { connectivity.unregisterNetworkCallback(wifiCallback) }
        runCatching { telephony.unregisterTelephonyCallback(cellCallback) }
        runCatching { context.unregisterReceiver(airplaneReceiver) }
        // The next start re-learns each of these; stale levels would otherwise show for a moment.
        wifi = -1
        cell = -1
    }

    /** The weather broadcast from PetService: [json] is [WeatherReading.toJson]. */
    fun setWeather(json: String?) {
        reading = PhoneState.parseReading(json) ?: reading
        changed()
    }

    private fun readAirplane(): Boolean =
        Settings.Global.getInt(context.contentResolver, Settings.Global.AIRPLANE_MODE_ON, 0) != 0

    private fun publish() {
        current = PhoneState.compose(wifi, cell, airplane, reading, now(), unit)
    }

    private fun changed() {
        publish()
        if (!running) return
        main.removeCallbacks(emit)
        main.postDelayed(emit, DEBOUNCE_MS)
    }

    private val emit = Runnable {
        publish()
        if (current != lastSent) {
            lastSent = current
            onChange(current)
        }
    }

    /** Sends the full state again, whether or not it changed: for a freshly loaded page. */
    fun resend() {
        publish()
        lastSent = current
        onChange(current)
    }

    companion object {
        private const val TAG = "ReartamaPhoneState"
        const val DEBOUNCE_MS = 500L

        /** WifiInfo reports -127 for an RSSI it does not know. */
        private const val UNKNOWN_RSSI = -127
    }
}
