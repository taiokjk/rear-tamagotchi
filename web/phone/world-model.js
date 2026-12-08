// Pure mapping from the phone's state to what the pet's room shows. No DOM and no Tamaweb here,
// so it can be tested in node; room.js does the drawing.
(() => {
    const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
    const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

    const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
    const WEEKDAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];

    const SKIES = {
        storm: { effect: 'rain', hidden: false, flash: true, clouds: true },
        rain: { effect: 'rain', hidden: false, flash: false, clouds: true },
        snow: { effect: 'snow', hidden: false, flash: false, clouds: true },
        cloudy: { effect: null, hidden: true, flash: false, clouds: true },
        fog: { effect: null, hidden: true, flash: false, clouds: true },
        clear: { effect: null, hidden: true, flash: false, clouds: false },
    };

    /** Lit router LEDs, 0..3. Unknown (-1) reads as none. */
    const wifiLeds = (level) => (isNum(level) ? clamp(Math.trunc(level), 0, 3) : 0);
    const wifiOff = (level) => !(isNum(level) && level >= 0);
    const cellBars = (level) => (isNum(level) ? clamp(Math.trunc(level), 0, 4) : 0);

    function cellGlyph(state) {
        if (state && state.airplane) return 'plane';
        if (!state || !isNum(state.cellLevel) || state.cellLevel < 0) return 'x';
        return 'bars';
    }

    function clockHands(date) {
        const h = date.getHours() % 12;
        const m = date.getMinutes();
        return { hourDeg: h * 30 + m * 0.5, minuteDeg: m * 6 };
    }

    function calendarText(date) {
        return { day: String(date.getDate()), month: MONTHS[date.getMonth()], weekday: WEEKDAYS[date.getDay()] };
    }

    /** -10 C is an empty tube, 40 C a full one. */
    const thermoFill = (tempC) => (isNum(tempC) ? clamp((tempC + 10) / 50, 0, 1) : 0);

    function tempLabel(tempC, unit) {
        if (!isNum(tempC)) return '--';
        const v = Math.round(unit === 'F' ? tempC * 1.8 + 32 : tempC);
        return (v === 0 ? 0 : v) + '°';
    }

    /** null leaves Tamaweb's own (seeded random) weather alone. */
    function skyFor(weather) {
        const s = Object.prototype.hasOwnProperty.call(SKIES, weather) ? SKIES[weather] : null;
        return s && Object.assign({}, s);
    }

    // Native size of each room object and where it sits (top-left) per home background, keyed by the
    // background's file name. Everything is on the wall above the furniture; the camera, the only
    // tappable one, stays far above the rear display's untouchable bottom band.
    const SIZES = {
        calendar: [17, 27], clock: [13, 13], weather: [13, 13], thermometer: [17, 24], camera: [18, 13],
        router: [16, 12], radio: [16, 16],
    };
    const DEFAULT_LAYOUT = {
        calendar: [2, 2], clock: [21, 2], weather: [21, 17], thermometer: [38, 2], camera: [70, 4],
        router: [78, 50], radio: [78, 66],
    };
    const LAYOUTS = {
        '03.png': { calendar: [8, 2], clock: [27, 2], weather: [27, 17], thermometer: [44, 2], camera: [76, 2] },
        '07.png': { calendar: [16, 3], clock: [42, 3], weather: [42, 18], thermometer: [56, 3], camera: [75, 3] },
        '08.png': { calendar: [4, 3], clock: [24, 3], weather: [24, 17], thermometer: [44, 3], camera: [74, 12] },
    };
    const fileOf = (src) => String(src || '').split('/').pop();
    const layoutFor = (src) => Object.assign({}, DEFAULT_LAYOUT, LAYOUTS[fileOf(src)] || {});

    const api = { SIZES, DEFAULT_LAYOUT, LAYOUTS, layoutFor, wifiLeds, wifiOff, cellBars, cellGlyph, clockHands, calendarText, thermoFill, tempLabel, skyFor };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.WorldModel = api;
})();
