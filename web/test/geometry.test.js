const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { scaleFor, playRect, canvasLeft, cornerInset, FALLBACK } = require('../phone/geometry.js');

test('corner controls keep clear of at least a 90 px rounded corner', () => {
    assert.strictEqual(cornerInset({ cornerPx: 0 }), 45);
    assert.strictEqual(cornerInset({ cornerPx: 200 }), 78);
});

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

test('canvas is centred: left 2 at 976x596, 76 at 800x480', () => {
    assert.strictEqual(canvasLeft(FALLBACK, 6), 2);
    assert.strictEqual(canvasLeft({ widthPx: 800, heightPx: 480 }, 4), 76);
    assert.strictEqual(scaleFor({ widthPx: 800, heightPx: 480, cutoutPx: 300 }), 4);
});

test('the 162-wide canvas limits the scale on a narrow display', () => {
    assert.strictEqual(scaleFor({ widthPx: 500, heightPx: 596, cutoutPx: 300 }), 3);
});

test('never below 1', () => {
    assert.strictEqual(scaleFor({ widthPx: 100, heightPx: 50, cutoutPx: 300 }), 1);
});
