const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const M = require('../phone/world-model.js');

test('wifiLeds maps the level to 0..3 lit LEDs, unknown to 0', () => {
    assert.strictEqual(M.wifiLeds(-1), 0);
    assert.strictEqual(M.wifiLeds(0), 0);
    assert.strictEqual(M.wifiLeds(2), 2);
    assert.strictEqual(M.wifiLeds(3), 3);
    assert.strictEqual(M.wifiLeds(9), 3);
    assert.strictEqual(M.wifiLeds(null), 0);
});

test('wifiOff is true only when there is no Wi-Fi at all', () => {
    assert.strictEqual(M.wifiOff(-1), true);
    assert.strictEqual(M.wifiOff(0), false);
    assert.strictEqual(M.wifiOff(3), false);
});

test('cellBars maps the level to 0..4 bars', () => {
    assert.strictEqual(M.cellBars(-1), 0);
    assert.strictEqual(M.cellBars(0), 0);
    assert.strictEqual(M.cellBars(3), 3);
    assert.strictEqual(M.cellBars(4), 4);
    assert.strictEqual(M.cellBars(7), 4);
});

test('cellGlyph: plane beats x beats bars', () => {
    assert.strictEqual(M.cellGlyph({ airplane: true }), 'plane');
    assert.strictEqual(M.cellGlyph({ airplane: true, cellLevel: 3 }), 'plane');
    assert.strictEqual(M.cellGlyph({ airplane: false, cellLevel: -1 }), 'x');
    assert.strictEqual(M.cellGlyph({ airplane: false, cellLevel: 2 }), 'bars');
    assert.strictEqual(M.cellGlyph({ airplane: false, cellLevel: 0 }), 'bars');
});

test('clockDigits: 24h by default, 12h without a leading zero', () => {
    assert.deepStrictEqual(M.clockDigits(new Date(2026, 11, 8, 3, 5)), { hh: '03', mm: '05' });
    assert.deepStrictEqual(M.clockDigits(new Date(2026, 11, 8, 15, 15)), { hh: '15', mm: '15' });
    assert.deepStrictEqual(M.clockDigits(new Date(2026, 11, 8, 0, 0), true), { hh: '12', mm: '00' });
    assert.deepStrictEqual(M.clockDigits(new Date(2026, 11, 8, 15, 15), true), { hh: '3', mm: '15' });
});

test('batteryText', () => {
    assert.strictEqual(M.batteryText(87), '87%');
    assert.strictEqual(M.batteryText(100), '100');
    assert.strictEqual(M.batteryText(0), '0%');
    assert.strictEqual(M.batteryText(-1), '--');
    assert.strictEqual(M.batteryText(null), '--');
});

test('calendarText', () => {
    assert.deepStrictEqual(M.calendarText(new Date(2026, 11, 8)), { day: '8', month: 'DEC', weekday: 'TUE' });
    assert.deepStrictEqual(M.calendarText(new Date(2027, 0, 31)), { day: '31', month: 'JAN', weekday: 'SUN' });
    assert.deepStrictEqual(M.calendarText(new Date(2026, 11, 8), 'en'), { day: '8', month: 'DEC', weekday: 'TUE' });
});

test('calendarText in Vietnamese', () => {
    assert.deepStrictEqual(M.calendarText(new Date(2026, 11, 19), 'vi'), { day: '19', month: 'T12', weekday: 'T7' });
    assert.deepStrictEqual(M.calendarText(new Date(2027, 0, 31), 'vi'), { day: '31', month: 'TH1', weekday: 'CN' });
    assert.deepStrictEqual(M.calendarText(new Date(2027, 8, 6), 'vi'), { day: '6', month: 'TH9', weekday: 'T2' });
});

test('thermoFill is -10..40 C clamped to 0..1', () => {
    assert.strictEqual(M.thermoFill(-20), 0);
    assert.strictEqual(M.thermoFill(-10), 0);
    assert.strictEqual(M.thermoFill(15), 0.5);
    assert.strictEqual(M.thermoFill(40), 1);
    assert.strictEqual(M.thermoFill(99), 1);
    assert.strictEqual(M.thermoFill(null), 0);
});

