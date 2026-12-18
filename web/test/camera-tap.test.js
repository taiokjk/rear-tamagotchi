const test = require('node:test');
const assert = require('node:assert');
globalThis.window = globalThis;
const T = require('../phone/camera-tap.js');

const GAME = { x: 51, y: 0, width: 111, height: 96 };
const CAM = { x: 121, y: 4, width: 18, height: 13 };
const hits = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;

test('tapArea grows an 18x13 camera to at least 28x28, centred', () => {
    const a = T.tapArea(CAM, [], GAME);
    assert.ok(a.width >= 28 && a.height >= 28);
    assert.ok(Math.abs(a.x + a.width / 2 - 130) <= 0.5);
    // Vertical centre may slide down because the camera is near the top edge.
    assert.ok(a.y >= 0);
    const mid = T.tapArea({ x: 90, y: 40, width: 18, height: 13 }, [], GAME);
    assert.ok(Math.abs(mid.x + mid.width / 2 - 99) <= 0.5 && Math.abs(mid.y + mid.height / 2 - 46.5) <= 0.5);
});

test('tapArea is clipped to the game', () => {
    for (const cam of [CAM, { x: 140, y: 80, width: 18, height: 13 }, { x: 49, y: -2, width: 18, height: 13 }]) {
        const a = T.tapArea(cam, [], GAME);
        assert.ok(a.x >= 51 && a.y >= 0 && a.x + a.width <= 162 && a.y + a.height <= 96, JSON.stringify(a));
    }
});

