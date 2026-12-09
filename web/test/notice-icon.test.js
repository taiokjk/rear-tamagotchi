const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { applyIcon } = require('../phone/notices.js');

const fake = () => ({ style: {}, textContent: '' });
const notice = (o = {}) => ({ pkg: 'com.a.b', app: 'Alpha', icon: '/notice-icons/com.a.b.png', ...o });

test('a loaded icon shows the image', () => {
    const e = fake();
    applyIcon(e, notice(), true);
    assert.strictEqual(e.style.backgroundImage, 'url("/notice-icons/com.a.b.png")');
    assert.strictEqual(e.textContent, '');
});

test('fallback on load error', () => {
    const e = fake();
    applyIcon(e, notice(), true);
    applyIcon(e, notice(), false);
    assert.strictEqual(e.style.backgroundImage, '');
    assert.strictEqual(e.textContent, 'A');
    assert.match(e.style.background, /^hsl\(\d+ 55% 55%\)$/);
});

test('no icon path shows the letter', () => {
    const e = fake();
    applyIcon(e, notice({ icon: '' }), true);
    assert.strictEqual(e.textContent, 'A');
});

test('letter falls back to the package', () => {
    const e = fake();
    applyIcon(e, notice({ app: '', icon: '' }), true);
    assert.strictEqual(e.textContent, 'C');
});
