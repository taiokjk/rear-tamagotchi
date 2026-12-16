const test = require('node:test');
const assert = require('node:assert');
const { createDoubleTap } = require('../phone/sleep-tap.js');

const tap = (d, x, y, t, held = 50) => {
    const isDouble = d.down(x, y, t);
    if (!isDouble) d.up(x, y, t + held);
    return isDouble;
};

test('two quick taps in the same place are a double tap', () => {
    const d = createDoubleTap();
    assert.strictEqual(tap(d, 100, 100, 0), false);
    assert.strictEqual(d.down(110, 105, 250), true);
});

test('a single tap, or a second tap too late, is not', () => {
    const d = createDoubleTap();
    assert.strictEqual(tap(d, 100, 100, 0), false);
    assert.strictEqual(d.down(100, 100, 50 + 301), false);
});

test('a second tap too far away is not', () => {
    const d = createDoubleTap();
    tap(d, 100, 100, 0);
    assert.strictEqual(d.down(200, 100, 150), false);
});

test('a long press or a drag does not start a double tap', () => {
    const d = createDoubleTap();
    tap(d, 100, 100, 0, 400);
    assert.strictEqual(d.down(100, 100, 500), false);
    d.down(100, 100, 1000);
    d.up(180, 100, 1050);
    assert.strictEqual(d.down(180, 100, 1100), false);
});

test('a triple tap is one double tap, then a fresh first tap', () => {
    const d = createDoubleTap();
    tap(d, 100, 100, 0);
    assert.strictEqual(d.down(100, 100, 150), true);
    assert.strictEqual(tap(d, 100, 100, 300), false);
});

test('reset forgets the first tap', () => {
    const d = createDoubleTap();
    tap(d, 100, 100, 0);
    d.reset();
    assert.strictEqual(d.down(100, 100, 150), false);
});
