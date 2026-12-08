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
