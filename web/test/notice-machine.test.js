const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const { createNotices, carouselSlots, relativeTime, walkStatus } = require('../phone/notice-machine.js');

const mk = (i, pkg = 'pkg.a', extra = {}) => ({ key: 'k' + i, pkg, app: 'App', title: 't' + i, text: '', lines: [], postedAt: 0, icon: '', ...extra });
const types = (fx) => fx.map((e) => e.type);
const OLD = { postedAt: 1 }; // far older than the window when it arrives at t=100000

test('tap within window opens letter', () => {
    const m = createNotices();
    const n = mk(1);
    assert.deepStrictEqual(types(m.arrive(n, 0)), ['showEnvelope']);
    m.envelopeShown(0);
    const fx = m.tapEnvelope(5000);
    assert.deepStrictEqual(types(fx), ['openLetter', 'hideEnvelope']);
    assert.deepStrictEqual(fx[0].notices, [n]);
    assert.strictEqual(fx[0].index, 0);
    assert.strictEqual(m.state().active, null);
});

test('no tap walks to carousel', () => {
    const m = createNotices();
    const n = mk(1);
    m.arrive(n, 0);
    m.envelopeShown(0);
    assert.deepStrictEqual(m.tick(7999, false), []);
    const fx = m.tick(8000, false);
    assert.deepStrictEqual(types(fx), ['walkToCarousel']);
    assert.strictEqual(fx[0].notice.key, n.key);
    assert.deepStrictEqual(m.tick(9000, false), []);
    const done = m.walkDone(n.key);
    assert.deepStrictEqual(done, [{ type: 'placeInCarousel', pkg: n.pkg }]);
    assert.strictEqual(m.state().carousel.length, 1);
});

test('arrival during busy pet goes to carousel without walk', () => {
    const m = createNotices();
    const n = mk(1);
    m.arrive(n, 0);
    m.envelopeShown(0);
    const fx = m.tick(8000, true);
    assert.deepStrictEqual(types(fx), ['hideEnvelope', 'placeInCarousel']);
    assert.ok(!types(fx).includes('walkToCarousel'));
});

test('timeout uses postedAt not elapsed timers', () => {
    const m = createNotices();
    m.arrive({ ...mk(1), postedAt: 0 }, 0);
    m.envelopeShown(0);
    assert.deepStrictEqual(types(m.tick(60000)), ['walkToCarousel']);
});

test('a notice already past its window on arrival is filed without an envelope', () => {
    const m = createNotices();
    const fx = m.arrive(mk(1, 'pkg.a', OLD), 100000);
    assert.deepStrictEqual(types(fx), ['placeInCarousel']);
    assert.strictEqual(m.state().active, null);
});

test('one envelope at a time, overflow goes to carousel', () => {
    const m = createNotices();
    const all = [];
    for (let i = 0; i < 5; i++) all.push(...m.arrive(mk(i, 'pkg.' + i), 0));
    assert.deepStrictEqual(types(all), ['showEnvelope', 'placeInCarousel']);
    assert.strictEqual(m.state().queue.length, 3);
    assert.strictEqual(m.state().carousel[0].pkg, 'pkg.4');
});

test('the next queued notice gets its own window once the envelope is resolved', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.1'), 0);
    m.arrive(mk(2, 'pkg.2'), 0);
    m.envelopeShown(0);
    const fx = m.tapEnvelope(1000);
    assert.deepStrictEqual(types(fx), ['openLetter', 'hideEnvelope', 'showEnvelope']);
    assert.strictEqual(fx[2].notice.key, 'k2');
    m.envelopeShown(1000);
    assert.deepStrictEqual(m.tick(8999, false), []);
    assert.deepStrictEqual(types(m.tick(9000, false)), ['walkToCarousel']);
});

test('same app shares one slot', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', OLD), 100000);
    m.arrive(mk(2, 'pkg.a', OLD), 100000);
    const c = m.state().carousel;
    assert.strictEqual(c.length, 1);
    assert.deepStrictEqual(c[0].keys, ['k1', 'k2']);
});

test('ninth app evicts the oldest slot', () => {
    const m = createNotices();
    for (let i = 0; i < 8; i++) m.arrive(mk(i, 'pkg.' + i, OLD), 100000);
    assert.strictEqual(m.state().carousel.length, 8);
    const fx = m.arrive(mk(8, 'pkg.8', OLD), 100000);
    assert.deepStrictEqual(fx, [{ type: 'removeFromCarousel', pkg: 'pkg.0' }, { type: 'placeInCarousel', pkg: 'pkg.8' }]);
    const c = m.state().carousel;
    assert.strictEqual(c.length, 8);
    assert.ok(!c.some((e) => e.pkg === 'pkg.0'));
    assert.strictEqual(m.notice('k0'), null);
});

