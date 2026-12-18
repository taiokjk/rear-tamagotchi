const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const { createTapLatch } = require('../../Tamaweb/src/TapLatch.js');

// Replays timed input against frames `gap` ms apart, the way the games read it: each frame samples
// mouse.isDown once. Returns the frame times at which a game saw the pointer down.
function play(events, gap, until, consume = false) {
    const mouse = { isDown: false };
    const latch = createTapLatch(mouse);
    const queue = [...events].sort((a, b) => a[0] - b[0]);
    const seen = [];
    for (let t = 0; t <= until; t += gap) {
        while (queue.length && queue[0][0] <= t) latch[queue.shift()[1]]();
        if (mouse.isDown) {
            seen.push(t);
            if (consume) mouse.isDown = false;
        }
        latch.endFrame();
    }
    return seen;
}

test('a tap shorter than one idle frame (12 fps) is seen by exactly one frame', () => {
    const gap = 1000 / 12;
    const seen = play([[5, 'down'], [60, 'up']], gap, 500);
    assert.deepStrictEqual(seen, [gap]);
});

test('a tap that falls between two 30 fps frames is seen', () => {
    const gap = 1000 / 30;
    const seen = play([[35, 'down'], [60, 'up']], gap, 300);
    assert.strictEqual(seen.length, 1);
});

test('every one of a run of quick taps is seen once by a game that consumes the press', () => {
    const gap = 1000 / 12;
    const events = [];
    for (let i = 0; i < 5; i++) events.push([i * 200 + 10, 'down'], [i * 200 + 50, 'up']);
    assert.strictEqual(play(events, gap, 1500, true).length, 5);
});

test('a hold stays down until release and is released on the next frame', () => {
    const seen = play([[10, 'down'], [450, 'up']], 100, 800);
    assert.deepStrictEqual(seen, [100, 200, 300, 400]);
});

test('a press that follows an unseen tap keeps the pointer down', () => {
    const seen = play([[10, 'down'], [20, 'up'], [30, 'down'], [450, 'up']], 100, 800);
    assert.deepStrictEqual(seen, [100, 200, 300, 400]);
});

test('the release of a press a game already consumed does not linger', () => {
    const mouse = { isDown: false };
    const latch = createTapLatch(mouse);
    latch.down();
    mouse.isDown = false;
    latch.endFrame();
    latch.up();
    assert.strictEqual(mouse.isDown, false);
    latch.down();
    assert.strictEqual(mouse.isDown, true);
});

test('the engine routes pointer input through the latch and closes it after each drawn frame', () => {
    const read = (f) => fs.readFileSync(path.join(__dirname, '../../Tamaweb', f), 'utf8');
    const app = read('src/App.js');
    assert.ok(/createTapLatch\(App\.mouse\)/.test(app));
    assert.ok(!/mouseUpHandler = \(evt\) => \{\s*App\.mouse\.isDown = false/.test(app));
    assert.ok(/registeredDrawEvents\.forEach\(\(fn\) => fn\?\.\(\)\);\s*App\.tapLatch\?\.endFrame\(\);/.test(app));
    const html = read('index.html');
    assert.ok(html.indexOf('src/TapLatch.js') > 0 && html.indexOf('src/TapLatch.js') < html.indexOf('src/App.js'));
});
