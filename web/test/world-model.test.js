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

test('clockHands', () => {
    assert.deepStrictEqual(M.clockHands(new Date(2026, 11, 8, 3, 30)), { hourDeg: 105, minuteDeg: 180 });
    assert.deepStrictEqual(M.clockHands(new Date(2026, 11, 8, 0, 0)), { hourDeg: 0, minuteDeg: 0 });
    assert.deepStrictEqual(M.clockHands(new Date(2026, 11, 8, 15, 15)), { hourDeg: 97.5, minuteDeg: 90 });
});

test('calendarText', () => {
    assert.deepStrictEqual(M.calendarText(new Date(2026, 11, 8)), { day: '8', month: 'DEC', weekday: 'TUE' });
    assert.deepStrictEqual(M.calendarText(new Date(2027, 0, 31)), { day: '31', month: 'JAN', weekday: 'SUN' });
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
const KINDS = ['calendar', 'clock', 'weather', 'thermometer', 'camera', 'router', 'radio'];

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
        for (const kind of Object.keys(entry)) assert.ok(KINDS.includes(kind), `${file}: unknown object ${kind}`);
    }
});

test('no two wall objects overlap in any layout (router and radio are in the room)', () => {
    for (const [name, layout] of layouts()) {
        const rects = KINDS.map((k) => rectOf(layout, k));
        for (let i = 0; i < rects.length; i++) {
            for (let j = i + 1; j < rects.length; j++) {
                const a = rects[i], b = rects[j];
                const hit = a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
                assert.ok(!hit, `${name}: ${a.kind} overlaps ${b.kind}`);
            }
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

test('wide layout anchors', () => {
    assert.deepStrictEqual(M.layoutFor('02.png').camera, [121, 4]);
    assert.deepStrictEqual(M.layoutFor('03.png').camera, [127, 2]);
    assert.deepStrictEqual(M.layoutFor('02.png').router, [146, 50]);
    assert.deepStrictEqual(M.layoutFor('02.png').radio, [146, 28]);
});

test('the tappable camera ends above the untouchable bottom band', () => {
    for (const [name, layout] of layouts()) {
        const r = rectOf(layout, 'camera');
        assert.ok(r.y + r.h <= GAME - BOTTOM_BLOCKED_NATIVE, `${name}: camera reaches the bottom band`);
    }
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