test('removed before it lands never lands', () => {
    const m = createNotices();
    const n = mk(1);
    m.arrive(n, 0);
    m.envelopeShown(0);
    m.tick(8000, false);
    assert.deepStrictEqual(types(m.removed(n.key)), ['hideEnvelope']);
    assert.deepStrictEqual(m.walkDone(n.key), []);
    assert.strictEqual(m.state().carousel.length, 0);
});

test('removing the last key empties the slot, removing one of two keeps it', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', OLD), 100000);
    m.arrive(mk(2, 'pkg.a', OLD), 100000);
    assert.deepStrictEqual(m.removed('k1'), []);
    assert.deepStrictEqual(m.state().carousel[0].keys, ['k2']);
    assert.deepStrictEqual(m.removed('k2'), [{ type: 'removeFromCarousel', pkg: 'pkg.a' }]);
    assert.strictEqual(m.state().carousel.length, 0);
});

test('removing a queued notice drops it from the queue', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.1'), 0);
    m.arrive(mk(2, 'pkg.2'), 0);
    m.removed('k2');
    assert.strictEqual(m.state().queue.length, 0);
});

test('syncActive drops keys the phone no longer has', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', OLD), 100000);
    m.arrive(mk(2, 'pkg.b', OLD), 100000);
    m.arrive(mk(3, 'pkg.c'), 100000);
    m.arrive(mk(4, 'pkg.d'), 100000);
    const fx = m.syncActive(['k2', 'k4']);
    assert.deepStrictEqual(fx.map((e) => e.type).sort(), ['hideEnvelope', 'removeFromCarousel', 'showEnvelope']);
    const s = m.state();
    assert.deepStrictEqual(s.carousel.map((e) => e.pkg), ['pkg.b']);
    assert.strictEqual(s.active.key, 'k4');
});

test('tapSlot opens newest first', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', { postedAt: 10 }), 100000);
    m.arrive(mk(2, 'pkg.a', { postedAt: 30 }), 100000);
    m.arrive(mk(3, 'pkg.a', { postedAt: 20 }), 100000);
    const fx = m.tapSlot('pkg.a');
    assert.deepStrictEqual(types(fx), ['openLetter']);
    assert.deepStrictEqual(fx[0].notices.map((n) => n.key), ['k2', 'k3', 'k1']);
    assert.strictEqual(fx[0].index, 0);
    assert.deepStrictEqual(m.tapSlot('nope'), []);
});

test('the relay resending the active list is idempotent', () => {
    const m = createNotices();
    const a = mk(1, 'pkg.a', OLD);
    m.arrive(a, 100000);
    const before = JSON.stringify(m.state());
    assert.deepStrictEqual(m.arrive(a, 200000), []);
    assert.strictEqual(JSON.stringify(m.state()), before);
});

test('a fuller copy of a held key replaces it without new effects', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', { postedAt: 5 }), 100000);
    assert.deepStrictEqual(m.arrive({ ...mk(1, 'pkg.a', { postedAt: 5 }), title: 'full', text: 'body' }, 100001), []);
    assert.strictEqual(m.notice('k1').title, 'full');
    const e = createNotices();
    e.arrive(mk(2), 0);
    assert.deepStrictEqual(e.arrive({ ...mk(2), title: 'full' }, 10), []);
    assert.strictEqual(e.state().active.title, 'full');
});

test('a newer post of a filed key brings the envelope back', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', { postedAt: 1000 }), 100000);
    const fx = m.arrive(mk(1, 'pkg.a', { postedAt: 100000 }), 100100);
    assert.deepStrictEqual(types(fx), ['removeFromCarousel', 'showEnvelope']);
    assert.strictEqual(m.state().carousel.length, 0);
});

test('an opened notice is not filed again when the relay resends it', () => {
    const m = createNotices();
    const n = mk(1, 'pkg.a', { postedAt: 100 });
    m.arrive(n, 100);
    m.envelopeShown(100);
    m.tapEnvelope(200);
    assert.deepStrictEqual(m.arrive(n, 300), []);
    assert.deepStrictEqual(m.arrive(n, 50000), []);
    assert.strictEqual(m.state().carousel.length, 0);
});

