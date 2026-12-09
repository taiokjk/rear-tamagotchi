const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { BackdropModel: B } = require('../phone/backdrop.js');

const G = { widthPx: 976, heightPx: 596, cutoutPx: 300 };

test('plan covers every pixel around the game at 976x596, scale 6, gameTop 10', () => {
    const p = B.plan(G, 6, 10);
    assert.deepStrictEqual([p.left.dstX, p.left.dstW], [0, 304]);
    assert.deepStrictEqual([p.right.dstX, p.right.dstW], [880, 96]);
    assert.deepStrictEqual([p.top.dstY, p.top.dstH], [0, 10]);
    assert.deepStrictEqual([p.bottom.dstY, p.bottom.dstH], [586, 10]);
    assert.deepStrictEqual([p.top.dstX, p.top.dstW], [304, 576]);
    assert.deepStrictEqual([p.bottom.dstX, p.bottom.dstW], [304, 576]);
});

test('plan takes source edges from the art and honours column overrides', () => {
    const p = B.plan(G, 6, 10);
    assert.deepStrictEqual([p.left.srcX, p.right.srcX, p.top.srcY, p.bottom.srcY], [0, 95, 0, 95]);
    const q = B.plan(G, 6, 10, { left: 3, right: 90 });
    assert.deepStrictEqual([q.left.srcX, q.right.srcX], [3, 90]);
});

test('plan on a display with no spare room has empty strips', () => {
    const p = B.plan({ widthPx: 880, heightPx: 576, cutoutPx: 300 }, 6, 0);
    assert.strictEqual(p.right.dstW, 0);
    assert.strictEqual(p.top.dstH, 0);
    assert.strictEqual(p.bottom.dstH, 0);
});

test('sourceColumns default and overrides', () => {
    assert.deepStrictEqual(B.sourceColumns('resources/img/background/house/zzz_unknown.png'), { left: 0, right: 95 });
    assert.deepStrictEqual(B.sourceColumns(undefined), { left: 0, right: 95 });
    const [name, cols] = Object.entries(B.OVERRIDES).find(([, c]) => c.left !== undefined || c.right !== undefined) || [];
    if (name) {
        const got = B.sourceColumns('resources/img/background/house/' + name);
        assert.strictEqual(got.left, cols.left === undefined ? 0 : cols.left);
        assert.strictEqual(got.right, cols.right === undefined ? 95 : cols.right);
    }
});

test('tintFrom: backdrop brightness follows the frame', () => {
    assert.strictEqual(B.tintFrom([200, 200, 200], [100, 100, 100]).mul, 0.5);
    assert.strictEqual(B.tintFrom([100, 100, 100], [200, 200, 200]).mul, 1);
    assert.strictEqual(B.tintFrom([0, 0, 0], [50, 50, 50]).mul, 1);
    assert.strictEqual(B.tintFrom({ r: 200, g: 200, b: 200 }, { r: 0, g: 0, b: 0 }).mul, 0);
});

test('mulFromSamples takes the median so a pet or furniture over the wall is ignored', () => {
    const art = [200, 200, 200];
    const dark = [100, 100, 100];
    const pairs = [[art, dark], [art, dark], [art, dark], [art, [255, 255, 255]], [art, [0, 0, 0]]];
    assert.ok(Math.abs(B.mulFromSamples(pairs) - 0.5) < 1e-9);
    assert.strictEqual(B.mulFromSamples([]), 1);
    assert.strictEqual(B.mulFromSamples([[[3, 3, 3], [0, 0, 0]]]), 1);
});

test('shouldRepaint only past a 0.03 change', () => {
    assert.strictEqual(B.shouldRepaint(1, 0.98), false);
    assert.strictEqual(B.shouldRepaint(1, 0.96), true);
    assert.strictEqual(B.shouldRepaint(0.5, 0.5), false);
});

test('opaque tells a plain image column from a transparent one', () => {
    assert.strictEqual(B.opaque(new Uint8ClampedArray([1, 2, 3, 255, 1, 2, 3, 255])), true);
    assert.strictEqual(B.opaque(new Uint8ClampedArray([1, 2, 3, 0, 1, 2, 3, 0])), false);
});

test('medianColor picks the middle colour of the frame edge', () => {
    const px = new Uint8ClampedArray([10, 10, 10, 255, 200, 100, 50, 255, 12, 11, 10, 255]);
    assert.deepStrictEqual(B.medianColor(px), [12, 11, 10]);
});

test('an override can fill a side with a plain colour', () => {
    B.OVERRIDES['t.png'] = { leftFill: [1, 2, 3] };
    assert.deepStrictEqual(B.sourceColumns('a/t.png').leftFill, [1, 2, 3]);
    delete B.OVERRIDES['t.png'];
});
