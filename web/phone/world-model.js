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

    /**
     * The hands of the clinic's analog wall clock as [x, y] pixels of its 8x8 face, from the hub outwards.
     * The hub is the corner shared by the four middle pixels; each hand is sampled once per pixel of length.
     */
    function wallClockHands(date) {
        const m = date.getMinutes();
        const hand = (turn, length) => {
            // rounded so the quarter hours land on exact rows and columns
            const s = Math.round(Math.sin(turn * 2 * Math.PI) * 1e6) / 1e6;
            const c = Math.round(Math.cos(turn * 2 * Math.PI) * 1e6) / 1e6;
            const px = [];
            for (let r = 0.5; r < length; r++) {
                const p = [Math.floor(4 + s * r), Math.floor(4 - c * r)];
                const last = px[px.length - 1];
                if (!last || last[0] !== p[0] || last[1] !== p[1]) px.push(p);
            }
            return px;
        };
        return { minute: hand(m / 60, 4), hour: hand(((date.getHours() % 12) + m / 60) / 12, 2) };
    }

    /** The battery line: percent text, or "--" while unknown. */
    const batteryText = (pct) => (isNum(pct) && pct >= 0 && pct <= 100 ? (pct === 100 ? '100' : pct + '%') : '--');

    /** The wall calendar's three lines. Vietnamese: "TH3" is tháng 3 (T10-T12 to fit), "T2" thứ hai, "CN" chủ nhật. */
    function calendarText(date, lang) {
        const m = date.getMonth();
        const d = date.getDay();
        if (lang === 'vi') return { day: String(date.getDate()), month: (m < 9 ? 'TH' : 'T') + (m + 1), weekday: d === 0 ? 'CN' : 'T' + (d + 1) };
        return { day: String(date.getDate()), month: MONTHS[m], weekday: WEEKDAYS[d] };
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
    const PLAY_X = 51;
    // The lens bump ends at about art x 46 and the notification carousel bubbles beside it at about art x 55, so a finger can't land
    // flush against them: tappable objects (camera, switch) start at TAP_SAFE_X, everything else (wall objects,
    // router, radio, table, shelves) at ITEM_SAFE_X, which keeps a visible gap from the bubbles.
    const TAP_SAFE_X = 64;
    const ITEM_SAFE_X = 60;
    const DEFAULT_LAYOUT = {
        calendar: [60, 2], clock: [78, 2], weather: [78, 21], thermometer: [101, 2], camera: [121, 4],
        router: [146, 50], radio: [146, 28], switch: [64, 31],
    };
    // 02 (the main room): the bed stands under the window (art x 94..145). Left of it the bedside table carries the
    // clock, with the calendar on the wall above and the light switch by the corner next to the door; the camera
    // shelf hangs between calendar and window with the weather picture under it, the thermometer plate above the clock.
    const LAYOUTS = {
        '02.png': { calendar: [66, 2], camera: [86, 1], thermometer: [80, 29], weather: [94, 25], clock: [70, 36], table: [70, 54], switch: [66, 29] },
        // The other homes: wall objects on plain wall, sky or wallpaper, clear of each room's window, mirror, picture
        // and focal furniture; router and radio stand on the room's own shelves, cabinets, floor or furniture
        // (radio on the router when they share the floor). `shelves` ([x, y, w], y = plank top) are wall shelves
        // drawn in the room's colours where the art has none.
        // 03: calendar left of the oval mirror with the switch between it and the sofa's back, clock right of the
        // mirror; radio and router on the sideboard (top y 41) under the thermometer, weather and camera.
        '03.png': { calendar: [60, 3], clock: [108, 2], weather: [114, 21], thermometer: [85, 0], camera: [140, 6], switch: [78, 22], radio: [130, 25], router: [146, 29] },
        // 04 (princess): bookcase and door in the lens strip, sofa under the window (x77..123), dresser at x121..160
        // (top y44) carrying the clock and the router with the radio on it; calendar on the left wall above the sofa,
        // weather picture by the window's arch, camera, switch and thermometer on the wall above the dresser.
        '04.png': { calendar: [60, 0], thermometer: [144, 0], clock: [122, 26], radio: [145, 16], router: [145, 32], camera: [124, 2], weather: [76, 2], switch: [150, 8] },
        '05.png': { camera: [126, 0], clock: [60, 28], switch: [129, 24], calendar: [60, 1], thermometer: [149, 0], weather: [149, 7], radio: [145, 18], router: [143, 39] },
        '06.png': { calendar: [60, 12], thermometer: [78, 14], weather: [91, 14], clock: [108, 2], camera: [106, 24], switch: [76, 30], router: [127, 36], radio: [146, 15] },
        '07.png': { calendar: [99, 4], clock: [116, 5], weather: [134, 25], thermometer: [117, 27], camera: [142, 4], switch: [93, 31], radio: [60, 22], router: [60, 38] },
        '08.png': { thermometer: [60, 3], weather: [61, 12], clock: [74, 2], switch: [91, 30], calendar: [116, 1], camera: [136, 4], radio: [120, 27], router: [139, 31] },
        // 10 (line-art room): the watcher pillar stands at the left corner (x 64) and its beam crosses the top right,
        // so wall items sit left of the beam; radio and router on the sideboard; switch beside the corner.
        '10.png': { calendar: [74, 2], camera: [94, 2], weather: [117, 13], clock: [90, 30], switch: [78, 33], thermometer: [74, 44], radio: [112, 26], router: [128, 30] },
        'c_01.png': { calendar: [74, 2], clock: [92, 2], weather: [108, 22], thermometer: [94, 22], camera: [140, 4], switch: [74, 34], radio: [122, 28], router: [139, 32] },
        'ex_01.png': { calendar: [111, 1], clock: [127, 2], thermometer: [149, 1], weather: [150, 8], switch: [104, 36], camera: [112, 35], radio: [145, 20], router: [145, 36] },
        'ex_01_fs.png': { calendar: [111, 1], clock: [127, 2], thermometer: [149, 1], weather: [150, 8], switch: [104, 36], camera: [112, 35], radio: [145, 20], router: [145, 36] },
        'cc_01.png': { calendar: [61, 3], clock: [80, 3], thermometer: [84, 23], camera: [104, 8], weather: [62, 35], switch: [65, 48], radio: [145, 30], router: [145, 50] },
        // cc_02 (seafloor): rock ledge, kelp and jellyfish lamp by the glass wall; wall objects float in open water
        // above the kelp, radio and router stand on the sunken treasure chest (lid top y 45) on the right.
        'cc_02.png': { calendar: [62, 1], clock: [82, 1], weather: [108, 4], thermometer: [122, 6], camera: [140, 3], switch: [66, 30], radio: [114, 29], router: [131, 33] },
        'cc_03.png': { calendar: [145, 0], clock: [120, 2], weather: [102, 25], thermometer: [115, 27], camera: [99, 2], switch: [64, 40], radio: [128, 23], router: [145, 27] },
        'cc_04.png': { calendar: [80, 6], clock: [98, 6], camera: [126, 6], weather: [148, 4], thermometer: [103, 28], switch: [66, 41], radio: [145, 17], router: [145, 33] },
        'cc_05.png': { calendar: [146, 2], clock: [60, 1], camera: [85, 3], weather: [130, 4], thermometer: [129, 21], switch: [71, 32], radio: [145, 33], router: [128, 37] },
        // cc_06 (car city): wall objects on the green highway sign (x 62..136, y 1..38), switch on its left post,
        // radio and router on the parking tower's top (y 28) and middle (y 46) decks at the right.
        'cc_06.png': { calendar: [66, 6], clock: [84, 4], weather: [86, 24], thermometer: [99, 26], camera: [112, 6], switch: [64, 44], radio: [146, 12], router: [146, 34] },
        'cc_07.png': { camera: [66, 12], switch: [68, 36], calendar: [112, 4], clock: [131, 3], weather: [130, 25], thermometer: [129, 39], radio: [145, 22], router: [145, 38] },
        // cc_08 (mushroom house): round window and sofa by the lens strip, round door (x 68..92) with camera and
        // weather above it and the switch beside it; clock over the mushroom plant; radio on router on the dresser (top y 45).
        'cc_08.png': { camera: [66, 2], weather: [87, 4], switch: [95, 38], clock: [99, 3], calendar: [123, 2], thermometer: [141, 6], radio: [145, 17], router: [145, 33] },
        'cc_09.png': { clock: [63, 4], weather: [68, 22], calendar: [89, 4], camera: [112, 4], thermometer: [114, 25], switch: [64, 50], radio: [140, 17], router: [140, 33] },
    };
    const fileOf = (src) => String(src || '').split('?')[0].split('/').pop();
    // An empty (furnishable) room has none of the furniture the router and radio stand on, so each gets a wall shelf.
    function layoutFor(src) {
        const L = Object.assign({}, DEFAULT_LAYOUT, LAYOUTS[fileOf(src)] || {});
        if (String(src || '').includes('/furnishable/')) {
            // Router and radio placed on furniture in the middle of the room move to the right-hand wall.
            if (L.router[0] < 145 || L.radio[0] < 145) {
                const top = L.camera[0] + SIZES.camera[0] > 145 ? L.camera[1] + 30 : 30;
                L.radio = [146, top];
                L.router = [146, top + 16];
            }
            const under = (k) => [L[k][0] - 1, L[k][1] + SIZES[k][1], SIZES[k][0] + 2];
            const stacked = L.radio[1] + SIZES.radio[1] === L.router[1] && Math.abs(L.radio[0] - L.router[0]) < 4;
            L.shelves = (stacked ? [under('router')] : [under('radio'), under('router')])
                .map(([x, y, w]) => [Math.max(ITEM_SAFE_X, x), y, Math.min(w, 162 - Math.max(ITEM_SAFE_X, x))]);
        }
        return L;
    }

    // Room objects take each home's own colours so they read as part of its art: the sprites' outline,
    // wood, frame and accent colours (the keys, as drawn in web/phone/img and room.js) are swapped for
    // colours sampled from the background. `mono` reduces everything to black and white (the line-art room).
    const SKIN_KEYS = { ink: '3a2a3e', wood: 'b0773c', woodDark: '7a4a24', frame: '004170', accent: 'd8434b', plate: '2f3342' };
    const SKINS = {
        '03.png': { ink: '8c462f', wood: 'f1af93', woodDark: 'd08b6f', frame: '894b34', accent: 'ef8c70', plate: '894b34' },
        '04.png': { ink: '7f005f', wood: 'f9af72', woodDark: 'f98a2f', frame: 'cd0098', accent: 'ff00be', plate: 'cd0098' },
        '05.png': { ink: '040059', wood: '8e48e1', woodDark: '3b008e', frame: '3300ff', accent: 'ee32ff', plate: '3b008e' },
        '06.png': { ink: '7885ff', wood: 'a2b2ff', woodDark: '7e84c6', frame: '7e84c6', accent: 'fe7d91', plate: '7e84c6' },
        '07.png': { ink: '351c14', wood: '6b3a2a', woodDark: '432319', frame: '5e3324', accent: '9e4b18', plate: '432319' },
        '08.png': { ink: '1d2256', wood: '5e4297', woodDark: '39163b', frame: '55beac', accent: 'd24393', plate: '39163b' },
        '10.png': { mono: true },
        'c_01.png': { ink: '2e222f', wood: 'cd683d', woodDark: 'a45331', frame: '2e222f', accent: 'e24751', plate: '2e222f' },
        'ex_01.png': { ink: 'e0a098', wood: 'fcd5ce', woodDark: 'f9a090', frame: 'f9a090', accent: 'f9a090', plate: 'f9a090' },
        'ex_01_fs.png': { ink: 'e0a098', wood: 'fcd5ce', woodDark: 'f9a090', frame: 'f9a090', accent: 'f9a090', plate: 'f9a090' },
        'cc_01.png': { ink: '182027', wood: '6d4b35', woodDark: '583e2e', frame: '3e556a', accent: 'd8434b', plate: '3e556a' },
        'cc_02.png': { ink: '547287', wood: 'eabd7d', woodDark: '7b6d4a', frame: '179b7c', accent: 'f94b85', plate: '547287' },
        'cc_03.png': { ink: '000000', wood: '591f22', woodDark: '1f1011', frame: '4d0808', accent: '760000', plate: '1f1011' },
        'cc_04.png': { ink: '2e222f', wood: '966c6c', woodDark: '5d2c40', frame: '753c54', accent: 'd7768c', plate: '5d2c40' },
        'cc_05.png': { ink: '2a202b', wood: '71df96', woodDark: '28ada8', frame: '7a3a9a', accent: 'ed6e79', plate: '7a3a9a' },
        'cc_06.png': { ink: '4f5060', wood: 'ffdc54', woodDark: 'd8bd5e', frame: '697576', accent: 'e38222', plate: '4f5060' },
        'cc_07.png': { ink: 'a85a1c', wood: 'f5a101', woodDark: 'c16821', frame: 'c06720', accent: 'f8887d', plate: 'c06720' },
        'cc_08.png': { ink: '2e222f', wood: '924832', woodDark: '57121a', frame: '5e4618', accent: 'ae2334', plate: '57121a' },
        'cc_09.png': { ink: '483423', wood: 'cf6640', woodDark: '85391b', frame: '85391b', accent: 'd22e23', plate: '483423' },
    };
    /** Colour swaps for a background as { 'rrggbb': 'rrggbb' }, or { mono: true }; null keeps the sprites as drawn. */
    function skinFor(src) {
        const s = SKINS[fileOf(src)];
        if (!s) return null;
        if (s.mono) return { mono: true };
        const map = {};
        for (const [k, from] of Object.entries(SKIN_KEYS)) if (s[k]) map[from] = s[k];
        return map;
    }

    const api = { SIZES, PLAY_X, TAP_SAFE_X, ITEM_SAFE_X, DEFAULT_LAYOUT, LAYOUTS, SKINS, SKIN_KEYS, layoutFor, skinFor, wifiLeds, wifiOff, cellBars, cellGlyph, clockDigits, wallClockHands, batteryText, calendarText, thermoFill, tempLabel, skyFor };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.WorldModel = api;
})();
