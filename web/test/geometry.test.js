const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { scaleFor, playRect, canvasLeft, cornerInset, canvasMargins, gameTop, FALLBACK } = require('../phone/geometry.js');

test('the game canvas reaches every edge of the 976x596 display: 2 art rows above and below, 1 column each side', () => {
    assert.strictEqual(gameTop(FALLBACK, 6), 10);
    const m = canvasMargins(FALLBACK, 6);
    assert.deepStrictEqual(m, { top: 2, bottom: 2, left: 1, right: 1 });
    // canvas 164x100 art px = 984x600 device px, game area at device (2, 10)
    const left = canvasLeft(FALLBACK, 6) - m.left * 6;
    const top = gameTop(FALLBACK, 6) - m.top * 6;
    assert.ok(left <= 0 && top <= 0);
    assert.ok(left + (162 + m.left + m.right) * 6 >= 976);
    assert.ok(top + (96 + m.top + m.bottom) * 6 >= 596);
});

test('canvas margins cover any display, and none when the game fills it exactly', () => {
    for (const g of [{ widthPx: 800, heightPx: 480 }, { widthPx: 1000, heightPx: 700 }, { widthPx: 500, heightPx: 596 }]) {
        const s = scaleFor(g);
        const m = canvasMargins(g, s);
        const left = canvasLeft(g, s) - m.left * s;
        const top = gameTop(g, s) - m.top * s;
        assert.ok(left <= 0 && top <= 0, JSON.stringify(g));
        assert.ok(left + (162 + m.left + m.right) * s >= g.widthPx, JSON.stringify(g));
        assert.ok(top + (96 + m.top + m.bottom) * s >= g.heightPx, JSON.stringify(g));
        assert.ok(left > -s && top > -s, 'no more than one spare art px per side');
    }
    assert.deepStrictEqual(canvasMargins({ widthPx: 972, heightPx: 576 }, 6), { top: 0, bottom: 0, left: 0, right: 0 });
});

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
