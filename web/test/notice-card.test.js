const test = require('node:test');
const assert = require('node:assert');
const { excerpt, cardModel, placeCard, wrap } = require('../phone/notice-card.js');

test('a notice with no title, text or lines renders no body', () => {
    const m = cardModel({ app: 'Mail', pkg: 'com.m', title: '', text: '', lines: [] });
    assert.deepStrictEqual(m, { app: 'Mail', title: '', body: [] });
    assert.deepStrictEqual(cardModel({ pkg: 'com.m', lines: ['', '  '] }).body, []);
});

test('app falls back to the package name', () => {
    assert.strictEqual(cardModel({ pkg: 'com.m' }).app, 'com.m');
});

test('wrap breaks on words and cuts oversize words', () => {
    assert.deepStrictEqual(wrap('aaa bbb ccc', 7), ['aaa bbb', 'ccc']);
    assert.deepStrictEqual(wrap('abcdefghij', 4), ['abcd', 'efgh', 'ij']);
});

test('excerpt keeps three lines and ellipsises the last when more follow', () => {
    const n = { lines: ['one one one', 'two two two', 'three three', 'four four'] };
    const e = excerpt(n, { perLine: 12 });
    assert.strictEqual(e.length, 3);
    assert.strictEqual(e[0], 'one one one');
    assert.ok(e[2].endsWith('\u2026'));
    assert.ok(!e.join('').includes('four'));
});

test('excerpt of a short message is unchanged, and text is used when there are no lines', () => {
    assert.deepStrictEqual(excerpt({ text: 'hello there', lines: [] }), ['hello there']);
});

test('excerpt never exceeds the char budget', () => {
    const e = excerpt({ text: 'x'.repeat(500) }, { perLine: 20 });
    assert.strictEqual(e.length, 3);
    for (const l of e) assert.ok(l.length <= 20);
});

test('placement: centred on the envelope but clear of the camera area', () => {
    const rect = { left: 304, top: 10, width: 576 };
    const p = placeCard(rect, { x: 37, y: 30, w: 22, h: 16 });
    assert.strictEqual(p.width, 288);
    assert.ok(p.rightGame <= 64);
    assert.strictEqual(p.left, 304 + 16 * 6);
    assert.strictEqual(p.bottom, 10 + 46 * 6);
});

test('placement scales with the canvas and never goes left of it', () => {
    const p = placeCard({ left: 0, top: 0, width: 192 }, { x: 0, y: 0, w: 22, h: 16 });
    assert.strictEqual(p.left, 0);
    assert.strictEqual(p.width, 96);
});
