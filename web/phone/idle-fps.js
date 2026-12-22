// The game redraws its whole canvas every frame, which is what keeps the phone warm while the rear
// display is lit. Nobody needs a smooth pet they are not playing with, so the frame rate follows the
// finger: ACTIVE_FPS while a pointer is down and for HOLD_MS after the last input, IDLE_FPS otherwise.
// App.onFrameUpdate asks App.frameInterval() for the gap between frames (Tamaweb/src/App.js).
//
// IDLE_FPS is 12, not 10: the game clamps a frame's deltaTime to 100 ms, and at 10 fps on a 60 Hz
// display frames land 100 or 117 ms apart, so the clamp would slow the game down. At 12 they land 83
// or 100 ms apart and it runs at full speed.
//
// A mini game (the game center, trick or treat, fishing, the school games, ...) is unplayable at
// IDLE_FPS, and several of them go more than HOLD_MS between touches, so a mini game stays at
// ACTIVE_FPS throughout. GAME_HOLD_MS is only there for a game left open and walked away from.
(() => {
    const ACTIVE_FPS = 30;
    const IDLE_FPS = 12;
    const HOLD_MS = 5000;
    const GAME_HOLD_MS = 120000;

    /** Pure: feed it input times; interval(now) is the milliseconds between frames to draw at. */
    function createPacer({ activeFps = ACTIVE_FPS, idleFps = IDLE_FPS, holdMs = HOLD_MS, gameHoldMs = GAME_HOLD_MS } = {}) {
        let held = false;
        let inGame = false;
        let last = -Infinity;
        return {
            down(now) { held = true; last = now; },
            up(now) { held = false; last = now; },
            poke(now) { last = now; },
            enterGame(now) { inGame = true; last = now; },
            leaveGame() { inGame = false; },
            active(now) { return held || now < last + (inGame ? gameHoldMs : holdMs); },
            interval(now) { return 1000 / (this.active(now) ? activeFps : idleFps); },
        };
    }

    /** Pure: is this Activities method the start of a mini game? Upstream names them all *Game (some *GameX, *GameX2). */
    const isGameEntry = (name) => /Game(X\d*)?$/.test(name) || name === 'goFishing';

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { createPacer, isGameEntry };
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

    // A mini game runs from the call that starts it until the game hands the controls back, which
    // every one of them does on the way out. Fishing instead ends in the place browser, which keeps
    // the controls, so that ends a game too.
    if (typeof Activities !== 'undefined') {
        for (const name of Object.getOwnPropertyNames(Activities)) {
            const start = Activities[name];
            if (typeof start !== 'function' || !isGameEntry(name)) continue;
            Activities[name] = function (...args) {
                pacer.enterGame(now());
                App.wakeFrame?.();
                return start.apply(this, args);
            };
        }
        const goToActivities = Activities.goToActivities;
        if (typeof goToActivities === 'function') {
            Activities.goToActivities = function (...args) {
                pacer.leaveGame();
                return goToActivities.apply(this, args);
            };
        }
    }
    const toggleGameplayControls = App.toggleGameplayControls;
    App.toggleGameplayControls = function (state, ...rest) {
        if (state) pacer.leaveGame();
        return toggleGameplayControls.call(this, state, ...rest);
    };

    App.frameInterval = () => pacer.interval(now());
})();
