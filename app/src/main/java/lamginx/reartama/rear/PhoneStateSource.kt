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
import android.os.BatteryManager
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.telephony.SignalStrength
import android.telephony.TelephonyCallback
import android.telephony.TelephonyManager
import android.util.Log
import lamginx.reartama.data.WeatherReading

/**
 * The phone's Wi-Fi, cellular, airplane and battery state plus the latest weather, as one [PhoneState].
 * Event-driven, and listening only between [start] and [stop] (the activity's started window).
 * Changes are coalesced for [PhoneStateTracker.DEBOUNCE_MS]; [current] always holds the whole state for a re-push.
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

    private var running = false

    private val tracker = PhoneStateTracker(
        timer = object : PhoneTimer {
            override fun postDelayed(r: Runnable, delayMs: Long) { main.postDelayed(r, delayMs) }
            override fun remove(r: Runnable) = main.removeCallbacks(r)
        },
        now = now,
        onChange = onChange,
    )

    val current: PhoneState get() = tracker.current

    private val wifiCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onCapabilitiesChanged(network: Network, caps: NetworkCapabilities) {
            val info = caps.transportInfo as? WifiInfo
            tracker.onWifi(network, if (info == null || info.rssi <= UNKNOWN_RSSI) 0 else PhoneState.wifiLevel(info.rssi))
        }

        override fun onLost(network: Network) {
            tracker.onWifiLost(network)
        }
    }

    private val cellCallback = object : TelephonyCallback(), TelephonyCallback.SignalStrengthsListener {
        override fun onSignalStrengthsChanged(signalStrength: SignalStrength) {
            tracker.onCell(PhoneState.cellLevel(signalStrength.level, signalStrength.cellSignalStrengths.isNotEmpty()))
        }
    }

    private val airplaneReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            tracker.onAirplane(readAirplane())
        }
    }

    private val batteryReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            readBattery(intent)
        }
    }

    fun start() {
        if (running) return
        running = true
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
        val sticky = context.registerReceiver(batteryReceiver, IntentFilter(Intent.ACTION_BATTERY_CHANGED), Context.RECEIVER_NOT_EXPORTED)
        if (sticky != null) readBattery(sticky)
        tracker.start(readAirplane())
    }

    fun stop() {
        if (!running) return
        running = false
        tracker.stop()
        runCatching { connectivity.unregisterNetworkCallback(wifiCallback) }
        runCatching { telephony.unregisterTelephonyCallback(cellCallback) }
        runCatching { context.unregisterReceiver(airplaneReceiver) }
        runCatching { context.unregisterReceiver(batteryReceiver) }
    }

    /**
     * The weather broadcast from PetService: [json] is [WeatherReading.toJson]. [unit] is the user's
     * choice, carried here because this process cannot see the main process's preferences change.
     */
    fun setWeather(json: String?, unit: String?) {
        tracker.setUnit(PhoneState.parseUnit(unit, tracker.currentUnit))
        tracker.setWeather(PhoneState.parseReading(json))
    }

    private fun readBattery(intent: Intent) {
        val pct = PhoneState.batteryPercent(
            intent.getIntExtra(BatteryManager.EXTRA_LEVEL, -1),
            intent.getIntExtra(BatteryManager.EXTRA_SCALE, -1),
        )
        val status = intent.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
        val charging = status == BatteryManager.BATTERY_STATUS_CHARGING || status == BatteryManager.BATTERY_STATUS_FULL
        tracker.onBattery(pct, charging)
    }

    private fun readAirplane(): Boolean =
        Settings.Global.getInt(context.contentResolver, Settings.Global.AIRPLANE_MODE_ON, 0) != 0

    /** Sends the full state again, whether or not it changed: for a freshly loaded page. */
    fun resend() = tracker.resend()

    companion object {
        private const val TAG = "ReartamaPhoneState"

        /** WifiInfo reports -127 for an RSSI it does not know. */
        private const val UNKNOWN_RSSI = -127
    }
}
