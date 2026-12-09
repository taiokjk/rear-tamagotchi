const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { scaleFor, playRect, FALLBACK } = require('../phone/geometry.js');

test('play area on the 976x596 display is x 308, 666 wide', () => {
    assert.deepStrictEqual(playRect(FALLBACK, 6), { left: 308, width: 666 });
});

test('play area at 800x480 does not throw and stays inside the display', () => {
    const r = playRect({ widthPx: 800, heightPx: 480 }, 4);
    assert.deepStrictEqual(r, { left: 76 + 204, width: 444 });
});

test('the Pro Max rear gets x6', () => {
    assert.strictEqual(scaleFor(FALLBACK), 6);
});

test('the narrower strip limits the scale', () => {
    assert.strictEqual(scaleFor({ widthPx: 500, heightPx: 596, cutoutPx: 300 }), 2);
});

test('never below 1', () => {
    assert.strictEqual(scaleFor({ widthPx: 310, heightPx: 596, cutoutPx: 300 }), 1);
});
