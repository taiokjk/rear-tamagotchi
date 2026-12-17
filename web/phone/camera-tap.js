// Pure geometry for the camera's tap area, in game pixels. The camera sprite is only 18x13, far
// smaller than a fingertip, so the area around it is grown (but never into another wall item).
(() => {
    const MIN_SIZE = 28;

    const right = (b) => b.x + b.width;
    const bottom = (b) => b.y + b.height;
    const intersects = (a, b) => a.x < right(b) && b.x < right(a) && a.y < bottom(b) && b.y < bottom(a);

    function fitAxis(pos, size, lo, hi) {
        if (size >= hi - lo) return [lo, hi - lo];
        const p = Math.min(Math.max(pos, lo), hi - size);
        return [p, size];
    }

    // Grows camBox to at least MIN_SIZE square, centred on it; slides (not shrinks) to stay inside
    // gameBox, then trims away from every other box it would touch, never into camBox itself.
    function tapArea(camBox, otherBoxes, gameBox) {
        const w = Math.max(camBox.width, MIN_SIZE);
        const h = Math.max(camBox.height, MIN_SIZE);
        const cx = camBox.x + camBox.width / 2;
        const cy = camBox.y + camBox.height / 2;
        const [x, fw] = fitAxis(cx - w / 2, w, gameBox.x, right(gameBox));
        const [y, fh] = fitAxis(cy - h / 2, h, gameBox.y, bottom(gameBox));
        let a = { x, y, width: fw, height: fh };
        // The item's own box always stays inside its area: a neighbour level with it (the thermometer
        // beside the light switch in home 02) once trimmed the area to a 1 px sliver above the switch.
        const keeps = (r) => r.width > 0 && r.height > 0 && r.x <= camBox.x && r.y <= camBox.y && right(r) >= right(camBox) && bottom(r) >= bottom(camBox);
        for (const o of otherBoxes || []) {
            if (!intersects(a, o)) continue;
            const cuts = [
                { ...a, width: o.x - a.x },
                { ...a, x: right(o), width: right(a) - right(o) },
                { ...a, height: o.y - a.y },
                { ...a, y: bottom(o), height: bottom(a) - bottom(o) },
            ].filter(keeps);
            // Whichever cut leaves the most to tap.
            if (cuts.length) { a = cuts.sort((p, q) => q.width * q.height - p.width * p.height)[0]; continue; }
            // The neighbour overlaps the item itself: cut along the side it sits on, whichever overlaps least.
            const fallback = [];
            if (o.x + o.width / 2 >= cx) fallback.push({ d: right(a) - o.x, f: () => { a = { ...a, width: o.x - a.x }; } });
            else fallback.push({ d: right(o) - a.x, f: () => { const nx = right(o); a = { ...a, x: nx, width: right(a) - nx }; } });
            if (o.y + o.height / 2 >= cy) fallback.push({ d: bottom(a) - o.y, f: () => { a = { ...a, height: o.y - a.y }; } });
            else fallback.push({ d: bottom(o) - a.y, f: () => { const ny = bottom(o); a = { ...a, y: ny, height: bottom(a) - ny }; } });
            fallback.sort((p, q) => p.d - q.d)[0].f();
        }
        return a;
    }

    function cameraHit(point, area, menuOpen) {
        if (menuOpen || !area || !point) return false;
        return point.x >= area.x && point.x < right(area) && point.y >= area.y && point.y < bottom(area);
    }

    // Tamaweb removes its screens/menus on close (display.close() or remove()), and can hide them
    // with style.display or the .hidden class (display:none !important), so visibility is judged
    // from the computed style and the layout box, not from inline style alone.
    const IGNORED_CLASSES = ['full-device-overlay', 'save-indicator', 'ringing-phone'];
    function overlayOpen(children, getStyle) {
        return [...(children || [])].some((el) => {
            if (el.tagName === 'CANVAS') return false;
            if (IGNORED_CLASSES.some((c) => el.classList && el.classList.contains(c))) return false;
            if (el.hidden === true) return false;
            const s = getStyle(el) || {};
            if (s.display === 'none' || s.visibility === 'hidden') return false;
            return typeof el.getClientRects !== 'function' || el.getClientRects().length > 0;
        });
    }

    // Pure gesture state machine. Events are { src: 'pointer'|'touch'|'mouse'|'click', points:
    // [{ id, x, y }], dpr } in client pixels; every method returns { swallow, open }. Only the
    // finger that went down on the camera is tracked; other ids and later touches are ignored.
    function createGesture(options) {
        const o = Object.assign({ now: Date.now, hit: () => false, busy: () => false, slopPx: 24, idleMs: 5000, tailMs: 700 }, options);
        let active = null;
        let tail = null;
        const NO = { swallow: false, open: false };
        const SWALLOW = { swallow: true, open: false };
        const dist = (ev, p, q) => Math.hypot(p.x - q.x, p.y - q.y) * (ev.dpr || 1);
        const first = (ev) => (ev.points && ev.points[0]) || null;
        const near = (ev, p, ref) => !!p && dist(ev, p, ref) <= o.slopPx;
        const key = (src, id) => src + ':' + id;

        function tick() {
            const t = o.now();
            if (active && t - active.at > o.idleMs) active = null;
            if (tail && t >= tail.until) tail = null;
        }
        const ownPoint = (ev) => {
            if (!active) return null;
            if (ev.src === 'mouse') return active.ids.mouse ? first(ev) : null;
            return (ev.points || []).find((p) => p.id === active.ids[ev.src]) || null;
        };
        function end(ok) {
            tail = { x: active.x, y: active.y, until: o.now() + o.tailMs, keys: new Set(Object.entries(active.ids).map(([s, i]) => key(s, i))) };
            active = null;
            return { swallow: true, open: ok };
        }

        return {
            down(ev) {
                tick();
                const p = first(ev);
                if (!p) return NO;
                if (active) {
                    if (ev.src === 'mouse') {
                        if (!near(ev, p, active)) return NO;
                        active.ids.mouse = 'mouse';
                        return SWALLOW;
                    }
                    const have = active.ids[ev.src];
                    if (have === p.id) return SWALLOW;
                    if (have === undefined && near(ev, p, active)) { active.ids[ev.src] = p.id; return SWALLOW; }
                    return NO;
                }
                if (ev.src === 'mouse' && tail && near(ev, p, tail)) return SWALLOW;
                if (!o.hit(p)) return NO;
                active = { x: p.x, y: p.y, at: o.now(), cancelled: !!o.busy(), ids: { [ev.src]: ev.src === 'mouse' ? 'mouse' : p.id } };
                return SWALLOW;
            },
            move(ev) {
                tick();
                const p = ownPoint(ev);
                if (!p) {
                    return ev.src === 'mouse' && !active && tail && near(ev, first(ev), tail) ? SWALLOW : NO;
                }
                active.at = o.now();
                if (!near(ev, p, active)) active.cancelled = true;
                return SWALLOW;
            },
            up(ev) {
                tick();
                if (active) {
                    const p = ownPoint(ev) || (ev.src === 'mouse' && near(ev, first(ev), active) ? first(ev) : null);
                    if (!p) return NO;
                    return end(!active.cancelled && near(ev, p, active));
                }
                if (!tail) return NO;
                if (ev.src === 'mouse') return near(ev, first(ev), tail) ? SWALLOW : NO;
                return (ev.points || []).some((p) => tail.keys.has(key(ev.src, p.id))) ? SWALLOW : NO;
            },
            cancel(ev) {
                tick();
                if (!active || !ownPoint(ev)) return NO;
                return end(false);
            },
            click(ev) {
                tick();
                if (active) return SWALLOW;
                return tail && near(ev, first(ev), tail) ? SWALLOW : NO;
            },
            reset() { active = null; tail = null; },
        };
    }

    const api = { MIN_SIZE, tapArea, cameraHit, overlayOpen, createGesture };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.CameraTap = api;
})();
