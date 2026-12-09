package lamginx.reartama.rear

import lamginx.reartama.data.WeatherReading

/** The two timer calls the tracker needs, so tests can drive time by hand. */
interface PhoneTimer {
    fun postDelayed(r: Runnable, delayMs: Long)
    fun remove(r: Runnable)
}

/**
 * The decision logic of [PhoneStateSource], free of Android: what the state is, when it is
 * emitted (debounced, de-duplicated against the last emission), and when stale weather lapses.
 */
class PhoneStateTracker(
    private val timer: PhoneTimer,
    private val now: () -> Long,
    private val onChange: (PhoneState) -> Unit,
) {
    private var wifi = -1
    private var wifiNetwork: Any? = null
    private var cell = -1
    private var airplane = false
    private var reading: WeatherReading? = null
    private var unit = "C"
    private var battery = -1
    private var charging = false
    val currentUnit: String get() = unit
    private var running = false
    private var lastSent: PhoneState? = null

    @Volatile
    var current: PhoneState = PhoneState.EMPTY
        private set

    private val emit = Runnable {
        publish()
        if (current != lastSent) {
            lastSent = current
            onChange(current)
        }
    }

    private val expire = Runnable { changed() }

    fun start(airplane: Boolean, unit: String = this.unit) {
        if (running) return
        running = true
        this.airplane = airplane
        this.unit = unit
        // Callbacks that find nothing say nothing, so what was learned before the stop is gone;
        // schedule an emission, which de-duplicates against what the page already has.
        changed()
    }

    fun stop() {
        if (!running) return
        running = false
        timer.remove(emit)
        timer.remove(expire)
        wifi = -1
        wifiNetwork = null
        cell = -1
        battery = -1
        charging = false
    }

    fun onWifi(network: Any, level: Int) {
        wifiNetwork = network
        wifi = level
        changed()
    }

    /** Only the network being tracked going away means Wi-Fi is gone; a handover's old network does not. */
    fun onWifiLost(network: Any) {
        if (network != wifiNetwork) return
        wifiNetwork = null
        wifi = -1
        changed()
    }

    fun onCell(level: Int) {
        cell = level
        changed()
    }

    fun onAirplane(on: Boolean) {
        airplane = on
        changed()
    }

    fun onBattery(pct: Int, charging: Boolean) {
        battery = pct
        this.charging = charging
        changed()
    }

    fun setWeather(r: WeatherReading?) {
        if (r != null) reading = r
        changed()
    }

    /** The unit arrives with each weather broadcast; [PhoneState.parseUnit] has already vetted it. */
    fun setUnit(u: String) {
        unit = u
        changed()
    }

    /** Sends the full state again, changed or not: for a freshly loaded page. */
    fun resend() {
        publish()
        lastSent = current
        onChange(current)
    }

    private fun publish() {
        current = PhoneState.compose(wifi, cell, airplane, reading, now(), unit, battery, charging)
    }

    private fun changed() {
        publish()
        if (!running) return
        timer.remove(emit)
        timer.postDelayed(emit, DEBOUNCE_MS)
        timer.remove(expire)
        reading?.takeIf { it.isFresh(now()) }?.let {
            timer.postDelayed(expire, it.fetchedAt + WeatherReading.MAX_AGE_MS + 1 - now())
        }
    }

    companion object {
        const val DEBOUNCE_MS = 500L
    }
}
