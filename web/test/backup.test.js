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
    assert.strictEqual(LOCAL_KEYS.length, 14);
    assert.ok(LOCAL_KEYS.includes('pet') && LOCAL_KEYS.includes('settings'));
});

test('every key the game saves is backed up, read from App.save itself', () => {
    const src = require('node:fs').readFileSync(require('node:path').join(__dirname, '../../Tamaweb/src/App.js'), 'utf8');
    const list = src.match(/const localStorageItemKeys = \[([^\]]*)\]/);
    assert.ok(list, 'App.save no longer lists its keys the way this test reads them');
    const saved = [...list[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]);
    assert.ok(saved.length >= 13, `only ${saved.length} keys read`);
    // furnitureWide is the one that bites: left out, a restore shifts the furniture a second time.
    for (const k of saved) assert.ok(LOCAL_KEYS.includes(k), `"${k}" is saved by the game but not backed up`);
});
