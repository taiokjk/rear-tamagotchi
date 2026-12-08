// The life of a notification in the pet's world, as pure transitions: an envelope appears, the user
// has a window to tap it, otherwise the pet carries the app's icon to the carousel around the
// cameras. Nothing here touches the page; every transition takes the wall-clock `now` and returns
// the effects for notice-world.js to perform. Deadlines are wall-clock (postedAt / now), never
// timers, so a suspended or throttled page resolves correctly on its next tick. The window is armed
// by envelopeShown(): it runs only while the envelope is actually on screen, and envelopeHidden()
// (a menu or another scene covered it) disarms it, so the next showing gets a full window again.
(() => {
    const SEEN_MAX = 128;

    function createNotices(opts = {}) {
        const windowMs = opts.windowMs ?? 8000;
        const slots = opts.slots ?? 8;
        const maxQueue = opts.maxQueue ?? 3;

        let active = null;
        let deadline = null; // null until the envelope is on screen
        let walking = false;
        let queue = [];
        let clock = 0;
        const carousel = new Map(); // pkg -> {pkg, icon, keys}, oldest slot first
        const known = new Map(); // key -> latest copy of every notice held here
        const reading = new Map(); // opened from an envelope, still on the phone: filed when the letter closes
        const seen = new Map(); // key -> postedAt of notices the user already opened

        const fresh = (n, now) => !(n.postedAt > 0) || now - n.postedAt < windowMs;
        const slotOf = (key) => { for (const e of carousel.values()) if (e.keys.includes(key)) return e; return null; };

        function evict(pkg, fx) {
            const e = carousel.get(pkg);
            if (!e) return;
            for (const k of e.keys) known.delete(k);
            carousel.delete(pkg);
            fx.push({ type: 'removeFromCarousel', pkg });
        }

        function place(n, fx) {
            known.set(n.key, n);
            const e = carousel.get(n.pkg);
            if (e) {
                if (!e.keys.includes(n.key)) e.keys.push(n.key);
                if (n.icon) e.icon = n.icon;
            } else {
                if (carousel.size >= slots) evict(carousel.keys().next().value, fx);
                carousel.set(n.pkg, { pkg: n.pkg, icon: n.icon, keys: [n.key] });
            }
            fx.push({ type: 'placeInCarousel', pkg: n.pkg });
        }

        function detach(key, fx) {
            const e = slotOf(key);
            if (!e) return;
            e.keys = e.keys.filter((k) => k !== key);
            if (!e.keys.length) {
                carousel.delete(e.pkg);
                fx.push({ type: 'removeFromCarousel', pkg: e.pkg });
            }
        }

        function promote(now, fx) {
            if (active || !queue.length) return;
            active = queue.shift();
            deadline = null;
            walking = false;
            fx.push({ type: 'showEnvelope', notice: active });
        }

        function arrive(n, now) {
            clock = now;
            const fx = [];
            const prev = known.get(n.key);
            if (prev) {
                const reposted = n.postedAt > 0 && n.postedAt > prev.postedAt && fresh(n, now) && slotOf(n.key);
                if (!reposted) {
                    known.set(n.key, n);
                    if (reading.has(n.key)) reading.set(n.key, n);
                    if (active && active.key === n.key) active = n;
                    queue = queue.map((q) => (q.key === n.key ? n : q));
                    const e = slotOf(n.key);
                    if (e && n.icon) e.icon = n.icon;
                    return fx;
                }
                detach(n.key, fx);
                known.delete(n.key);
            }
            if (seen.has(n.key) && n.postedAt <= seen.get(n.key)) return fx;
            if (!fresh(n, now)) { place(n, fx); return fx; }
            known.set(n.key, n);
            if (!active) {
                active = n;
                deadline = null;
                walking = false;
                fx.push({ type: 'showEnvelope', notice: n });
            } else if (queue.length < maxQueue) {
                queue.push(n);
            } else {
                place(n, fx);
            }
            return fx;
        }

        function envelopeShown(now) {
            clock = now;
            if (active && !walking && deadline === null) deadline = now + windowMs;
            return [];
        }

        function envelopeHidden() {
            if (active && !walking) deadline = null;
            return [];
        }

        function tick(now, petBusy) {
            clock = now;
            if (!active || walking || deadline === null || now < deadline) return [];
            const fx = [];
            const n = active;
            if (petBusy) {
                active = null;
                fx.push({ type: 'hideEnvelope' });
                place(n, fx);
                promote(now, fx);
            } else {
                walking = true;
                fx.push({ type: 'walkToCarousel', notice: n });
            }
            return fx;
        }

        function tapEnvelope(now) {
            clock = now;
            if (!active) return [];
            const n = active;
            active = null;
            walking = false;
            reading.set(n.key, n);
            seen.set(n.key, n.postedAt);
            while (seen.size > SEEN_MAX) seen.delete(seen.keys().next().value);
            const fx = [{ type: 'openLetter', notices: [n], index: 0 }, { type: 'hideEnvelope' }];
            promote(now, fx);
            return fx;
        }

        /** The letter closed with its notices still on the phone: they go into the carousel, no walk. */
        function closeLetter() {
            const fx = [];
            for (const [key, n] of Array.from(reading)) {
                reading.delete(key);
                if (known.has(key) && !slotOf(key) && !(active && active.key === key)) place(n, fx);
            }
            return fx;
        }

        function tapSlot(pkg) {
            const e = carousel.get(pkg);
            if (!e) return [];
            const notices = e.keys.map((k) => known.get(k)).filter(Boolean)
                .map((n, i) => ({ n, i }))
                .sort((a, b) => (b.n.postedAt - a.n.postedAt) || (b.i - a.i))
                .map((x) => x.n);
            return notices.length ? [{ type: 'openLetter', notices, index: 0 }] : [];
        }

        function removed(key) {
            const fx = [];
            known.delete(key);
            reading.delete(key);
            seen.delete(key);
            queue = queue.filter((q) => q.key !== key);
            if (active && active.key === key) {
                active = null;
                walking = false;
                fx.push({ type: 'hideEnvelope' });
                promote(clock, fx);
            }
            detach(key, fx);
            return fx;
        }

        function syncActive(keys) {
            const have = new Set(keys);
            const fx = [];
            for (const k of Array.from(known.keys())) if (!have.has(k)) fx.push(...removed(k));
            for (const k of Array.from(seen.keys())) if (!have.has(k)) seen.delete(k);
            return fx;
        }

        function walkDone(key) {
            if (!active || !walking || active.key !== key) return [];
            const n = active;
            active = null;
            walking = false;
            const fx = [];
            place(n, fx);
            promote(clock, fx);
            return fx;
        }

        function state() {
            return {
                active,
                queue: queue.slice(),
                carousel: Array.from(carousel.values()).map((e) => ({ pkg: e.pkg, icon: e.icon, keys: e.keys.slice() })),
            };
        }

        return { arrive, tick, tapEnvelope, tapSlot, closeLetter, envelopeShown, envelopeHidden, removed, syncActive, walkDone, state, isWalking: () => walking, notice: (k) => known.get(k) || null };
    }

    /** Where the carousel's slots go, in device pixels: a ring in the lens column, above the blocked band. */
    function ringLayout(g, count = 8) {
        const size = 60;
        const pad = 6;
        const half = size / 2;
        const blocked = g.bottomBlockedPx ?? 93;
        const lastY = g.heightPx - blocked;
        const radius = Math.max(40, Math.min(110, g.cutoutPx / 2 - half - pad));
        const cx = Math.min(Math.max(g.lensCxPx ?? g.cutoutPx / 2, radius + half + pad), g.cutoutPx - radius - half - pad);
        const wantY = g.lensCyPx ?? g.heightPx / 2;
        const cy = Math.min(Math.max(wantY, radius + half + pad), lastY - radius - half - pad);
        const positions = [];
        for (let i = 0; i < count; i++) {
            const a = (i * 2 * Math.PI) / count - Math.PI / 2;
            positions.push({ x: Math.round(cx + radius * Math.cos(a) - half), y: Math.round(cy + radius * Math.sin(a) - half) });
        }
        return { size, radius, cx, cy, positions };
    }

    function relativeTime(postedAt, now) {
        if (!(postedAt > 0)) return '';
        const d = Math.max(0, now - postedAt);
        if (d < 60000) return 'just now';
        if (d < 3600000) return Math.floor(d / 60000) + ' min ago';
        if (d < 86400000) return Math.floor(d / 3600000) + ' h ago';
        return Math.floor(d / 86400000) + ' d ago';
    }

    /**
     * What became of the walk we started, given the end function we installed and the one the pet
     * holds now. Another scripted event (mailman, a fall, an activity) replaces it without calling
     * ours, so the walk is over the moment the pet holds something else.
     */
    function walkStatus(ours, current, startedAt, now, maxMs) {
        if (!ours || current !== ours) return 'taken';
        if (now - startedAt >= maxMs) return 'timeout';
        return 'running';
    }

    const api = { createNotices, ringLayout, relativeTime, walkStatus };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.NoticeMachine = api;
})();
