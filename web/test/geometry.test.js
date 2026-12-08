const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { scaleFor, FALLBACK } = require('../phone/geometry.js');

test('the Pro Max rear gets x6', () => {
    assert.strictEqual(scaleFor(FALLBACK), 6);
});

test('the narrower strip limits the scale', () => {
    assert.strictEqual(scaleFor({ widthPx: 500, heightPx: 596, cutoutPx: 300 }), 2);
});

test('never below 1', () => {
    assert.strictEqual(scaleFor({ widthPx: 310, heightPx: 596, cutoutPx: 300 }), 1);
});
