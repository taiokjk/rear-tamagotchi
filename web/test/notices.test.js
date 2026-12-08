const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { normalize, NoticeStore } = require('../phone/notices.js');

const raw = (o = {}) => ({ key: 'k1', pkg: 'com.a.b', app: 'A', title: 't', text: 'x', lines: ['l1'], postedAt: 5, icon: '/notice-icons/com.a.b.png', ...o });

test('a full notice passes through', () => {
    assert.deepStrictEqual(normalize(raw()), raw());
});

test('garbage and keyless notices are rejected', () => {
    assert.strictEqual(normalize(null), null);
    assert.strictEqual(normalize('x'), null);
    assert.strictEqual(normalize({}), null);
    assert.strictEqual(normalize(raw({ key: '' })), null);
    assert.strictEqual(normalize(raw({ key: 5 })), null);
});

test('text is capped and non-strings become empty', () => {
    const n = normalize(raw({ title: 'x'.repeat(500), text: 7, lines: Array(20).fill('y'.repeat(500)), app: null }));
    assert.strictEqual(n.title.length, 80);
    assert.strictEqual(n.text, '');
    assert.strictEqual(n.app, '');
    assert.strictEqual(n.lines.length, 8);
    assert.strictEqual(n.lines[0].length, 240);
});

test('an icon outside /notice-icons/ is dropped', () => {
    for (const bad of ['https://evil.example/x.png', '/notice-icons/../x.png', 'javascript:alert(1)', '/notice-icons/a.png', '']) {
        assert.strictEqual(normalize(raw({ icon: bad })).icon, '');
    }
});

test('markup stays inert text', () => {
    const n = normalize(raw({ title: '<img src=x onerror=alert(1)>' }));
    assert.strictEqual(n.title, '<img src=x onerror=alert(1)>');
});

test('store evicts the oldest and moves a re-post to newest', () => {
    const s = new NoticeStore(2);
    s.add(raw({ key: 'a' })); s.add(raw({ key: 'b' })); s.add(raw({ key: 'a' }));
    assert.deepStrictEqual(s.list().map((n) => n.key), ['b', 'a']);
    s.add(raw({ key: 'c' }));
    assert.deepStrictEqual(s.list().map((n) => n.key), ['a', 'c']);
});

test('replace swaps the whole set and ignores bad entries', () => {
    const s = new NoticeStore();
    s.add(raw({ key: 'old' }));
    s.replace([raw({ key: 'n1' }), null, { nokey: 1 }, raw({ key: 'n2' })]);
    assert.deepStrictEqual(s.list().map((n) => n.key), ['n1', 'n2']);
    s.replace('nope');
    assert.deepStrictEqual(s.list(), []);
});

test('the PhoneWorld hooks notify, and only known keys reach Android', () => {
    const calls = [];
    globalThis.AndroidPhone = { openNotification: (k) => calls.push(['open', k]), dismissNotification: (k) => calls.push(['dismiss', k]) };
    const events = [];
    PhoneWorld.onNoticesChange((e) => events.push(e.type + ':' + e.notices.length));
    PhoneWorld.onNotice(raw({ key: 'z' }));
    PhoneWorld.openNotice('z');
    PhoneWorld.openNotice('unknown');
    PhoneWorld.dismissNotice('unknown');
    PhoneWorld.dismissNotice('z');
    PhoneWorld.onNoticeRemoved('z');
    PhoneWorld.onNoticesActive([raw({ key: 'q' })]);
    assert.deepStrictEqual(calls, [['open', 'z'], ['dismiss', 'z']]);
    assert.deepStrictEqual(events, ['active:0', 'added:1', 'removed:0', 'active:1']);
});

test('a throwing listener does not stop the others', () => {
    let ok = 0;
    PhoneWorld.onNoticesChange((e) => { if (e.type !== 'active' || ok > 0) throw new Error('boom'); ok++; });
    PhoneWorld.onNoticesChange(() => { ok++; });
    PhoneWorld.onNotice(raw({ key: 'w' }));
    assert.ok(ok >= 2);
});