test('tempLabel', () => {
    assert.strictEqual(M.tempLabel(7.4, 'C'), '7°');
    assert.strictEqual(M.tempLabel(7.4, 'F'), '45°');
    assert.strictEqual(M.tempLabel(-3.6, 'C'), '-4°');
    assert.strictEqual(M.tempLabel(null, 'C'), '--');
    assert.strictEqual(M.tempLabel(undefined, 'F'), '--');
});

test('skyFor: missing or unknown weather leaves Tamaweb its own choice', () => {
    assert.strictEqual(M.skyFor(null), null);
    assert.strictEqual(M.skyFor(undefined), null);
    assert.strictEqual(M.skyFor('hail'), null);
});

test('skyFor per weather word', () => {
    assert.deepStrictEqual(M.skyFor('storm'), { effect: 'rain', hidden: false, flash: true, clouds: true });
    assert.deepStrictEqual(M.skyFor('clear'), { effect: null, hidden: true, flash: false, clouds: false });
    assert.deepStrictEqual(M.skyFor('cloudy'), { effect: null, hidden: true, flash: false, clouds: true });
    assert.deepStrictEqual(M.skyFor('fog'), { effect: null, hidden: true, flash: false, clouds: true });
    assert.deepStrictEqual(M.skyFor('rain'), { effect: 'rain', hidden: false, flash: false, clouds: true });
    assert.deepStrictEqual(M.skyFor('snow'), { effect: 'snow', hidden: false, flash: false, clouds: true });
});

const GAME = 96;
const ART_W = 162;
const PLAY_X = 51;
const BOTTOM_BLOCKED_NATIVE = Math.ceil(93 / 6); // the rear's bottom 93 px at the usual 6x scale
const KINDS = ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio', 'switch'];
const ALL = KINDS.concat('table');
// Furniture and fixtures of the main room (02.png) that wall objects must keep clear of: [x, y, w, h].
const ROOM_02_FIXED = { door: [40, 15, 24, 60], window: [106, 5, 36, 25], picture: [147, 8, 12, 15], bed: [94, 44, 52, 23], hump1: [109, 32, 22, 5], hump2: [103, 37, 34, 3], hump3: [99, 40, 42, 2], hump4: [94, 42, 52, 2], corner: [62, 0, 3, 58] };

const layouts = () => [['DEFAULT_LAYOUT', M.layoutFor('')]].concat(
    Object.keys(M.LAYOUTS).map((file) => [file, M.layoutFor('resources/img/background/house/' + file)]));
const rectOf = (layout, kind) => ({ kind, x: layout[kind][0], y: layout[kind][1], w: M.SIZES[kind][0], h: M.SIZES[kind][1] });

test('every layout places every object, with a known size', () => {
    for (const [name, layout] of layouts()) {
        for (const kind of KINDS) {
            assert.ok(Array.isArray(layout[kind]) && layout[kind].length === 2, `${name}: no position for ${kind}`);
            assert.ok(M.SIZES[kind], `no size for ${kind}`);
        }
    }
    for (const [file, entry] of Object.entries(M.LAYOUTS)) {
        for (const kind of Object.keys(entry)) assert.ok(ALL.includes(kind) || kind === 'shelves', `${file}: unknown object ${kind}`);
    }
});

test('no two wall objects overlap in any layout (router and radio are in the room)', () => {
    for (const [name, layout] of layouts()) {
        const rects = ALL.filter((k) => layout[k]).map((k) => rectOf(layout, k));
        for (let i = 0; i < rects.length; i++) {
            for (let j = i + 1; j < rects.length; j++) {
                const a = rects[i], b = rects[j];
                const hit = a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
                const onTable = (a.kind === 'clock' && b.kind === 'table') || (a.kind === 'table' && b.kind === 'clock');
                assert.ok(!hit || onTable, `${name}: ${a.kind} overlaps ${b.kind}`);
            }
        }
    }
});

