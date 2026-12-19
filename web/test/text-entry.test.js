const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const T = require('../phone/text-entry.js');

function field({ tag = 'input', type = null, value = '', connected = true, prompt = null, attrs = {} } = {}) {
    const events = [];
    const f = {
        tagName: tag.toUpperCase(), value, isConnected: connected, events, blurred: 0, placeholder: 'orig',
        getAttribute: (n) => (n === 'type' ? type : (attrs[n] ?? null)),
        dispatchEvent: (e) => { events.push(e.type); return true; },
        closest: (sel) => (sel === '.prompt' ? prompt : null),
        blur() { this.blurred++; },
    };
    return f;
}

function fakePrompt(buttons) {
    const bs = buttons.map((cls) => ({ clicked: 0, classList: { contains: (c) => cls.includes(c) }, click() { this.clicked++; } }));
    return { buttons: bs, querySelectorAll: () => bs };
}

test('isTextField accepts text-like fields only', () => {
    assert.ok(T.isTextField(field()));
    assert.ok(T.isTextField(field({ type: 'text' })));
    assert.ok(T.isTextField(field({ type: 'number' })));
    assert.ok(T.isTextField(field({ tag: 'textarea' })));
    for (const t of ['file', 'color', 'checkbox', 'range', 'button']) assert.ok(!T.isTextField(field({ type: t })), t);
    assert.ok(!T.isTextField(null));
    assert.ok(!T.isTextField({ tagName: 'DIV' }));
});

test('promptText strips tags and caps at 120', () => {
    assert.strictEqual(T.promptText('<b><small>Poll</small></b> what  name?'), 'Poll what name?');
    assert.strictEqual(T.promptText('x'.repeat(500)).length, 120);
    assert.strictEqual(T.promptText(null), '');
});

test('buildRequest carries kind and maxLength', () => {
    const r = T.buildRequest('a1', field({ type: 'number', value: '5', attrs: { maxlength: '3', placeholder: 'age' } }), '<b>Age?</b>');
    assert.deepStrictEqual(r, { id: 'a1', prompt: 'Age?', value: '5', placeholder: 'age', kind: 'number', maxLength: 3 });
    const t = T.buildRequest('a2', field(), 'Name?');
    assert.strictEqual(t.kind, 'text');
    assert.strictEqual(t.maxLength, 0);
});

test('applyResult ok sets value, fires events, presses first non-back button', () => {
    const p = fakePrompt(['generic-btn back-btn', 'generic-btn']);
    const f = field({ prompt: p });
    const state = { id: 'a', field: f };
    assert.ok(T.applyResult(state, { id: 'a', ok: true, text: 'Momo' }));
    assert.strictEqual(f.value, 'Momo');
    assert.deepStrictEqual(f.events, ['input', 'change']);
    assert.strictEqual(p.buttons[0].clicked, 0);
    assert.strictEqual(p.buttons[1].clicked, 1);
});

test('applyResult cancel presses the back button', () => {
    const p = fakePrompt(['generic-btn', 'generic-btn back-btn']);
    const f = field({ prompt: p, value: 'keep' });
    assert.ok(T.applyResult({ id: 'a', field: f }, { id: 'a', ok: false, text: '' }));
    assert.strictEqual(f.value, 'keep');
    assert.strictEqual(p.buttons[1].clicked, 1);
    assert.strictEqual(p.buttons[0].clicked, 0);
});

test('applyResult outside a prompt only sets or blurs', () => {
    const f = field();
    assert.ok(T.applyResult({ id: 'a', field: f }, { id: 'a', ok: true, text: 'x' }));
    assert.strictEqual(f.value, 'x');
    const g = field();
    assert.ok(T.applyResult({ id: 'b', field: g }, { id: 'b', ok: false }));
    assert.ok(g.blurred >= 1);
});

