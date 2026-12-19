const test = require('node:test');
const assert = require('node:assert');
const I = require('../phone/i18n.js');

const make = (entries, options = {}) => I.createTranslator({ entries, ...options });

test('exact text, outer whitespace kept, a miss is null and recorded', () => {
    const t = make({ 'Back': 'Quay lại' });
    assert.strictEqual(t.text('Back'), 'Quay lại');
    assert.strictEqual(t.text('  Back\n'), '  Quay lại\n');
    assert.strictEqual(t.text('Nope'), null);
    assert.deepStrictEqual(t.misses(), ['Nope']);
});

test('case: shouting stays shouting, other cases take the entry as written', () => {
    const t = make({ 'Back': 'Quay lại' });
    assert.strictEqual(t.text('BACK'), 'QUAY LẠI');
    assert.strictEqual(t.text('back'), 'Quay lại');
});

test('a {word} capture is kept literally, whatever is in it', () => {
    const t = make({ 'Searching for "{q}"...': 'Đang tìm "{q}"...' });
    assert.strictEqual(t.text('Searching for "a.b*(x) $100"...'), 'Đang tìm "a.b*(x) $100"...');
    assert.strictEqual(t.text('Searching for "<b>$&</b>"...'), 'Đang tìm "<b>$&</b>"...');
});

test('{n} captures numbers only', () => {
    const t = make({ '{n} of {n2} ready': 'Sẵn sàng {n}/{n2}' });
    assert.strictEqual(t.text('3 of 4 ready'), 'Sẵn sàng 3/4');
    assert.strictEqual(t.text('three of 4 ready'), null);
});

test('a {t:word} capture is looked up itself, and stays English when unknown', () => {
    const t = make({ 'You bought {t:item}!': 'Bạn đã mua {t:item}!', 'bread': 'bánh mì' });
    assert.strictEqual(t.text('You bought bread!'), 'Bạn đã mua bánh mì!');
    assert.strictEqual(t.text('You bought zorb!'), 'Bạn đã mua zorb!');
});

test('skeleton: slots can change order, names stay', () => {
    const t = make({
        '{0} will work as {1} for {2}': '{0} sẽ làm {1} trong {2}',
        'Paid {0} by {1}': '{1} trả {0}',
        "Do you want to see {name}'s {0} based on different {1}?": 'Bạn có muốn xem {0} của {name} dựa trên các {1} khác nhau không?',
    });
    assert.deepStrictEqual(t.skeleton('{0} will work as {1} for {2}').order, [0, 1, 2]);
    assert.deepStrictEqual(t.skeleton('Paid {0} by {1}'), { out: '{1} trả {0}', order: [1, 0] });
    const r = t.skeleton("Do you want to see Bob's {0} based on different {1}?");
    assert.strictEqual(r.out, 'Bạn có muốn xem {0} của Bob dựa trên các {1} khác nhau không?');
    assert.deepStrictEqual(r.order, [0, 1]);
});

test('whitespace between words does not matter', () => {
    const t = make({ 'Ending work early will result in no rewards.': 'Nghỉ sớm sẽ không có thưởng.' });
    assert.strictEqual(t.text('\n    Ending work early\n        will result in   no rewards.\n'), '\n    Nghỉ sớm sẽ không có thưởng.\n');
});

test("the player's own text is not looked up and not a miss", () => {
    const t = make({ 'Park': 'Công viên', 'Go to {name}': 'Đi tới {name}' }, { isProtected: (text) => text === 'Park' });
    assert.strictEqual(t.text('Park'), null);
    assert.deepStrictEqual(t.misses(), []);
    assert.strictEqual(t.text('Go to Park'), 'Đi tới Park');
});

test('the most specific entry wins', () => {
    const t = make({
        '{who} is hungry': '{who} đang đói',
        'Nobody is hungry': 'Không ai đói cả',
        '{who} is very {how}': 'A {who} {how}',
        '{who} is very hungry': 'B {who}',
    });
    assert.strictEqual(t.text('Nobody is hungry'), 'Không ai đói cả');
    assert.strictEqual(t.text('Bob is very hungry'), 'B Bob');
});

