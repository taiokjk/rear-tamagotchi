const test = require('node:test');
const assert = require('node:assert');
const { excerpt, cardModel, placeCard } = require('../phone/notice-card.js');

test('a notice with no title, text or lines renders no body', () => {
    const m = cardModel({ app: 'Mail', pkg: 'com.m', title: '', text: '', lines: [] });
    assert.deepStrictEqual(m, { app: 'Mail', title: '', body: '' });
    assert.strictEqual(cardModel({ pkg: 'com.m', lines: ['', '  '] }).body, '');
});

test('app falls back to the package name', () => {
    assert.strictEqual(cardModel({ pkg: 'com.m' }).app, 'com.m');
});

test('excerpt joins lines with spaces and collapses whitespace; text is used when there are no lines', () => {
    assert.strictEqual(excerpt({ lines: ['one  two', ' three\nfour '] }), 'one two three four');
    assert.strictEqual(excerpt({ text: '  hello   there ', lines: [] }), 'hello there');
});

test('excerpt caps the length with an ellipsis and never exceeds the budget', () => {
    const e = excerpt({ text: 'x'.repeat(500) }, { maxChars: 20 });
    assert.ok(e.length <= 20);
    assert.ok(e.endsWith('\u2026'));
});

test('excerpt caps huge texts at the default budget of 200 characters', () => {
    const e = excerpt({ text: 'word '.repeat(1000) });
    assert.ok(e.length <= 200);
    assert.ok(e.endsWith('\u2026'));
});

test('excerpt of a message within the budget is returned whole', () => {
    const text = 'a'.repeat(200);
    assert.strictEqual(excerpt({ text }), text);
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
