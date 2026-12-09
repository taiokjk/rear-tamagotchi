const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { BackdropModel: B } = require('../phone/backdrop.js');

const G = { widthPx: 976, heightPx: 596, cutoutPx: 300 };

test('plan for 96 art at art x 51 (976x596, scale 6, gameTop 10)', () => {
    const p = B.plan(G, 6, 10);
    assert.deepStrictEqual([p.left.dstX, p.left.dstW], [0, 308]);
    assert.strictEqual(p.right.dstX, 308 + 576);
    assert.strictEqual(p.right.dstW, 976 - 884);
    assert.deepStrictEqual([p.top.dstY, p.top.dstH], [0, 10]);
    assert.deepStrictEqual([p.bottom.dstY, p.bottom.dstH], [586, 10]);
    assert.deepStrictEqual([p.top.dstX, p.top.dstW], [308, 576]);
    assert.deepStrictEqual([p.bottom.dstX, p.bottom.dstW], [308, 576]);
});

test('plan for scrolling art at art x 0 starts at the canvas edge', () => {
    const p = B.plan(G, 6, 10, undefined, false, 0, 96);
    assert.deepStrictEqual([p.left.dstX, p.left.dstW], [0, 2]);
    assert.strictEqual(p.right.dstX, 2 + 576);
});

test('plan for wide art has no side strips, bands span the canvas', () => {
    const p = B.plan(G, 6, 10, undefined, true);
    assert.strictEqual(p.left.dstW, 0);
    assert.strictEqual(p.right.dstW, 0);
    assert.deepStrictEqual([p.top.dstX, p.top.dstW], [2, 972]);
    assert.deepStrictEqual([p.bottom.dstX, p.bottom.dstW], [2, 972]);
});

test('plan takes source edges from the art and honours column overrides', () => {
    const p = B.plan(G, 6, 10);
    assert.deepStrictEqual([p.left.srcX, p.right.srcX, p.top.srcY, p.bottom.srcY], [0, 95, 0, 95]);
    const q = B.plan(G, 6, 10, { left: 3, right: 90 });
    assert.deepStrictEqual([q.left.srcX, q.right.srcX], [3, 90]);
});

test('plan on a display with no spare room has empty strips', () => {
    const p = B.plan({ widthPx: 972, heightPx: 576, cutoutPx: 300 }, 6, 0, undefined, true);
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

const mkArt = (fn) => {
    const d = new Uint8ClampedArray(96 * 96 * 4);
    for (let y = 0; y < 96; y++) for (let x = 0; x < 96; x++) { const c = fn(x, y); d.set([c[0], c[1], c[2], 255], (y * 96 + x) * 4); }
    return d;
};

test('rowScore is zero on a flat row and high on stripes', () => {
    const flat = mkArt(() => [200, 180, 160]);
    assert.strictEqual(B.rowScore(flat, 95, 10, 'right'), 0);
    const stripes = mkArt((x) => (x % 2 ? [255, 255, 255] : [0, 0, 0]));
    assert.ok(B.rowScore(stripes, 0, 10, 'left') > 500);
});

test('chooseSide skips a furniture column near the edge for a plain wall column', () => {
    // right edge: columns 95..90 are a pillar pattern; column 88 and inward are plain wall
    const art = mkArt((x, y) => (x >= 89 ? (x % 2 ? [20, 40, 200] : [250, 100, 100]) : [230, 220, 210]));
    const s = B.chooseSide(art, 'right');
    assert.ok(s.col <= 88 && s.col >= 83, 'picked ' + s.col);
    assert.ok(s.score < 5);
});

test('chooseSide keeps the edge column when the wall is plain', () => {
    const art = mkArt((x, y) => [200, 200 - y, 100]);
    assert.strictEqual(B.chooseSide(art, 'left').col, 0);
    assert.strictEqual(B.chooseSide(art, 'right').col, 95);
});

test('chooseSide picks a different column for rows where furniture stands', () => {
    // plain wall except rows 40..59 where columns 90..95 hold a striped fridge
    const art = mkArt((x, y) => (y >= 40 && y < 60 && x >= 90 ? (x % 2 ? [0, 0, 255] : [255, 0, 0]) : [220, 210, 200]));
    const s = B.chooseSide(art, 'right');
    assert.ok(s.rows[50] <= 89, 'row 50 uses ' + s.rows[50]);
    assert.ok(s.rows[10] >= 89);
});

test('chooseColumns lets the override table win', () => {
    const art = mkArt(() => [10, 10, 10]);
    const c = B.chooseColumns(art, { left: 5 });
    assert.strictEqual(c.left, 5);
    assert.ok(c.leftRows.every((v) => v === 5));
    assert.strictEqual(B.chooseColumns(art, { leftFill: [1, 2, 3] }).leftFill[0], 1);
});