test('odd input never throws and is not a miss', () => {
    const t = make({ 'Back': 'Quay lại' });
    for (const odd of [null, undefined, '', '   ', '123', '12:30', '$ 100%', 42, {}, 'x'.repeat(10000), 'a']) {
        assert.strictEqual(t.text(odd), null);
    }
    assert.deepStrictEqual(t.misses(), []);
    assert.strictEqual(t.text('Đã lưu rồi'), null);
    assert.deepStrictEqual(t.misses(), []);
});

test('a repeated lookup is answered from the cache', () => {
    let attempts = 0;
    const t = make({ 'Time left: {n}s': 'Còn lại: {n} giây' }, { onMatchAttempt: () => attempts++ });
    assert.strictEqual(t.text('Time left: 59s'), 'Còn lại: 59 giây');
    const after = attempts;
    assert.ok(after > 0);
    assert.strictEqual(t.text('Time left: 59s'), 'Còn lại: 59 giây');
    assert.strictEqual(t.text('No such text'), null);
    const afterMiss = attempts;
    assert.strictEqual(t.text('No such text'), null);
    assert.strictEqual(attempts, afterMiss);
});

test('entries added later are used, and clear earlier misses from the cache', () => {
    const t = make({});
    assert.strictEqual(t.text('Feed'), null);
    t.add({ 'Feed': 'Cho ăn' });
    assert.strictEqual(t.text('Feed'), 'Cho ăn');
});

// ---- a small stand-in for the DOM ----

function textNode(value) {
    return { nodeType: 3, nodeValue: value, parentNode: null };
}

function el(tag, ...children) {
    const node = {
        nodeType: 1, tagName: tag.toUpperCase(), childNodes: [], parentNode: null, attrs: {}, classes: new Set(), isConnected: true,
        get children() { return this.childNodes.filter((c) => c.nodeType === 1); },
        get nextSiblingOf() { return null; },
        getAttribute(name) { return this.attrs[name] ?? null; },
        setAttribute(name, value) { this.attrs[name] = value; },
        closest(selector) {
            for (let at = this; at; at = at.parentNode) if (selector.split(',').includes('.' + [...at.classes][0])) return at;
            return null;
        },
        insertBefore(child, anchor) {
            if (child.parentNode) child.parentNode.childNodes.splice(child.parentNode.childNodes.indexOf(child), 1);
            const at = anchor ? this.childNodes.indexOf(anchor) : this.childNodes.length;
            this.childNodes.splice(at, 0, child);
            child.parentNode = this;
        },
        ownerDocument: { createTextNode: textNode },
    };
    node.classList = { add: (c) => node.classes.add(c), contains: (c) => node.classes.has(c) };
    for (const child of children) node.insertBefore(typeof child === 'string' ? textNode(child) : child, null);
    return node;
}

// nextSibling is read by the binder: keep it true to the child list.
function link(node) {
    for (const child of node.childNodes) {
        Object.defineProperty(child, 'nextSibling', {
            configurable: true,
            get() { const list = this.parentNode.childNodes; return list[list.indexOf(this) + 1] || null; },
        });
        if (child.nodeType === 1) link(child);
    }
    return node;
}

const shape = (node) => node.childNodes.map((c) => (c.nodeType === 3 ? c.nodeValue : '<' + c.tagName.toLowerCase() + '>' + shape(c) + '</>')).join('');
const noObserver = () => ({ disconnect() {} });

test('bind: a plain text is translated in place', () => {
    const root = link(el('div', el('button', 'Back')));
    I.bind(root, make({ 'Back': 'Quay lại' }), { observe: noObserver });
    assert.strictEqual(shape(root), '<button>Quay lại</>');
});

test('bind: a sentence around child elements is re-ordered, the elements are moved not copied', () => {
    const name = el('b', 'Bob');
    const pay = el('b', '120');
    const root = link(el('div', 'Paid ', pay, ' by ', name));
    I.bind(root, make({ 'Paid {0} by {1}': '{1} trả {0}' }), { observe: noObserver });
    assert.strictEqual(shape(root), '<b>Bob</> trả <b>120</>');
    assert.strictEqual(root.childNodes[0], name);
    assert.strictEqual(root.childNodes[2], pay);
});

test('bind: an icon before a label is not part of the sentence', () => {
    const root = link(el('button', el('i'), ' Feed'));
    I.bind(root, make({ 'Feed': 'Cho ăn' }), { observe: noObserver });
    assert.strictEqual(shape(root), '<i></> Cho ăn');
});

