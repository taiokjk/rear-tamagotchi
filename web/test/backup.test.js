const test = require('node:test');
const assert = require('node:assert');
const { LOCAL_KEYS, buildSnapshot, buildTombstone, shouldWrite } = require('../phone/backup.js');

test('snapshot has the versioned shape', () => {
    const s = buildSnapshot({ pet: '{}' }, { pet: { a: 1 } }, 5);
    assert.deepStrictEqual(s, { v: 1, local: { pet: '{}' }, idb: { pet: { a: 1 } }, at: 5 });
});

test('only a snapshot with a pet is written', () => {
    assert.strictEqual(shouldWrite(buildSnapshot({ pet: '{}' }, {}, 1)), true);
    assert.strictEqual(shouldWrite(buildSnapshot({ settings: '{}' }, {}, 1)), false);
    assert.strictEqual(shouldWrite(buildSnapshot({}, {}, 1)), false);
    assert.strictEqual(shouldWrite(null), false);
});

test('a reset tombstone is never restored and never rewritten', () => {
    const t = buildTombstone(9);
    assert.strictEqual(t.local.pet, undefined);
    assert.strictEqual(t.reset, true);
    assert.strictEqual(shouldWrite(t), false);
});

test('key list matches the keys App.save mirrors to localStorage', () => {
    assert.strictEqual(LOCAL_KEYS.length, 12);
    assert.ok(LOCAL_KEYS.includes('pet') && LOCAL_KEYS.includes('settings'));
});