test('the main room (02) objects clear its door, corner, window, picture and bed', () => {
    const layout = M.layoutFor('02.png');
    for (const kind of ALL) {
        const a = rectOf(layout, kind);
        for (const [name, [x, y, w, h]] of Object.entries(ROOM_02_FIXED)) {
            const hit = a.x < x + w && x < a.x + a.w && a.y < y + h && y < a.y + a.h;
            assert.ok(!hit, `02: ${kind} overlaps the ${name}`);
        }
    }
});

test('all objects lie inside the play area (x >= 51, right edge <= 162, y inside 96)', () => {
    for (const [name, layout] of layouts()) {
        for (const kind of KINDS) {
            const r = rectOf(layout, kind);
            assert.ok(r.x >= PLAY_X && r.y >= 0 && r.x + r.w <= ART_W && r.y + r.h <= GAME, `${name}: ${kind} is outside the play area`);
        }
    }
});

test('objects keep clear of the camera lens strip (tappable x >= TAP_SAFE_X, others x >= ITEM_SAFE_X)', () => {
    assert.strictEqual(M.TAP_SAFE_X, 64);
    assert.strictEqual(M.ITEM_SAFE_X, 60);
    const all = layouts().concat(Object.keys(M.LAYOUTS).map((file) =>
        ['furnishable/' + file, M.layoutFor('resources/img/background/house/furnishable/' + file)]));
    all.push(['furnishable/DEFAULT', M.layoutFor('resources/img/background/house/furnishable/none.png')]);
    const bad = [];
    for (const [name, layout] of all) {
        for (const kind of ALL.filter((k) => layout[k])) {
            const min = kind === 'camera' || kind === 'switch' ? M.TAP_SAFE_X : M.ITEM_SAFE_X;
            if (layout[kind][0] < min) bad.push(`${name}: ${kind} at x ${layout[kind][0]} < ${min}`);
        }
        for (const [x] of layout.shelves || []) if (x < M.ITEM_SAFE_X) bad.push(`${name}: shelf at x ${x} < ${M.ITEM_SAFE_X}`);
    }
    assert.deepStrictEqual(bad, []);
});

test('the carousel bubbles end left of TAP_SAFE_X / ITEM_SAFE_X on both supported rears', () => {
    const Geo = require('../phone/geometry.js');
    const { carouselSlots } = require('../phone/notice-machine.js');
    const MARGIN_ART = 4; // a visible gap between the bubbles and the nearest room object
    const rears = [Geo.FALLBACK, { widthPx: 904, heightPx: 572, cutoutPx: 296, cornerPx: 97, bottomBlockedPx: 93 }];
    for (const g of rears) {
        const scale = Geo.scaleFor(g);
        const left = Geo.canvasLeft(g, scale);
        const slots = carouselSlots(g);
        assert.ok(slots.positions.length > 0);
        const edge = Math.max(...slots.positions.map((p) => p.x + slots.size));
        const artEdge = (edge - left) / scale;
        assert.ok(artEdge + MARGIN_ART <= M.ITEM_SAFE_X, `${g.widthPx}: bubbles end at art x ${artEdge.toFixed(1)}`);
        assert.ok(artEdge + MARGIN_ART <= M.TAP_SAFE_X, `${g.widthPx}: bubbles end at art x ${artEdge.toFixed(1)}`);
    }
});

test('wide layout anchors', () => {
    assert.deepStrictEqual(M.layoutFor('02.png').camera, [86, 1]);
    assert.deepStrictEqual(M.layoutFor('02.png').clock, [70, 36]);
    assert.deepStrictEqual(M.layoutFor('02.png').table, [70, 54]);
    assert.deepStrictEqual(M.layoutFor('02.png').switch, [66, 29]);
    assert.deepStrictEqual(M.layoutFor('03.png').camera, [140, 6]);
    assert.deepStrictEqual(M.layoutFor('02.png').router, [146, 50]);
    assert.deepStrictEqual(M.layoutFor('02.png').radio, [146, 28]);
});

