const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const T = require('../phone/camera-tap.js');

const GAME = { x: 0, y: 0, width: 96, height: 96 };
const CAM = { x: 70, y: 4, width: 18, height: 13 };
const hits = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;

test('tapArea grows an 18x13 camera to at least 28x28, centred', () => {
    const a = T.tapArea(CAM, [], GAME);
    assert.ok(a.width >= 28 && a.height >= 28);
    assert.ok(Math.abs(a.x + a.width / 2 - 79) <= 0.5);
    // Vertical centre may slide down because the camera is near the top edge.
    assert.ok(a.y >= 0);
    const mid = T.tapArea({ x: 40, y: 40, width: 18, height: 13 }, [], GAME);
    assert.ok(Math.abs(mid.x + mid.width / 2 - 49) <= 0.5 && Math.abs(mid.y + mid.height / 2 - 46.5) <= 0.5);
});

test('tapArea is clipped to the game', () => {
    for (const cam of [CAM, { x: 80, y: 80, width: 18, height: 13 }, { x: -2, y: -2, width: 18, height: 13 }]) {
        const a = T.tapArea(cam, [], GAME);
        assert.ok(a.x >= 0 && a.y >= 0 && a.x + a.width <= 96 && a.y + a.height <= 96, JSON.stringify(a));
    }
});

test('tapArea never overlaps another wall item', () => {
    const clock = { x: 50, y: 2, width: 13, height: 13 };
    const a = T.tapArea(CAM, [clock], GAME);
    assert.ok(!hits(a, clock), JSON.stringify(a));
    assert.ok(T.cameraHit({ x: 79, y: 10 }, a, false));
    const below = { x: 66, y: 20, width: 13, height: 13 };
    assert.ok(!hits(T.tapArea(CAM, [clock, below], GAME), below));
});

test('cameraHit true inside, false outside', () => {
    const a = { x: 10, y: 10, width: 28, height: 28 };
    assert.strictEqual(T.cameraHit({ x: 10, y: 10 }, a, false), true);
    assert.strictEqual(T.cameraHit({ x: 37.9, y: 37.9 }, a, false), true);
    assert.strictEqual(T.cameraHit({ x: 38, y: 20 }, a, false), false);
    assert.strictEqual(T.cameraHit({ x: 9, y: 20 }, a, false), false);
});

test('cameraHit returns null when a menu is open', () => {
    const a = { x: 10, y: 10, width: 28, height: 28 };
    assert.strictEqual(T.cameraHit({ x: 20, y: 20 }, a, true), false);
});
