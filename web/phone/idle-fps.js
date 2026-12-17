// The game redraws its whole canvas every frame, which is what keeps the phone warm while the rear
// display is lit. Nobody needs a smooth pet they are not playing with, so the frame rate follows the
// finger: ACTIVE_FPS while a pointer is down and for HOLD_MS after the last input, IDLE_FPS otherwise.
// App.onFrameUpdate asks App.frameInterval() for the gap between frames (Tamaweb/src/App.js).
//
// IDLE_FPS is 12, not 10: the game clamps a frame's deltaTime to 100 ms, and at 10 fps on a 60 Hz
// display frames land 100 or 117 ms apart, so the clamp would slow the game down. At 12 they land 83
// or 100 ms apart and it runs at full speed.
(() => {
    const ACTIVE_FPS = 30;
    const IDLE_FPS = 12;
    const HOLD_MS = 5000;

    /** Pure: feed it input times; interval(now) is the milliseconds between frames to draw at. */
    function createPacer({ activeFps = ACTIVE_FPS, idleFps = IDLE_FPS, holdMs = HOLD_MS } = {}) {
        let held = false;
        let until = -Infinity;
        return {
            down(now) { held = true; until = now + holdMs; },
            up(now) { held = false; until = now + holdMs; },
            poke(now) { until = now + holdMs; },
            active(now) { return held || now < until; },
            interval(now) { return 1000 / (this.active(now) ? activeFps : idleFps); },
        };
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { createPacer };
        return;
    }
    if (typeof App === 'undefined') return;

    const pacer = createPacer();
    const now = () => performance.now();
    const opts = { capture: true, passive: true };
    window.addEventListener('pointerdown', () => pacer.down(now()), opts);
    window.addEventListener('pointerup', () => pacer.up(now()), opts);
    window.addEventListener('pointercancel', () => pacer.up(now()), opts);
    for (const type of ['pointermove', 'touchmove', 'keydown', 'wheel']) {
        window.addEventListener(type, () => pacer.poke(now()), opts);
    }
    // Smooth again as soon as the rear is shown, e.g. after a wake.
    document.addEventListener('visibilitychange', () => { if (!document.hidden) pacer.poke(now()); });
    pacer.poke(now());

    App.frameInterval = () => pacer.interval(now());
})();