test('tapArea never overlaps another wall item', () => {
    const clock = { x: 100, y: 2, width: 13, height: 13 };
    const a = T.tapArea(CAM, [clock], GAME);
    assert.ok(!hits(a, clock), JSON.stringify(a));
    assert.ok(T.cameraHit({ x: 130, y: 10 }, a, false));
    const below = { x: 117, y: 20, width: 13, height: 13 };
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

const WM = require('../phone/world-model.js');
const boxOf = (layout, kind) => ({ x: layout[kind][0], y: layout[kind][1], width: WM.SIZES[kind][0], height: WM.SIZES[kind][1] });

test('tapArea for every layout: no overlap, inside the play area, >= 24 game px', () => {
    const layouts = { default: WM.layoutFor('x/none.png') };
    for (const f of Object.keys(WM.LAYOUTS)) layouts[f] = WM.layoutFor('bg/' + f);
    for (const [name, L] of Object.entries(layouts)) {
        const others = Object.keys(WM.SIZES).filter((k) => k !== 'camera' && L[k]).map((k) => boxOf(L, k));
        const a = T.tapArea(boxOf(L, 'camera'), others, GAME);
        assert.ok(a.x >= 51 && a.y >= 0 && a.x + a.width <= 162 && a.y + a.height <= 96, name + JSON.stringify(a));
        // 07.png cannot reach 24 wide: the thermometer ends at x=124 and the game at 162, so 23 is the maximum.
        const min = name === '07.png' ? 23 : 24;
        assert.ok(a.width >= min && a.height >= 24, name + ' too small ' + JSON.stringify(a));
        for (const o of others) assert.ok(!hits(a, o), name + ' overlaps ' + JSON.stringify(o));
    }
});

test('the light switch can be tapped in every layout: its area holds the whole switch and touches nothing else', () => {
    const layouts = { default: WM.layoutFor('x/none.png') };
    for (const f of Object.keys(WM.LAYOUTS)) layouts[f] = WM.layoutFor('bg/' + f);
    const game = { x: WM.TAP_SAFE_X, y: 0, width: 162 - WM.TAP_SAFE_X, height: 96 };
    for (const [name, L] of Object.entries(layouts)) {
        if (!L.switch) continue;
        const sw = boxOf(L, 'switch');
        const others = Object.keys(WM.SIZES).filter((k) => k !== 'switch' && L[k]).map((k) => boxOf(L, k));
        const a = T.tapArea(sw, others, game);
        assert.ok(a.x <= sw.x && a.y <= sw.y && a.x + a.width >= sw.x + sw.width && a.y + a.height >= sw.y + sw.height, name + ' area does not hold the switch ' + JSON.stringify(a));
        assert.ok(T.cameraHit({ x: sw.x + sw.width / 2, y: sw.y + sw.height / 2 }, a, false), name + ' the middle of the switch misses');
        for (const o of others) assert.ok(!hits(a, o), name + ' overlaps ' + JSON.stringify(o));
    }
});

test('home 02: the thermometer level with the switch trims its area sideways, not to a sliver', () => {
    const sw = { x: 66, y: 29, width: 5, height: 7 };
    const others = [{ x: 66, y: 2, width: 16, height: 26 }, { x: 70, y: 36, width: 22, height: 18 }, { x: 80, y: 29, width: 13, height: 7 }];
    const a = T.tapArea(sw, others, { x: 64, y: 0, width: 98, height: 96 });
    assert.deepStrictEqual(a, { x: 64, y: 28, width: 16, height: 8 });
});

const el = (o) => ({ tagName: 'DIV', classList: { contains: (c) => (o.classes || []).includes(c) }, hidden: o.hidden, rects: o.rects === undefined ? 1 : o.rects, getClientRects() { return { length: this.rects }; }, style: o.style || {} });
const styleOf = (e) => e.style;

test('overlayOpen: canvas and ignored overlays do not count', () => {
    const canvas = { ...el({}), tagName: 'CANVAS' };
    assert.strictEqual(T.overlayOpen([canvas, el({ classes: ['save-indicator'] }), el({ classes: ['full-device-overlay'] }), el({ classes: ['ringing-phone'] })], styleOf), false);
    assert.strictEqual(T.overlayOpen([], styleOf), false);
});

test('overlayOpen: a visible screen/menu counts; hidden ones do not', () => {
    assert.strictEqual(T.overlayOpen([el({})], styleOf), true);
    assert.strictEqual(T.overlayOpen([el({ style: { display: 'none' } })], styleOf), false, 'display:none (also .hidden)');
    assert.strictEqual(T.overlayOpen([el({ hidden: true })], styleOf), false);
    assert.strictEqual(T.overlayOpen([el({ style: { visibility: 'hidden' } })], styleOf), false);
    assert.strictEqual(T.overlayOpen([el({ rects: 0 })], styleOf), false, 'no layout box');
    assert.strictEqual(T.overlayOpen([el({ rects: 0 }), el({})], styleOf), true);
});

test('overlayOpen: a text prompt (displayPrompt appends .generic-list-container.prompt to the wrapper) blocks the camera', () => {
    const canvas = { ...el({}), tagName: 'CANVAS' };
    assert.strictEqual(T.overlayOpen([canvas, el({ classes: ['generic-list-container', 'prompt'] })], styleOf), true);
});

function mk(extra) {
    let t = 1000;
    const g = T.createGesture(Object.assign({ now: () => t, hit: (p) => p.x < 100 && p.y < 100 }, extra));
    return { g, adv: (ms) => { t += ms; } };
}
const ev = (src, id, x, y) => ({ src, dpr: 1, points: [{ id, x, y }] });

test('touch sequence: one claim, one open, synthesized mouse swallowed, other taps pass', () => {
    const { g, adv } = mk();
    assert.deepStrictEqual(g.down(ev('pointer', 5, 50, 50)), { swallow: true, open: false });
    assert.strictEqual(g.down(ev('touch', 0, 50, 50)).swallow, true);
    assert.strictEqual(g.down(ev('mouse', 'mouse', 50, 50)).swallow, true);
    assert.strictEqual(g.down(ev('pointer', 9, 300, 300)).swallow, false, 'other finger');
    assert.strictEqual(g.up(ev('pointer', 9, 300, 300)).swallow, false);
    const pu = g.up(ev('pointer', 5, 51, 50));
    assert.deepStrictEqual(pu, { swallow: true, open: true });
    assert.deepStrictEqual(g.up(ev('touch', 0, 51, 50)), { swallow: true, open: false });
    adv(100);
    assert.strictEqual(g.down(ev('mouse', 'mouse', 50, 50)).swallow, true);
    assert.deepStrictEqual(g.up(ev('mouse', 'mouse', 50, 50)), { swallow: true, open: false });
    assert.strictEqual(g.click(ev('click', 'mouse', 50, 50)).swallow, true);
    adv(100);
    assert.strictEqual(g.down(ev('pointer', 7, 300, 300)).swallow, false, 'later tap elsewhere');
    assert.strictEqual(g.click(ev('click', 'mouse', 300, 300)).swallow, false);
    adv(800);
    assert.strictEqual(g.click(ev('click', 'mouse', 50, 50)).swallow, false, 'tail expired');
});

test('touch sequence opens only once when touchend arrives first', () => {
    const { g } = mk();
    g.down(ev('pointer', 1, 10, 10)); g.down(ev('touch', 3, 10, 10));
    assert.strictEqual(g.up(ev('touch', 3, 10, 10)).open, true);
    assert.strictEqual(g.up(ev('pointer', 1, 10, 10)).open, false);
});

test('moving away cancels the tap; cancel event ends it without opening', () => {
    const a = mk();
    a.g.down(ev('pointer', 1, 10, 10));
    assert.strictEqual(a.g.move(ev('pointer', 1, 90, 90)).swallow, true);
    assert.strictEqual(a.g.up(ev('pointer', 1, 10, 10)).open, false);
    const b = mk();
    b.g.down(ev('pointer', 1, 10, 10));
    assert.deepStrictEqual(b.g.cancel(ev('pointer', 1, 10, 10)), { swallow: true, open: false });
});

test('missed touchend then a tap elsewhere 6 s later is NOT swallowed', () => {
    const { g, adv } = mk();
    g.down(ev('pointer', 1, 10, 10));
    adv(6000);
    assert.strictEqual(g.down(ev('pointer', 2, 300, 300)).swallow, false);
    assert.strictEqual(g.click(ev('click', 'mouse', 300, 300)).swallow, false);
});

test('activity (move) extends the idle timeout; reset clears the gesture', () => {
    const { g, adv } = mk();
    g.down(ev('pointer', 1, 10, 10));
    adv(4000); g.move(ev('pointer', 1, 11, 10));
    adv(4000);
    assert.strictEqual(g.up(ev('pointer', 1, 11, 10)).open, true);
    const r = mk();
    r.g.down(ev('pointer', 1, 10, 10));
    r.g.reset();
    assert.strictEqual(r.g.click(ev('click', 'mouse', 10, 10)).swallow, false);
});

test('busy camera swallows the tap but does not reopen', () => {
    const { g } = mk({ busy: () => true });
    assert.strictEqual(g.down(ev('pointer', 1, 10, 10)).swallow, true);
    assert.strictEqual(g.up(ev('pointer', 1, 10, 10)).open, false);
});

test('the light switch tap area in every layout: holds the switch, clear of the other objects, finger sized', () => {
    const layouts = { default: WM.layoutFor('x/none.png') };
    for (const f of Object.keys(WM.LAYOUTS)) layouts[f] = WM.layoutFor('bg/' + f);
    for (const [name, L] of Object.entries(layouts)) {
        const sw = boxOf(L, 'switch');
        const others = Object.keys(WM.SIZES).filter((k) => k !== 'switch' && L[k]).map((k) => boxOf(L, k));
        const a = T.tapArea(sw, others, GAME);
        assert.ok(T.cameraHit({ x: sw.x + 2.5, y: sw.y + 3.5 }, a, false), name + ' misses the switch ' + JSON.stringify(a));
        // 8 game px is 48 px on the rear display.
        assert.ok(a.width >= 8 && a.height >= 8, name + ' too small ' + JSON.stringify(a));
        for (const o of others) assert.ok(!hits(a, o), name + ' overlaps ' + JSON.stringify(o));
    }
});
