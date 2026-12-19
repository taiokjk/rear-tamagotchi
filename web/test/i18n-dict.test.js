const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const glyphs = require('../phone/i18n/glyphs.js');

const TONES = ['', '\u0301', '\u0300', '\u0309', '\u0303', '\u0323'];

function vietnameseLetters() {
    const out = [];
    for (const base of 'aăâeêioôơuưy') {
        for (const tone of TONES) {
            const lower = (base + tone).normalize('NFC');
            out.push(lower, lower.toUpperCase());
        }
    }
    return out.concat(['đ', 'Đ']);
}

test('every Vietnamese letter has a glyph', () => {
    const drawable = new Set(glyphs.base + glyphs.vi);
    const letters = vietnameseLetters();
    assert.strictEqual(letters.length, 146);
    const missing = letters.filter((ch) => !drawable.has(ch));
    assert.deepStrictEqual(missing, []);
});

test('the companion font holds only what the base font lacks', () => {
    const base = new Set(glyphs.base);
    assert.deepStrictEqual([...glyphs.vi].filter((ch) => base.has(ch)), []);
    assert.ok(fs.statSync(path.join(__dirname, '../phone/PixelVi.ttf')).size > 1000);
});

// ---- the dictionaries ----

const I = require('../phone/i18n.js');
const DIR = path.join(__dirname, '../phone/i18n');

function loadDictionary(name) {
    const entries = {};
    const duplicates = [];
    const world = { i18n: { data: null, add: (more) => { for (const [k, v] of Object.entries(more)) { if (k in entries && entries[k] !== v) duplicates.push(k); entries[k] = v; } } } };
    const before = globalThis.PhoneWorld;
    globalThis.PhoneWorld = world;
    try {
        const file = path.join(DIR, name);
        delete require.cache[require.resolve(file)];
        require(file);
    } finally {
        globalThis.PhoneWorld = before;
    }
    return { entries, duplicates, data: world.i18n.data };
}

const dictionaries = fs.readdirSync(DIR).filter((n) => /^vi-.*\.js$/.test(n)).sort();
const loaded = Object.fromEntries(dictionaries.map((n) => [n, loadDictionary(n)]));
// Not deepStrictEqual against []: its diff of a long list of long strings takes minutes.
const none = (list) => assert.strictEqual(list.length, 0, list.slice(0, 25).join('\n'));
const tokens = (s) => (s.match(/\{(\d+|n\d*|t:\w+|\w+)\}/g) || []).sort();

test('every dictionary the page loads exists, and every dictionary is loaded', () => {
    const listed = I.DICTIONARIES.filter((n) => n.startsWith('vi-'));
    assert.deepStrictEqual([...listed].sort(), dictionaries);
});

for (const name of dictionaries) {
    const { entries } = loaded[name];

    test(`${name}: keys compile and values are strings`, () => {
        for (const [key, value] of Object.entries(entries)) assert.strictEqual(typeof value, 'string', key);
        const t = I.createTranslator({ entries });
        assert.strictEqual(t.text('Zzqx never a key'), null);
    });

    test(`${name}: a value uses exactly its key's placeholders`, () => {
        const bad = Object.entries(entries).filter(([key, value]) => {
            const inKey = tokens(key);
            const inValue = tokens(value);
            // Every placeholder of the value must come from the key; every element slot of the key must be kept.
            return inValue.some((t) => !inKey.includes(t)) || inKey.filter((t) => /^\{\d+\}$/.test(t)).some((t) => !inValue.includes(t)) ||
                new Set(inValue).size !== inValue.length;
        });
        none(bad.map(([k]) => k));
    });

    test(`${name}: every character can be drawn in the pixel font, and the text is NFC`, () => {
        const drawable = new Set(glyphs.base + glyphs.vi + ' \n\t');
        const bad = [];
        for (const [key, value] of Object.entries(entries)) {
            if (value !== value.normalize('NFC')) bad.push(key + ' (not NFC)');
            const odd = [...value].filter((ch) => !drawable.has(ch) && !key.includes(ch));
            if (odd.length) bad.push(`${key} (${[...new Set(odd)].join('')})`);
        }
        none(bad);
    });

    test(`${name}: no key is written twice with different values`, () => {
        none(loaded[name].duplicates);
    });
}

test('the same English has the same Vietnamese in every dictionary', () => {
    const seen = new Map();
    const conflicts = [];
    for (const name of dictionaries) {
        for (const [key, value] of Object.entries(loaded[name].entries)) {
            const id = I.collapse(key);
            if (seen.has(id) && seen.get(id).value !== value) conflicts.push(`${id}: ${seen.get(id).name} "${seen.get(id).value}" / ${name} "${value}"`);
            else seen.set(id, { name, value });
        }
    }
    none(conflicts);
});

test('vi-core: the generated-text data is complete', () => {
    const { data } = loaded['vi-core.js'];
    for (const slot of ['slot1', 'slot2', 'slot3', 'questionStarters']) assert.ok(data.wordBank[slot].length >= 20, slot);
    assert.ok(data.story.split(/\s+/).length > 600);
    assert.strictEqual(data.momentLocale.months.length, 12);
    assert.strictEqual(data.momentLocale.weekdays.length, 7);
    const drawable = new Set(glyphs.base + glyphs.vi + ' \n\t');
    const text = data.story + Object.values(data.wordBank).flat().join(' ') + data.momentLocale.months.join(' ') + Object.values(data.momentLocale.relativeTime).join(' ');
    assert.deepStrictEqual([...new Set([...text].filter((ch) => !drawable.has(ch)))], []);
});