test('bind: a line break ends a sentence', () => {
    const root = link(el('div', 'Well done!', el('br'), el('br'), 'Come back tomorrow after ', el('b', '10:00AM')));
    I.bind(root, make({ 'Well done!': 'Giỏi lắm!', 'Come back tomorrow after {0}': 'Hãy quay lại sau {0} ngày mai' }), { observe: noObserver });
    assert.strictEqual(shape(root), 'Giỏi lắm!<br></><br></>Hãy quay lại sau <b>10:00AM</> ngày mai');
});

test('bind: without an entry for the sentence its parts are tried, and English stays otherwise', () => {
    const root = link(el('div', 'Gold: ', el('b', '5'), ' Zorb'));
    const t = make({ 'Gold:': 'Vàng:' });
    I.bind(root, t, { observe: noObserver });
    assert.strictEqual(shape(root), 'Vàng: <b>5</> Zorb');
    const untouched = link(el('div', 'Zorb ', el('b', '5'), ' blip'));
    I.bind(untouched, t, { observe: noObserver });
    assert.strictEqual(shape(untouched), 'Zorb <b>5</> blip');
    assert.deepStrictEqual(t.misses(), ['Zorb {0} blip']);
});

test('bind: skipped zones and form fields are left alone', () => {
    const zone = el('div', 'Back');
    zone.classes.add('dialog_text');
    const root = link(el('div', zone, el('textarea', 'Back'), el('p', 'Back')));
    I.bind(root, make({ 'Back': 'Quay lại' }), { observe: noObserver, skip: ['.dialog_text'] });
    assert.strictEqual(shape(root), '<div>Back</><textarea>Back</><p>Quay lại</>');
});

test('bind: placeholders are translated', () => {
    const field = el('input');
    field.attrs.placeholder = 'Type here';
    I.bind(link(el('div', field)), make({ 'Type here': 'Nhập ở đây' }), { observe: noObserver });
    assert.strictEqual(field.attrs.placeholder, 'Nhập ở đây');
});

test('bind: what the binder wrote is not processed again', () => {
    let handle;
    let lookups = 0;
    const inner = make({ 'Back': 'Quay lại', 'Time left: {n}s': 'Còn lại: {n} giây' });
    const counting = { ...inner, text: (...a) => { lookups++; return inner.text(...a); }, skeleton: (...a) => { lookups++; return inner.skeleton(...a); } };
    const button = el('button', 'Back');
    const root = link(el('div', button));
    I.bind(root, counting, { observe: (callback) => { handle = callback; return { disconnect() {} }; } });
    const text = button.childNodes[0];
    assert.strictEqual(text.nodeValue, 'Quay lại');
    const before = lookups;
    // The observer reports the binder's own write back to it.
    handle([{ type: 'characterData', target: text }, { type: 'childList', target: button, addedNodes: [text] }]);
    assert.strictEqual(lookups, before);
    assert.strictEqual(text.nodeValue, 'Quay lại');
    // The game then changes the text: that is new and is translated.
    text.nodeValue = 'Time left: 9s';
    handle([{ type: 'characterData', target: text }]);
    assert.strictEqual(text.nodeValue, 'Còn lại: 9 giây');
});

test('bind: a back button keeps its sound through onTranslated', () => {
    const button = el('button', 'back');
    const seen = [];
    I.bind(link(el('div', button)), make({ 'Back': 'Quay lại' }), { observe: noObserver, onTranslated: (e, source) => seen.push([e, source]) });
    assert.deepStrictEqual(seen, [[button, 'back']]);
});

// ---- language and starting ----

test('detectLanguage: Vietnamese only when the phone says so, or the address does', () => {
    assert.strictEqual(I.detectLanguage({ bridge: { language: () => 'vi' }, search: '' }), 'vi');
    assert.strictEqual(I.detectLanguage({ bridge: { language: () => 'en' }, search: '' }), 'en');
    assert.strictEqual(I.detectLanguage({ bridge: { language: () => 'fr' }, search: '' }), 'en');
    assert.strictEqual(I.detectLanguage({ bridge: { language: () => { throw new Error('gone'); } }, search: '' }), 'en');
    assert.strictEqual(I.detectLanguage({ bridge: undefined, search: '' }), 'en');
    assert.strictEqual(I.detectLanguage({ bridge: {}, search: '' }), 'en');
    assert.strictEqual(I.detectLanguage({ bridge: undefined, search: '?lang=vi' }), 'vi');
    assert.strictEqual(I.detectLanguage({ bridge: { language: () => 'vi' }, search: '?x=1&lang=en' }), 'en');
    assert.strictEqual(I.detectLanguage(), 'en');
});