test('carouselSlots keeps eight 48px+ slots clear of the lenses, inside the column and above the blocked band', () => {
    const lenses = [{ cx: 145, cy: 143, r: 133 }, { cx: 141, cy: 444, r: 134 }];
    const base = { widthPx: 976, heightPx: 596, cutoutPx: 300, cornerPx: 40, bottomBlockedPx: 93 };
    for (const [g, want] of [[base, 8], [{ ...base, lenses }, 8], [{ ...base, widthPx: 900, heightPx: 560 }, null]]) {
        const r = carouselSlots(g);
        if (want) assert.strictEqual(r.positions.length, want);
        assert.ok(r.positions.length >= 1);
        assert.ok(r.size >= 48);
        const ls = g.lenses || (g.widthPx === 976 ? lenses : [0.24, 0.745].map((f) => ({ cx: g.cutoutPx / 2, cy: g.heightPx * f, r: g.cutoutPx * 0.44 })));
        for (const p of r.positions) {
            assert.ok(p.x >= 0 && p.x + r.size <= g.cutoutPx, JSON.stringify(p));
            assert.ok(p.y >= 0 && p.y + r.size <= g.heightPx - g.bottomBlockedPx, JSON.stringify(p));
            for (const l of ls) assert.ok(Math.hypot(p.x + r.size / 2 - l.cx, p.y + r.size / 2 - l.cy) >= l.r + r.size / 2 + 3, 'on a lens ' + JSON.stringify(p));
        }
        for (let i = 0; i < r.positions.length; i++) for (let j = i + 1; j < r.positions.length; j++) {
            const a = r.positions[i], b = r.positions[j];
            assert.ok(Math.abs(a.x - b.x) >= r.size || Math.abs(a.y - b.y) >= r.size, `slots ${i} and ${j} overlap`);
        }
    }
});

test('relativeTime', () => {
    assert.strictEqual(relativeTime(0, 1000), '');
    assert.strictEqual(relativeTime(1000, 1000), 'just now');
    assert.strictEqual(relativeTime(1000, 1000 + 5 * 60000), '5 min ago');
    assert.strictEqual(relativeTime(1000, 1000 + 3 * 3600000), '3 h ago');
    assert.strictEqual(relativeTime(1000, 1000 + 2 * 86400000), '2 d ago');
});

test('arrival while the envelope cannot be drawn is not filed on the timer', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    assert.deepStrictEqual(m.tick(8000, true), []);
    assert.deepStrictEqual(m.tick(60000, true), []);
    assert.deepStrictEqual(m.tick(60000, false), []);
    assert.strictEqual(m.state().active.key, 'k1');
});

test('the window runs from when the envelope is shown', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(10000);
    assert.deepStrictEqual(m.tick(17999, false), []);
    assert.deepStrictEqual(types(m.tick(18000, false)), ['walkToCarousel']);
});

test('tap within the window after being shown opens the letter', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(10000);
    assert.deepStrictEqual(types(m.tapEnvelope(17000)), ['openLetter', 'hideEnvelope']);
});

test('hiding the envelope (menu, other scene) disarms the window; showing again re-arms a full one', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(0);
    m.envelopeHidden();
    assert.deepStrictEqual(m.tick(60000, false), []);
    m.envelopeShown(60000);
    assert.deepStrictEqual(m.tick(67999, false), []);
    assert.deepStrictEqual(types(m.tick(68000, false)), ['walkToCarousel']);
});

test('showing again while the window runs does not extend it', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(0);
    m.envelopeShown(5000);
    assert.deepStrictEqual(types(m.tick(8000, false)), ['walkToCarousel']);
});

test('a notice queued behind a hidden envelope waits; busy pet files it only once shown', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.1'), 0);
    m.envelopeShown(0);
    m.arrive(mk(2, 'pkg.2'), 0);
    assert.deepStrictEqual(types(m.tick(8000, true)), ['hideEnvelope', 'placeInCarousel', 'showEnvelope']);
    assert.deepStrictEqual(m.tick(60000, true), []);
    m.envelopeShown(60000);
    assert.deepStrictEqual(types(m.tick(68000, true)), ['hideEnvelope', 'placeInCarousel']);
});

test('Close puts the opened notice into the carousel without a walk', () => {
    const m = createNotices();
    const n = mk(1);
    m.arrive(n, 0);
    m.envelopeShown(0);
    m.tapEnvelope(1000);
    assert.strictEqual(m.state().carousel.length, 0);
    assert.deepStrictEqual(m.closeLetter(), [{ type: 'placeInCarousel', pkg: n.pkg }]);
    assert.deepStrictEqual(m.state().carousel[0].keys, ['k1']);
    assert.deepStrictEqual(m.closeLetter(), []);
});

test('Dismiss removes the opened notice, so closing the letter files nothing', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(0);
    m.tapEnvelope(1000);
    m.removed('k1');
    assert.deepStrictEqual(m.closeLetter(), []);
    assert.strictEqual(m.state().carousel.length, 0);
});

