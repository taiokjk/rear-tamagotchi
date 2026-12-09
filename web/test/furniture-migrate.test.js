const test = require('node:test');
const assert = require('node:assert');
const { migrateFurniture } = require('../../Tamaweb/src/FurnitureMigrate.js');

test('old save shifts numeric x by 51 and sets the flag', () => {
    const r = migrateFurniture({ furniture: [{ id: 'a', x: 10 }, { id: 'b' }] });
    assert.strictEqual(r.furniture[0].x, 61);
    assert.strictEqual('x' in r.furniture[1], false);
    assert.strictEqual(r.furnitureWide, true);
});

test('second call is a no-op', () => {
    const once = migrateFurniture({ furniture: [{ id: 'a', x: 10 }] });
    const twice = migrateFurniture(once);
    assert.strictEqual(twice.furniture[0].x, 61);
    assert.strictEqual(twice.furnitureWide, true);
});

test('missing or corrupt furniture does not throw', () => {
    assert.strictEqual(migrateFurniture({}).furnitureWide, true);
    assert.strictEqual(migrateFurniture({ furniture: undefined }).furnitureWide, true);
    assert.strictEqual(migrateFurniture(undefined).furnitureWide, true);
    assert.strictEqual(migrateFurniture({ furniture: false }).furnitureWide, true);
    const r = migrateFurniture({ furniture: [null, 5, { id: 'n', x: NaN }] });
    assert.strictEqual(r.furniture[0], null);
    assert.ok(Number.isNaN(r.furniture[2].x));
});

test('percentage x is left as is', () => {
    const r = migrateFurniture({ furniture: [{ id: 'p', x: '50%' }] });
    assert.strictEqual(r.furniture[0].x, '50%');
});

test('does not mutate the input', () => {
    const input = { furniture: [{ id: 'a', x: 10 }] };
    migrateFurniture(input);
    assert.strictEqual(input.furniture[0].x, 10);
    assert.strictEqual(input.furnitureWide, undefined);
});

test('migrated x is clamped into the play area using the item width', () => {
    const r = migrateFurniture({ furniture: [{ id: 'a', x: 120 }, { id: 'b', x: -20 }] }, () => 16);
    assert.strictEqual(r.furniture[0].x, 146);
    assert.strictEqual(r.furniture[1].x, 51);
});
