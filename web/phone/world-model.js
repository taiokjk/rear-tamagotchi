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

    /** The digits the clock shows. 12-hour has no leading zero and 12 for midnight and noon. */
    function clockDigits(date, h12) {
        const h = date.getHours();
        const hh = h12 ? h % 12 || 12 : h;
        return { hh: h12 ? String(hh) : String(hh).padStart(2, '0'), mm: String(date.getMinutes()).padStart(2, '0') };
    }

    /** The battery line: percent text, or "--" while unknown. */
    const batteryText = (pct) => (isNum(pct) && pct >= 0 && pct <= 100 ? (pct === 100 ? '100' : pct + '%') : '--');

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
    // background's file name. Everything lies in the play area (art x 51..161) above the furniture; the camera and the light
    // switch, the tappable ones, stay far above the rear display's untouchable bottom band.
    const SIZES = {
        calendar: [16, 26], clock: [22, 18], weather: [11, 11], thermometer: [13, 7], camera: [18, 13],
        router: [16, 12], radio: [16, 16], table: [22, 13], switch: [5, 7],
    };
    const DEFAULT_LAYOUT = {
        calendar: [53, 2], clock: [70, 2], weather: [70, 21], thermometer: [95, 2], camera: [121, 4],
        router: [146, 50], radio: [146, 28], switch: [58, 31],
    };
    // 02 (the main room): the bed stands under the window (art x 94..145). Left of it the bedside table carries the
    // clock, with the calendar on the wall above and the light switch by the corner next to the door; the camera
    // shelf hangs between calendar and window with the weather picture under it, the thermometer plate above the clock.
    const LAYOUTS = {
        '02.png': { calendar: [66, 2], camera: [86, 1], thermometer: [80, 29], weather: [94, 25], clock: [70, 36], table: [70, 54], switch: [66, 29] },
        '03.png': { calendar: [59, 2], clock: [76, 2], weather: [76, 21], thermometer: [101, 2], camera: [127, 2], switch: [64, 31] },
        '07.png': { calendar: [67, 3], clock: [84, 3], weather: [84, 22], thermometer: [107, 3], camera: [126, 3], switch: [72, 32] },
        '08.png': { calendar: [55, 3], clock: [72, 3], weather: [72, 22], thermometer: [97, 3], camera: [125, 12], switch: [60, 32] },
    };
    const fileOf = (src) => String(src || '').split('/').pop();
    const layoutFor = (src) => Object.assign({}, DEFAULT_LAYOUT, LAYOUTS[fileOf(src)] || {});

    const api = { SIZES, DEFAULT_LAYOUT, LAYOUTS, layoutFor, wifiLeds, wifiOff, cellBars, cellGlyph, clockDigits, batteryText, calendarText, thermoFill, tempLabel, skyFor };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.WorldModel = api;
})();
