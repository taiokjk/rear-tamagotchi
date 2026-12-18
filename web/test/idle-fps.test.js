const test = require('node:test');
const assert = require('node:assert');
const { createPacer } = require('../phone/idle-fps.js');

const fps = (p, now) => Math.round(1000 / p.interval(now));

test('idle until touched', () => {
    const p = createPacer();
    assert.strictEqual(fps(p, 0), 12);
});

test('active while a pointer is held, however long', () => {
    const p = createPacer();
    p.down(1000);
    assert.strictEqual(fps(p, 1000), 30);
    assert.strictEqual(fps(p, 60000), 30);
});

test('active for the hold time after release, then idle', () => {
    const p = createPacer();
    p.down(1000);
    p.up(2000);
    assert.strictEqual(fps(p, 6999), 30);
    assert.strictEqual(fps(p, 7000), 12);
});

test('other input extends the hold without a pointer down', () => {
    const p = createPacer();
    p.poke(0);
    p.poke(4000);
    assert.strictEqual(fps(p, 8999), 30);
    assert.strictEqual(fps(p, 9000), 12);
});

test('idle frames stay inside the game\'s 100 ms deltaTime clamp on a 60 Hz display', () => {
    const p = createPacer();
    const vsync = 1000 / 60;
    const worst = Math.ceil(p.interval(0) / vsync) * vsync;
    assert.ok(worst <= 100 + 1e-6, `worst frame gap ${worst}`);
});
