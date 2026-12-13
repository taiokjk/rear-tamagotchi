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
        // Apps held for the carousel; only as many as have a slot are drawn, the rest wait their turn.
        // This cap only bounds memory, well above the relay's 8 apps.
        const maxApps = opts.maxApps ?? 64;
        const maxQueue = opts.maxQueue ?? 3;

        let active = null; // the newest notice of the envelope on screen
        let members = []; // every notice grouped on that envelope (same pkg), oldest first
        let deadline = null; // null until the envelope is on screen
        let shownAt = null; // when the envelope was first armed; joins can stretch the window to 2 x windowMs from here
        let walking = false;
        let queue = []; // waiting envelopes, one per app: {pkg, members}
        let clock = 0;
        const carousel = new Map(); // pkg -> {pkg, icon, keys, seq}; order by `ranked()`, not insertion
        let seq = 0; // bumped on every filing: the tie-break when postedAt does not tell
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

        const latest = (e) => e.keys.reduce((m, k) => Math.max(m, (known.get(k) || {}).postedAt || 0), 0);
        /** Carousel entries newest first: by their newest notice's postedAt, then by when they were filed. */
        const ranked = () => Array.from(carousel.values())
            .map((e) => ({ e, t: latest(e) }))
            .sort((a, b) => (b.t - a.t) || (b.e.seq - a.e.seq))
            .map((x) => x.e);

        function place(n, fx) {
            known.set(n.key, n);
            const e = carousel.get(n.pkg);
            if (e) {
                if (!e.keys.includes(n.key)) e.keys.push(n.key);
                if (n.icon) e.icon = n.icon;
                e.seq = ++seq;
            } else {
                if (carousel.size >= maxApps) evict(ranked().pop().pkg, fx);
                carousel.set(n.pkg, { pkg: n.pkg, icon: n.icon, keys: [n.key], seq: ++seq });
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

        const setActive = (group) => { members = group.members; active = members[members.length - 1]; };
        const swap = (list, n) => list.map((q) => (q.key === n.key ? n : q));
        const sizeFx = () => ({ type: 'updateEnvelope', notice: active, count: members.length });

        function promote(now, fx) {
            if (active || !queue.length) return;
            setActive(queue.shift());
            deadline = null;
            walking = false;
            fx.push({ type: 'showEnvelope', notice: active, count: members.length });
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
                    if (active && members.some((m) => m.key === n.key)) {
                        members = swap(members, n);
                        if (active.key === n.key) active = n;
                    }
                    queue.forEach((g) => { g.members = swap(g.members, n); });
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
            const waiting = queue.find((g) => g.pkg === n.pkg);
            if (active && active.pkg === n.pkg) {
                members = members.concat(n);
                if (!walking) active = n; // a walk in progress keeps the notice it set out with
                if (!walking && deadline !== null) deadline = Math.min(now + windowMs, shownAt + 2 * windowMs);
                fx.push(sizeFx());
            } else if (waiting) {
                waiting.members.push(n);
            } else if (!active) {
                setActive({ pkg: n.pkg, members: [n] });
                deadline = null;
                walking = false;
                fx.push({ type: 'showEnvelope', notice: n, count: 1 });
            } else if (queue.length < maxQueue) {
                queue.push({ pkg: n.pkg, members: [n] });
            } else {
                place(n, fx);
            }
            return fx;
        }

        function envelopeShown(now) {
            clock = now;
            if (active && !walking && deadline === null) {
                deadline = now + windowMs;
                shownAt = now;
            }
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
                const all = members;
                active = null;
                members = [];
                fx.push({ type: 'hideEnvelope' });
                all.forEach((m) => place(m, fx));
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
            const all = members.map((m, i) => ({ m, i })).sort((a, b) => (b.m.postedAt - a.m.postedAt) || (b.i - a.i)).map((x) => x.m);
            active = null;
            members = [];
            walking = false;
            for (const n of all) {
                reading.set(n.key, n);
                seen.set(n.key, n.postedAt);
            }
            while (seen.size > SEEN_MAX) seen.delete(seen.keys().next().value);
            const fx = [{ type: 'openLetter', notices: all, index: 0 }, { type: 'hideEnvelope' }];
            promote(now, fx);
            return fx;
        }

        /** The letter closed with its notices still on the phone: they go into the carousel, no walk. */
        function closeLetter() {
            const fx = [];
            for (const [key, n] of Array.from(reading)) {
                reading.delete(key);
                if (known.has(key) && !slotOf(key) && !members.some((m) => m.key === key)) place(n, fx);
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
            queue.forEach((g) => { g.members = g.members.filter((q) => q.key !== key); });
            queue = queue.filter((g) => g.members.length);
            if (active && members.some((m) => m.key === key)) {
                members = members.filter((m) => m.key !== key);
                if (!members.length) {
                    active = null;
                    walking = false;
                    fx.push({ type: 'hideEnvelope' });
                    promote(clock, fx);
                } else {
                    active = members[members.length - 1];
                    fx.push(sizeFx());
                }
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
            if (!active || !walking || !members.some((m) => m.key === key)) return [];
            const all = members;
            active = null;
            members = [];
            walking = false;
            const fx = [];
            all.forEach((m) => place(m, fx));
            promote(clock, fx);
            return fx;
        }

        function state() {
            return {
                active,
                queue: queue.map((g) => g.members[g.members.length - 1]),
                activeCount: members.length,
                queueCounts: queue.map((g) => g.members.length),
                // Newest first: slot 0 (the top one) gets the newest app, and what has no slot is the oldest.
                carousel: ranked().map((e) => ({ pkg: e.pkg, icon: e.icon, keys: e.keys.slice() })),
            };
        }

        return { arrive, tick, tapEnvelope, tapSlot, closeLetter, envelopeShown, envelopeHidden, removed, syncActive, walkDone, state, isWalking: () => walking, notice: (k) => known.get(k) || null };
    }

    // Measured from a photo of the 18 Pro Max (about 8 px off); web/phone/geometry.js carries the same table.
    const LENSES_976 = [{ cx: 145, cy: 143, r: 133 }, { cx: 141, cy: 444, r: 134 }];
    // The 18 Pro Max's rear digitizer stops short of the lens column: nothing left of about this x takes a
    // touch, the strip between the lenses included (from a photo, so a few px off).
    const TOUCH_LEFT_976 = 284;
    const SLOT_SIZE = 48;
    const SLOT_GAP = 2;

    function lensesFor(g) {
        if (Array.isArray(g.lenses) && g.lenses.length) return g.lenses;
        if (g.widthPx === 976 && g.heightPx === 596) return LENSES_976;
        const r = g.cutoutPx * 0.44;
        return [0.24, 0.745].map((f) => ({ cx: g.cutoutPx / 2, cy: g.heightPx * f, r }));
    }

    /** Leftmost device x that takes touches; unmeasured rears assume the lenses' outer edge. */
    function touchLeftFor(g, lenses = lensesFor(g)) {
        if (Number.isFinite(g.touchLeftPx)) return g.touchLeftPx;
        if (g.widthPx === 976 && g.heightPx === 596) return TOUCH_LEFT_976;
        return Math.ceil(Math.max(...lenses.map((l) => l.cx + l.r)));
    }

    /**
     * Where the carousel's slots go, in device pixels (top-left corners), first = top. Only the
     * touchable panel counts: a single column starting at the touch cutoff, beside the bottom lens,
     * from that lens's top down to the blocked bottom band, spread evenly. Whatever does not fit is
     * not shown (see state().carousel's order).
     */
    function carouselSlots(g, count = 8) {
        const lenses = lensesFor(g);
        const bottomLens = lenses.reduce((a, b) => (b.cy > a.cy ? b : a));
        const size = SLOT_SIZE;
        const x = touchLeftFor(g, lenses);
        const top = Math.max(0, Math.round(bottomLens.cy - bottomLens.r));
        const bottom = g.heightPx - (g.bottomBlockedPx ?? 93);
        const room = bottom - top;
        const n = Math.max(0, Math.min(count, Math.floor((room + SLOT_GAP) / (size + SLOT_GAP))));
        const step = n > 1 ? (room - size) / (n - 1) : 0;
        const positions = [];
        for (let i = 0; i < n; i++) positions.push({ x, y: Math.round(top + i * step) });
        return { size, positions };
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

    const api = { createNotices, carouselSlots, ringLayout: carouselSlots, touchLeftFor, relativeTime, walkStatus };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.NoticeMachine = api;
})();
