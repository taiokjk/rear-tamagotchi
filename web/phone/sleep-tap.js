// A double tap on a screen where the pet is away and the only options are to wait or end it
// (App.handlers.is_inactivity_screen: work, vacation, the parents' house) puts the rear display to
// sleep, as Settings > sleep does; Settings cannot be reached from those screens. Nowhere else.
//
// The first tap still reaches the game (it opens the screen's "end early?" confirm); the whole second
// tap is swallowed before the game sees it, so it cannot press a button of that confirm, and the
// sleep closes the confirm. Waking (native, RearActivity) swallows its own double tap, so it never
// reaches this and the display does not go straight back to sleep.
(() => {
    // Android's ViewConfiguration: double-tap timeout 300 ms; slop 100 dp, taken here as 48 CSS px.
    const TIMEOUT_MS = 300;
    const TAP_MS = 300;
    const SLOP_PX = 48;

    /** Pure: feed it the primary pointer's downs and ups; down() is true for the second tap of a double tap. */
    function createDoubleTap({ timeoutMs = TIMEOUT_MS, tapMs = TAP_MS, slopPx = SLOP_PX } = {}) {
        let down = null;
        let lastTap = null;
        const near = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) <= slopPx;
        return {
            down(x, y, t) {
                const p = { x, y, t };
                const isDouble = !!(lastTap && t - lastTap.t <= timeoutMs && near(p, lastTap));
                lastTap = null;
                down = isDouble ? null : p;
                return isDouble;
            },
            up(x, y, t) {
                const p = { x, y, t };
                lastTap = down && t - down.t <= tapMs && near(p, down) ? p : null;
                down = null;
            },
            reset() {
                down = null;
                lastTap = null;
            },
        };
    }

    if (typeof module !== 'undefined' && module.exports) {
        module.exports = { createDoubleTap };
        return;
    }
    if (typeof App === 'undefined') return;

    const active = () => !!(App.handlers && App.handlers.is_inactivity_screen && App.handlers.is_inactivity_screen());
    const detector = createDoubleTap();
    const SWALLOW = ['pointerdown', 'pointerup', 'pointercancel', 'touchstart', 'touchend', 'touchcancel', 'mousedown', 'mouseup', 'click'];
    let swallowUntil = 0;

    const opts = { capture: true, passive: false };
    window.addEventListener('pointerdown', (e) => {
        if (!e.isPrimary) return;
        if (!active()) { detector.reset(); return; }
        if (!detector.down(e.clientX, e.clientY, e.timeStamp)) return;
        // The rest of this tap (up, the compatibility touch/mouse events, click) is swallowed too.
        swallowUntil = performance.now() + 600;
        App.handlers.rear_sleep();
    }, opts);
    window.addEventListener('pointerup', (e) => {
        if (e.isPrimary && performance.now() >= swallowUntil) detector.up(e.clientX, e.clientY, e.timeStamp);
    }, opts);
    window.addEventListener('pointercancel', () => detector.reset(), opts);
    for (const type of SWALLOW) {
        window.addEventListener(type, (e) => {
            if (performance.now() >= swallowUntil) return;
            e.stopImmediatePropagation();
            if (e.cancelable) e.preventDefault();
        }, opts);
    }
})();