test('the tappable camera and light switch end above the untouchable bottom band', () => {
    for (const [name, layout] of layouts()) {
        for (const kind of ['camera', 'switch']) {
            const r = rectOf(layout, kind);
            assert.ok(r.y + r.h <= GAME - BOTTOM_BLOCKED_NATIVE, `${name}: ${kind} reaches the bottom band`);
        }
    }
});

test('the bedside table stands on the floor beside the bed in the main room', () => {
    const L = M.layoutFor('02.png');
    const [bx] = ROOM_02_FIXED.bed;
    assert.ok(L.table[0] + M.SIZES.table[0] <= bx, 'table runs into the bed');
    assert.strictEqual(L.table[1] + M.SIZES.table[1], 67);
    assert.strictEqual(L.clock[1] + M.SIZES.clock[1], L.table[1]);
});

test('every selectable home room resolves to a valid in-play-area layout (default unless overridden)', () => {
    const rooms = ['02', '03', '04', '05', '06', '07', '08', '09', '10', 'c_01', 'ex_01', 'ex_01_fs',
        'cc_01', 'cc_02', 'cc_03', 'cc_04', 'cc_05', 'cc_06', 'cc_07', 'cc_08', 'cc_09'];
    for (const r of rooms) {
        const layout = M.layoutFor(`resources/img/background/house/${r}.png`);
        for (const kind of KINDS) {
            const q = rectOf(layout, kind);
            assert.ok(q.x >= PLAY_X && q.x + q.w <= ART_W && q.y + q.h <= GAME, `${r}: ${kind} outside play area`);
        }
    }
});

test('wallClockHands: hour and minute hands as pixels of the 8x8 clinic clock face', () => {
    const at = (h, m) => M.wallClockHands(new Date(2026, 11, 19, h, m));
    assert.deepStrictEqual(at(12, 0), { minute: [[4, 3], [4, 2], [4, 1], [4, 0]], hour: [[4, 3], [4, 2]] });
    assert.deepStrictEqual(at(3, 0).hour, [[4, 4], [5, 4]]);
    assert.deepStrictEqual(at(18, 0).hour, [[4, 4], [4, 5]]);
    assert.deepStrictEqual(at(9, 0).hour, [[3, 4], [2, 4]]);
    assert.deepStrictEqual(at(9, 15).minute, [[4, 4], [5, 4], [6, 4], [7, 4]]);
    assert.deepStrictEqual(at(9, 30).minute, [[4, 4], [4, 5], [4, 6], [4, 7]]);
    assert.deepStrictEqual(at(9, 45).minute, [[3, 4], [2, 4], [1, 4], [0, 4]]);
    // the hour hand moves on between the hours: half past six points left of straight down
    assert.deepStrictEqual(at(6, 30).hour, [[3, 4], [3, 5]]);
    assert.deepStrictEqual(at(0, 0), at(12, 0));
});

test('wallClockHands: every minute of the day stays on the round face and the hands never break up', () => {
    const onFace = ([x, y]) => x >= 0 && x <= 7 && y >= 0 && y <= 7 && !((x === 0 || x === 7) && (y === 0 || y === 7));
    const joined = (px) => px.every((p, i) => i === 0 || (Math.abs(p[0] - px[i - 1][0]) <= 1 && Math.abs(p[1] - px[i - 1][1]) <= 1));
    for (let t = 0; t < 24 * 60; t++) {
        const h = M.wallClockHands(new Date(2026, 11, 19, Math.floor(t / 60), t % 60));
        for (const px of [h.hour, h.minute]) {
            assert.ok(px.every(onFace), `off the face at ${t}`);
            assert.ok(joined(px), `broken hand at ${t}`);
        }
        assert.ok(h.minute.length >= 3 && h.hour.length === 2, `hand length at ${t}`);
    }
});