test('walkStatus tells a takeover from a running walk and a timeout', () => {
    const ours = () => {};
    assert.strictEqual(walkStatus(ours, ours, 0, 1000, 20000), 'running');
    assert.strictEqual(walkStatus(ours, () => {}, 0, 1000, 20000), 'taken');
    assert.strictEqual(walkStatus(ours, null, 0, 1000, 20000), 'taken');
    assert.strictEqual(walkStatus(null, null, 0, 1000, 20000), 'taken');
    assert.strictEqual(walkStatus(ours, ours, 0, 20000, 20000), 'timeout');
    assert.strictEqual(walkStatus(ours, () => {}, 0, 99999, 20000), 'taken');
});

test('same-app notices share one envelope; joining restarts the window', () => {
    const m = createNotices();
    assert.deepStrictEqual(types(m.arrive(mk(1), 0)), ['showEnvelope']);
    m.envelopeShown(0);
    const fx = m.arrive(mk(2), 5000);
    assert.deepStrictEqual(fx, [{ type: 'updateEnvelope', notice: mk(2), count: 2 }]);
    assert.deepStrictEqual(m.tick(12999, false), []);
    assert.deepStrictEqual(types(m.tick(13000, false)), ['walkToCarousel']);
    m.arrive(mk(3), 13500);
    const done = m.walkDone('k3');
    assert.deepStrictEqual(done, [{ type: 'placeInCarousel', pkg: 'pkg.a' }, { type: 'placeInCarousel', pkg: 'pkg.a' }, { type: 'placeInCarousel', pkg: 'pkg.a' }]);
    assert.deepStrictEqual(m.state().carousel[0].keys, ['k1', 'k2', 'k3']);
});

test('a queued app groups too, without using extra queue room', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.1'), 0);
    m.arrive(mk(2, 'pkg.2'), 0);
    m.arrive(mk(3, 'pkg.2'), 0);
    assert.strictEqual(m.state().queue.length, 1);
    assert.deepStrictEqual(m.state().queueCounts, [2]);
    m.envelopeShown(0);
    const fx = m.tapEnvelope(1000);
    assert.strictEqual(fx[2].type, 'showEnvelope');
    assert.strictEqual(fx[2].count, 2);
});

test('tapping a group opens all its notices newest first', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', { postedAt: 10 }), 20);
    m.arrive(mk(2, 'pkg.a', { postedAt: 12 }), 20);
    m.arrive(mk(3, 'pkg.a', { postedAt: 11 }), 20);
    m.envelopeShown(20);
    const fx = m.tapEnvelope(21);
    assert.deepStrictEqual(fx[0].notices.map((n) => n.key), ['k2', 'k3', 'k1']);
    assert.strictEqual(m.state().active, null);
});

test('busy pet files the whole group in the carousel', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.arrive(mk(2), 0);
    m.envelopeShown(0);
    m.tick(8000, true);
    assert.deepStrictEqual(m.state().carousel[0].keys, ['k1', 'k2']);
});

test('removing one grouped notice shrinks the envelope; the last one hides it', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.arrive(mk(2), 0);
    m.envelopeShown(0);
    assert.deepStrictEqual(m.removed('k2'), [{ type: 'updateEnvelope', notice: mk(1), count: 1 }]);
    assert.deepStrictEqual(types(m.removed('k1')), ['hideEnvelope']);
    assert.strictEqual(m.state().active, null);
});

test('same-app arrivals cannot keep an envelope on screen past 2 x windowMs', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(0);
    m.arrive(mk(2), 5000);
    m.arrive(mk(3), 10000);
    m.arrive(mk(4), 14000);
    assert.deepStrictEqual(m.tick(15999, false), []);
    assert.deepStrictEqual(types(m.tick(16000, false)), ['walkToCarousel']);
});

test('walkDone for a key outside the walking group is ignored', () => {
    const m = createNotices();
    m.arrive(mk(1), 0);
    m.envelopeShown(0);
    m.tick(8000, false);
    assert.deepStrictEqual(m.walkDone('nope'), []);
    assert.strictEqual(m.isWalking(), true);
    assert.deepStrictEqual(types(m.walkDone('k1')), ['placeInCarousel']);
    assert.deepStrictEqual(m.walkDone('k1'), []);
});

test('local removal after a letter dismiss is final and a later echoed removal is a no-op', () => {
    const m = createNotices();
    m.arrive(mk(1, 'pkg.a', OLD), 100000);
    assert.strictEqual(m.state().carousel[0].keys.length, 1);
    assert.deepStrictEqual(m.removed('k1'), [{ type: 'removeFromCarousel', pkg: 'pkg.a' }]);
    assert.strictEqual(m.notice('k1'), null);
    assert.deepStrictEqual(m.removed('k1'), []);
    assert.strictEqual(m.state().carousel.length, 0);
});