test('stale result is ignored', () => {
    const p = fakePrompt(['generic-btn']);
    const f = field({ prompt: p });
    assert.ok(!T.applyResult({ id: 'new', field: f }, { id: 'old', ok: true, text: 'zz' }));
    assert.ok(!T.applyResult(null, { id: 'old', ok: true, text: 'zz' }));
    const gone = field({ prompt: p, connected: false });
    assert.ok(!T.applyResult({ id: 'a', field: gone }, { id: 'a', ok: true, text: 'zz' }));
    assert.strictEqual(f.value, '');
    assert.strictEqual(p.buttons[0].clicked, 0);
});

test('controller: a repeated focusin while pending sends nothing new', () => {
    const sent = [];
    const c = T.createController({ send: (r) => sent.push(r), cancel: () => {} });
    const a = field();
    c.focusin(a);
    assert.strictEqual(sent.length, 1);
    assert.ok(a.blurred >= 1);
    c.focusin(a);
    c.focusin(a);
    assert.strictEqual(sent.length, 1);
});

test('controller: after an answer, focusin asks again with a new id', () => {
    const sent = [];
    const c = T.createController({ send: (r) => sent.push(r), cancel: () => {} });
    const a = field();
    c.focusin(a);
    assert.ok(c.result({ id: sent[0].id, ok: false, text: '' }));
    c.focusin(a);
    assert.strictEqual(sent.length, 2);
    assert.notStrictEqual(sent[0].id, sent[1].id);
});

test('controller: a newer field replaces, detach cancels once', () => {
    const sent = [], cancelled = [];
    const c = T.createController({ send: (r) => sent.push(r), cancel: (id) => cancelled.push(id) });
    const a = field(), b = field();
    c.focusin(a);
    c.focusin(b);
    assert.strictEqual(sent.length, 2);
    assert.notStrictEqual(sent[0].id, sent[1].id);
    assert.ok(!c.result({ id: sent[0].id, ok: true, text: 'late' }));
    assert.strictEqual(a.value, '');
    b.isConnected = false;
    c.check();
    assert.deepStrictEqual(cancelled, [sent[1].id]);
    c.check();
    assert.strictEqual(cancelled.length, 1);
});

test('controller: non-text fields send nothing; result clears current', () => {
    const sent = [];
    const c = T.createController({ send: (r) => sent.push(r), cancel: () => {} });
    c.focusin(field({ type: 'checkbox' }));
    assert.strictEqual(sent.length, 0);
    const f = field();
    c.focusin(f);
    assert.ok(c.result({ id: sent[0].id, ok: true, text: 'a' }));
    assert.ok(!c.result({ id: sent[0].id, ok: true, text: 'b' }));
    assert.strictEqual(f.value, 'a');
});

test('controller: with defer, the prompt is read when the request is sent, not at focus', () => {
    const sent = [];
    const later = [];
    const label = { innerHTML: 'Name your new egg' };
    const prompt = { querySelector: (sel) => (sel === '.surface-stylized' ? label : null), querySelectorAll: () => [] };
    const f = field({ prompt });
    const c = T.createController({ send: (r) => sent.push(r), cancel: () => {}, defer: (fn) => later.push(fn) });
    c.focusin(f);
    assert.strictEqual(sent.length, 0);
    assert.strictEqual(f.blurred, 1);
    // i18n.js translates the prompt between the focus and the deferred send.
    label.innerHTML = 'Đặt tên cho trứng mới';
    later.shift()();
    assert.strictEqual(sent.length, 1);
    assert.strictEqual(sent[0].prompt, 'Đặt tên cho trứng mới');
    assert.strictEqual(sent[0].placeholder, '');
});

test('controller: a field gone before the deferred send sends nothing', () => {
    const sent = [];
    const later = [];
    const f = field();
    const c = T.createController({ send: (r) => sent.push(r), cancel: () => {}, defer: (fn) => later.push(fn) });
    c.focusin(f);
    f.isConnected = false;
    c.check();
    later.shift()();
    assert.deepStrictEqual(sent, []);
});
