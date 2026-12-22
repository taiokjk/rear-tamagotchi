const test = require('node:test');
const assert = require('node:assert');
const { createPacer, isGameEntry } = require('../phone/idle-fps.js');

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

test('a mini game stays active long after the last touch', () => {
    const p = createPacer();
    p.enterGame(1000);
    assert.strictEqual(fps(p, 1000), 30);
    assert.strictEqual(fps(p, 60000), 30);
    p.down(70000);
    p.up(70100);
    assert.strictEqual(fps(p, 150000), 30);
});

test('a mini game nobody touches for two minutes goes idle, and a touch brings it back', () => {
    const p = createPacer();
    p.enterGame(0);
    assert.strictEqual(fps(p, 119999), 30);
    assert.strictEqual(fps(p, 120000), 12);
    p.poke(130000);
    assert.strictEqual(fps(p, 200000), 30);
});

test('leaving a mini game returns to the normal hold', () => {
    const p = createPacer();
    p.enterGame(0);
    p.poke(10000);
    p.leaveGame();
    assert.strictEqual(fps(p, 14999), 30);
    assert.strictEqual(fps(p, 15000), 12);
    p.poke(20000);
    assert.strictEqual(fps(p, 25000), 12);
});

test('mini game entry points are recognised by name', () => {
    for (const name of ['barTimingGame', 'trickOrTreatGame', 'ghost_befriendingGame', 'cookingGame',
        'school_ExpressionGameX', 'school_ExpressionGameX2', 'school_CardShuffleGame', 'goFishing']) {
        assert.ok(isGameEntry(name), name);
    }
    for (const name of ['goToPark', 'goToActivities', 'task_winMoney', 'stayAtParents', 'bathe']) {
        assert.ok(!isGameEntry(name), name);
    }
});

test('idle frames stay inside the game\'s 100 ms deltaTime clamp on a 60 Hz display', () => {
    const p = createPacer();
    const vsync = 1000 / 60;
    const worst = Math.ceil(p.interval(0) / vsync) * vsync;
    assert.ok(worst <= 100 + 1e-6, `worst frame gap ${worst}`);
});
