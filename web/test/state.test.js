const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { normalize, DEFAULT } = require('../phone/state.js');

test('a full state passes through', () => {
    const s = { wifiLevel: 2, cellLevel: 4, airplane: true, weather: 'storm', tempC: -3.5, unit: 'F', batteryPct: 87, charging: true };
    assert.deepStrictEqual(normalize(s), s);
});

test('garbage falls back to unknown', () => {
    assert.deepStrictEqual(normalize(null), DEFAULT);
    assert.deepStrictEqual(normalize('x'), DEFAULT);
    assert.deepStrictEqual(
        normalize({ wifiLevel: 9, cellLevel: 1.5, airplane: 'yes', weather: 'hail', tempC: NaN, unit: 'K', batteryPct: 101, charging: 1 }),
        DEFAULT,
    );
});

test('onState stores the latest and notifies listeners', () => {
    const seen = [];
    PhoneWorld.onStateChange((s) => seen.push(s.wifiLevel));
    PhoneWorld.onState({ wifiLevel: 3 });
    PhoneWorld.onState({ wifiLevel: 1 });
    assert.deepStrictEqual(seen, [-1, 3, 1]);
    assert.strictEqual(PhoneWorld.state.wifiLevel, 1);
});

test('a throwing listener does not stop the others', () => {
    let ok = 0;
    PhoneWorld.onStateChange(() => { if (ok > 0) throw new Error('x'); ok++; });
    PhoneWorld.onStateChange(() => { ok += 10; });
    PhoneWorld.onState({});
    assert.ok(ok >= 11);
});
