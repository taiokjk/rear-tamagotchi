// Receives the phone's state from Android (PhoneWorld.onState(<json object>)). The whole state
// arrives on every push, so the latest call is always complete. It is validated here rather than
// trusted: anything out of range falls back to "unknown" and the room draws that.
window.PhoneWorld = window.PhoneWorld || {};

(() => {
    const WEATHER = ['clear', 'cloudy', 'fog', 'rain', 'snow', 'storm'];
    const DEFAULT = { wifiLevel: -1, cellLevel: -1, airplane: false, weather: null, tempC: null, unit: 'C', batteryPct: -1, charging: false };

    const int = (v, lo, hi, fallback) => (Number.isInteger(v) && v >= lo && v <= hi ? v : fallback);

    function normalize(raw) {
        const s = raw && typeof raw === 'object' ? raw : {};
        return {
            wifiLevel: int(s.wifiLevel, 0, 3, -1),
            cellLevel: int(s.cellLevel, 0, 4, -1),
            airplane: s.airplane === true,
            weather: WEATHER.includes(s.weather) ? s.weather : null,
            tempC: typeof s.tempC === 'number' && Number.isFinite(s.tempC) ? s.tempC : null,
            unit: s.unit === 'F' ? 'F' : 'C',
            batteryPct: int(s.batteryPct, 0, 100, -1),
            charging: s.charging === true,
        };
    }

    const listeners = [];
    PhoneWorld.state = Object.assign({}, DEFAULT);

    PhoneWorld.onState = (raw) => {
        PhoneWorld.state = normalize(raw);
        for (const fn of listeners) {
            try { fn(PhoneWorld.state); } catch (e) { console.warn('state listener failed', e); }
        }
    };

    /** Calls fn now with the current state, then on every push. */
    PhoneWorld.onStateChange = (fn) => {
        listeners.push(fn);
        try { fn(PhoneWorld.state); } catch (e) { console.warn('state listener failed', e); }
    };

    if (typeof module !== 'undefined' && module.exports) module.exports = { normalize, DEFAULT };
})();