test('start: English loads and installs nothing', () => {
    const calls = [];
    const world = {};
    I.start({ lang: 'en', world, loadScript: () => calls.push('script'), addFont: () => calls.push('font'), install: () => calls.push('install') });
    assert.deepStrictEqual(calls, []);
    assert.strictEqual(world.lang, 'en');
    assert.strictEqual(world.i18n.active, false);
    assert.strictEqual(world.t('Back'), 'Back');
});

test('start: Vietnamese adds the font, loads every dictionary in order, then installs', async () => {
    const calls = [];
    const world = {};
    const i18n = I.start({
        lang: 'vi', world,
        loadScript: (name) => { calls.push(name); if (name === 'vi-core.js') world.i18n.add({ 'Back': 'Quay lại' }); return name === 'vi-app.js' ? Promise.reject(new Error('404')) : Promise.resolve(); },
        addFont: () => calls.push('font'),
        install: () => calls.push('install'),
    });
    assert.strictEqual(i18n.active, true);
    await i18n.ready;
    assert.deepStrictEqual(calls, ['font', ...I.DICTIONARIES, 'install']);
    assert.strictEqual(world.t('Back'), 'Quay lại');
    assert.strictEqual(world.t('Unknown thing'), 'Unknown thing');
});

test('durations with one-letter units are looked up', () => {
    const t = make({ '{n}d {n2}h': '{n} ngày {n2} giờ', '{n}m': '{n} phút' });
    assert.strictEqual(t.text('2d 3h'), '2 ngày 3 giờ');
    assert.strictEqual(t.text('45m'), '45 phút');
});

test('a pattern that would take any text is ignored', () => {
    const t = make({ '{t:state}!': '{t:state}!', '{who}': 'X', 'Well {how}!': 'Tốt {how}!' });
    assert.strictEqual(t.text('Shop stock changes daily!'), null);
    assert.strictEqual(t.text('Anything'), null);
    assert.strictEqual(t.text('Well done!'), 'Tốt done!');
    const counted = make({ '{t:item} (x{n})': '{t:item} (x{n})', 'lollipop': 'kẹo mút' });
    assert.strictEqual(counted.text('LOLLIPOP (x3)'), 'KẸO MÚT (x3)');
    assert.strictEqual(counted.skeleton('{0} LOLLIPOP (x3)'), null);
});

test('bind: in a quoted zone only a whole sentence is translated', () => {
    const t = make({ 'Yes': 'Có', 'Anyone wanna talk? #bored': 'Có ai muốn nói chuyện không? #chán' });
    const short = el('div', 'Yes');
    short.classes.add('post-text');
    const long = el('div', 'Anyone wanna talk? #bored');
    long.classes.add('post-text');
    const root = link(el('section', short, long, el('p', 'Yes')));
    I.bind(root, t, { observe: noObserver, quoted: ['.post-text'] });
    assert.strictEqual(shape(root), '<div>Yes</><div>Có ai muốn nói chuyện không? #chán</><p>Có</>');
});

test('bind: only as many edge elements are left out as needed', () => {
    const t = make({ '{0} skills will override care ratings {1} when evolving.': 'Kỹ năng {0} sẽ thay điểm chăm sóc {1} khi tiến hóa.' });
    const icon = el('i');
    const high = el('u', 'High enough');
    const root = link(el('small', '\n  ', icon, '\n  ', high, ' skills will override care ratings ', el('b', 'above 1'), ' when evolving.\n'));
    I.bind(root, t, { observe: noObserver });
    assert.strictEqual(shape(root), '\n  <i></>\n  Kỹ năng <u>High enough</> sẽ thay điểm chăm sóc <b>above 1</> khi tiến hóa.\n');
    assert.strictEqual(root.childNodes[1], icon);
});
