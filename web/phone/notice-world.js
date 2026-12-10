// Notifications in the pet's world: an envelope drops into the home scene, and if the user does not
// tap it within the window the pet carries the app's icon to the ring of slots by the cameras.
// notice-machine.js decides what happens; this file performs it. Everything from a notice is
// untrusted text: it only ever reaches the page through textContent or an <img>/CSS url that
// notices.js already validated as /notice-icons/<pkg>.png.
(() => {
    // App and Object2d are top-level consts in Tamaweb's classic scripts: globals, but not on window.
    if (typeof window === 'undefined' || typeof App === 'undefined' || !window.NoticeMachine || !window.PhoneWorld || !PhoneWorld.onNoticesChange) return;
    const { createNotices, carouselSlots, relativeTime, walkStatus } = window.NoticeMachine;

    const TICK_MS = 250;
    const ENVELOPE = { w: 22, h: 16, x: Math.round(window.PlayArea ? window.PlayArea.centreX(22) - 0.5 : 95), y: 30 };
    const WALK_SPEED = 0.03;
    const WALK_MAX_MS = 20000;
    const FLY_MS = 650;
    const IMG_DIR = '../phone/img/';

    const machine = createNotices({ windowMs: 8000, slots: 8, maxQueue: 3 });
    const store = () => PhoneWorld.notices();

    const sprites = {};
    for (const n of ['envelope', 'slot']) {
        const im = new Image();
        im.src = IMG_DIR + n + '.png';
        sprites[n] = im;
    }

    const el = (tag, cls, text) => {
        const e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined) e.textContent = text;
        return e;
    };
    const hue = (s) => { let h = 0; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) % 360; return h; };
    const initial = (n) => (n.app || n.pkg || '?').trim().charAt(0).toUpperCase() || '?';

    // ---- state of the page-side performance -------------------------------------------------
    let envelopeObj = null;
    let envelopeFor = null;
    let envelopeIcon = null;
    let walk = null; // {key, done}
    let letter = null; // {keys: string[], index: number, openedAt}
    const slotAt = new Map(); // pkg -> ring index
    const bump = new Set(); // pkgs whose slot just arrived, for the pop-in

    // ---- when the pet will not be walked anywhere ---------------------------------------------
    function petBusy() {
        const pet = App.pet;
        if (!pet || !App.scene || App.currentScene !== App.scene.home) return true;
        const s = pet.stats || {};
        if (s.is_sleeping || s.is_egg || s.is_dead || s.is_at_parents || s.is_at_vacation) return true;
        if (pet.isDuringScriptedState && pet.isDuringScriptedState()) return true;
        if (App.haveAnyDisplays && App.haveAnyDisplays()) return true;
        if (letter) return true;
        return false;
    }

    // The envelope can be drawn only in the home scene with nothing open over it; the machine's
    // tap window runs only while it is.
    function canShow() {
        return !!App.scene && App.currentScene === App.scene.home && !!App.currentSceneObject &&
            !(App.haveAnyDisplays && App.haveAnyDisplays()) && !letter;
    }

    // ---- envelope -----------------------------------------------------------------------------
    function makeCanvas(w, h) {
        const c = document.createElement('canvas');
        c.width = w;
        c.height = h;
        c.naturalWidth = w;
        c.naturalHeight = h;
        return c;
    }

    function drawEnvelope(notice, icon, withIcon) {
        const c = makeCanvas(ENVELOPE.w, ENVELOPE.h);
        const x = c.getContext('2d');
        x.imageSmoothingEnabled = false;
        if (sprites.envelope.complete && sprites.envelope.naturalWidth) x.drawImage(sprites.envelope, 0, 0);
        if (!withIcon) return c;
        x.imageSmoothingEnabled = true;
        x.imageSmoothingQuality = 'high';
        if (icon && icon.complete && icon.naturalWidth) {
            x.drawImage(icon, 13, 3, 7, 7);
        } else {
            x.fillStyle = 'hsl(' + hue(notice.pkg) + ' 55% 55%)';
            x.fillRect(13, 3, 7, 7);
        }
        return c;
    }

    // The sender's icon sits on the closed envelope as a DOM seal at device resolution, so a logo is
    // crisp; it follows the in-canvas envelope and never takes touches.
    let seal = null;
    let sealBadge = null;
    let sealCount = 1;
    let sealRaf = 0;
    const SEAL_CX = 11;
    const SEAL_CY = 8.5;
    const SEAL_GAME_PX = 10;

    function placeSeal() {
        sealRaf = 0;
        if (!seal) return;
        const o = envelopeObj;
        const canvas = App.drawer && App.drawer.canvas;
        if (!o || o.isRemoved || o.hidden || (walk && walk.key === envelopeFor) || !canvas) { seal.hidden = true; sealBadge.hidden = true; }
        else {
            const r = canvas.getBoundingClientRect();
            const k = r.width / canvas.width;
            if (!r.width || !Number.isFinite(o.x) || !Number.isFinite(o.y)) { seal.hidden = true; sealBadge.hidden = true; }
            else {
                const d = SEAL_GAME_PX * k;
                seal.hidden = false;
                seal.style.width = seal.style.height = d + 'px';
                seal.style.fontSize = Math.round(d * 0.5) + 'px';
                seal.style.left = (r.left + (o.x + SEAL_CX) * k - d / 2) + 'px';
                seal.style.top = (r.top + (o.y + SEAL_CY) * k - d / 2) + 'px';
                sealBadge.hidden = sealCount <= 1;
                sealBadge.textContent = String(sealCount);
                sealBadge.style.left = (parseFloat(seal.style.left) + d * 0.72) + 'px';
                sealBadge.style.top = (parseFloat(seal.style.top) - d * 0.3) + 'px';
            }
        }
        sealRaf = requestAnimationFrame(placeSeal);
    }

    function showSeal(notice, count) {
        hideSeal();
        sealCount = count || 1;
        seal = el('div', 'notice-seal');
        sealBadge = el('div', 'notice-badge notice-seal-count');
        sealBadge.hidden = true;
        PhoneWorld.showLogo(seal, notice);
        document.body.appendChild(seal);
        document.body.appendChild(sealBadge);
        placeSeal();
    }

    function hideSeal() {
        if (sealRaf) cancelAnimationFrame(sealRaf);
        sealRaf = 0;
        if (seal) seal.remove();
        if (sealBadge) sealBadge.remove();
        seal = null;
        sealBadge = null;
    }

    function removeEnvelope() {
        hideSeal();
        if (envelopeObj && !envelopeObj.isRemoved) envelopeObj.removeObject();
        envelopeObj = null;
        envelopeFor = null;
    }

    // A press that began on the envelope. Same pattern as the camera in room.js: the game's own
    // handlers must not also see the tap, and a finger dragged across it is not a tap.
    let pressedOnEnvelope = false;
    const onPress = (evt) => {
        pressedOnEnvelope = false;
        if (!envelopeObj || envelopeObj.isRemoved || envelopeObj.hidden) return;
        const canvas = App.drawer && App.drawer.canvas;
        const p = (evt.touches && evt.touches[0]) || evt;
        if (!canvas || !p || !Number.isFinite(p.clientX)) return;
        const r = canvas.getBoundingClientRect();
        if (!r.width || !r.height) return;
        const px = (p.clientX - r.left) * (canvas.width / r.width);
        const py = (p.clientY - r.top) * (canvas.height / r.height);
        pressedOnEnvelope = Object2d.checkAabbCollision({ x: px, y: py, width: 1, height: 1 }, envelopeObj.getBoundingBox());
    };
    const onRelease = () => { pressedOnEnvelope = false; };
    document.addEventListener('mousedown', onPress);
    document.addEventListener('touchstart', onPress);
    document.addEventListener('mouseup', onRelease);
    document.addEventListener('touchend', onRelease);
    document.addEventListener('touchcancel', onRelease);

    function showEnvelope(notice, count) {
        removeEnvelope();
        if (!canShow()) { machine.envelopeHidden(); return; }
        const scene = App.currentSceneObject;
        const icon = new Image();
        const o = new Object2d({
            x: ENVELOPE.x, y: -ENVELOPE.h, z: App.constants.ACTIVE_PET_Z + 0.2, parent: scene,
            bob: 0,
            onDraw: (me) => {
                if (walk && walk.key === notice.key) return;
                me.bob += 0.004 * App.deltaTime;
                const target = ENVELOPE.y + Math.sin(me.bob) * 1.2;
                me.x = ENVELOPE.x;
                me.y += (target - me.y) * Math.min(1, App.deltaTime * 0.01);
            },
        });
        o.image = drawEnvelope(notice, null, false);
        showSeal(notice, count);
        o.onClick = () => {
            if (!pressedOnEnvelope) return;
            pressedOnEnvelope = false;
            App.mouse.isDown = false;
            App.preventNextGameplayControl = true;
            perform(machine.tapEnvelope(Date.now()));
        };
        icon.onload = () => { if (!o.isRemoved) envelopeIcon = icon; };
        if (notice.icon) icon.src = notice.icon;
        envelopeObj = o;
        envelopeFor = notice.key;
        machine.envelopeShown(Date.now());
        const pet = App.pet;
        if (!petBusy() && pet) {
            try {
                pet.inverted = ENVELOPE.x > pet.x;
                if (typeof pet.showThought === 'function') pet.showThought('thought_exclaim', undefined, 3000);
            } catch (e) { console.warn('pet could not react to the envelope', e); }
        }
    }

    // A same-app notice joined (or left) the envelope on screen: the newest one now speaks for it.
    function updateEnvelope(notice, count) {
        if (!envelopeObj || envelopeObj.isRemoved) return;
        envelopeFor = notice.key;
        sealCount = count || 1;
        if (seal) PhoneWorld.showLogo(seal, notice);
    }

    // ---- the walk -----------------------------------------------------------------------------
    function startWalk(notice) {
        const pet = App.pet;
        if (!pet || !envelopeObj || envelopeObj.isRemoved || envelopeFor !== notice.key) {
            machine.walkDone(notice.key).forEach((e) => perform([e]));
            return;
        }
        const w = { key: notice.key, notice, finished: false, prevSpeed: pet.speedOverride, ours: null, startedAt: Date.now() };
        walk = w;
        const o = envelopeObj;
        o.image = drawEnvelope(notice, envelopeIcon, true);
        hideSeal();
        o.onDraw = (me) => {
            if (!walk || walk.key !== notice.key) return;
            const cell = (pet.spritesheet && pet.spritesheet.cellSize) || 32;
            me.x = pet.inverted ? pet.x + cell * 0.55 : pet.x - ENVELOPE.w * 0.55;
            me.y = pet.y + (pet.additionalY || 0) + cell * 0.3;
        };
        const end = () => finishWalk(w, notice);
        pet.speedOverride = WALK_SPEED;
        pet.stopMove();
        // The envelope hangs off the pet's left side, so stop short of the play area's edge to keep it out of the lens strip.
        pet.targetX = (window.PlayArea ? window.PlayArea.X : 51) + Math.ceil(ENVELOPE.w * 0.55) + 1;
        const driver = Pet.scriptedEventDrivers && Pet.scriptedEventDrivers.moveCheck;
        pet.triggerScriptedState('moving', WALK_MAX_MS, false, true, end, driver ? driver.bind({ pet }) : undefined);
        // triggerScriptedState wraps `end`; the wrapper is what the pet holds while the walk is ours.
        w.ours = pet.scriptedEventOnEndFn;
        // Nothing held: the pet refused the scripted state, so there is no walk to wait out.
        if (!w.ours) finishWalk(w, notice);
    }

    // Another scripted event (mailman, a fall, an activity) replaces ours without calling it. When the
    // pet holds something else the walk is over: file the icon and give the speed back, and leave
    // the other event alone.
    function checkWalk() {
        const w = walk;
        const pet = App.pet;
        if (!w || w.finished || !pet) return;
        const st = walkStatus(w.ours, pet.scriptedEventOnEndFn, w.startedAt, Date.now(), WALK_MAX_MS);
        if (st === 'taken') finishWalk(w, w.notice);
        else if (st === 'timeout') {
            try { pet.stopScriptedState(); } catch (e) { console.warn('could not stop the walk', e); }
            finishWalk(w, w.notice);
        }
    }

    function cancelWalk() {
        if (!walk) return;
        const w = walk;
        walk = null;
        w.finished = true;
        clearTimeout(w.landTimer);
        const pet = App.pet;
        if (pet) {
            pet.speedOverride = w.prevSpeed;
            if (w.ours && pet.scriptedEventOnEndFn === w.ours) pet.stopScriptedState();
        }
        document.querySelectorAll('.notice-fly[data-key]').forEach((f) => { if (f.dataset.key === w.key) f.remove(); });
    }

    function finishWalk(w, notice) {
        if (w.finished) return;
        w.finished = true;
        const pet = App.pet;
        if (pet) pet.speedOverride = w.prevSpeed;
        if (walk !== w) return;
        const from = envelopeRect();
        const fly = el('div', 'notice-fly');
        fly.dataset.key = w.key;
        PhoneWorld.showLogo(fly, notice);
        const layout = currentRing();
        const idx = slotIndexFor(notice.pkg, true);
        const to = layout.css[idx];
        const size = layout.sizeCss;
        fly.style.width = fly.style.height = size * 0.6 + 'px';
        fly.style.left = from.cx - (size * 0.6) / 2 + 'px';
        fly.style.top = from.cy - (size * 0.6) / 2 + 'px';
        document.body.appendChild(fly);
        removeEnvelope();
        void fly.offsetWidth;
        fly.style.left = to.x + size * 0.2 + 'px';
        fly.style.top = to.y + size * 0.2 + 'px';
        let landed = false;
        const land = () => {
            if (landed) return;
            landed = true;
            fly.remove();
            if (walk === w) walk = null;
            perform(machine.walkDone(w.key));
        };
        fly.addEventListener('transitionend', land);
        w.landTimer = setTimeout(land, FLY_MS + 150);
    }

    function envelopeRect() {
        const canvas = App.drawer && App.drawer.canvas;
        const r = canvas ? canvas.getBoundingClientRect() : { left: 0, top: 0, width: 972 };
        const k = canvas && canvas.width ? r.width / canvas.width || 6 : 6;
        if (!envelopeObj || envelopeObj.isRemoved) return { cx: r.left + 106 * k, cy: r.top + 38 * k };
        const b = envelopeObj.getBoundingBox();
        return { cx: r.left + (b.x + b.width / 2) * k, cy: r.top + (b.y + b.height / 2) * k };
    }

    // ---- carousel -----------------------------------------------------------------------------
    function currentRing() {
        const g = PhoneWorld.geometry || { widthPx: 976, heightPx: 596, cutoutPx: 300, bottomBlockedPx: 93 };
        const dpr = PhoneWorld.pxRatio ? PhoneWorld.pxRatio() : window.devicePixelRatio || 1;
        const ring = carouselSlots(g, 8);
        return {
            css: ring.positions.map((p) => ({ x: p.x / dpr, y: p.y / dpr })),
            sizeCss: ring.size / dpr,
        };
    }

    function slotIndexFor(pkg, reserve) {
        if (slotAt.has(pkg)) return slotAt.get(pkg);
        const used = new Set(slotAt.values());
        let i = 0;
        while (used.has(i)) i++;
        if (reserve) slotAt.set(pkg, i);
        return i;
    }

    function renderCarousel() {
        const host = document.getElementById('phone-carousel');
        if (!host) return;
        const list = machine.state().carousel;
        const live = new Set(list.map((e) => e.pkg));
        for (const pkg of Array.from(slotAt.keys())) if (!live.has(pkg)) slotAt.delete(pkg);
        const layout = currentRing();
        const have = new Map();
        host.querySelectorAll('.notice-slot').forEach((s) => have.set(s.dataset.pkg, s));
        for (const [pkg, s] of have) if (!live.has(pkg)) s.remove();
        for (const entry of list) {
            const i = slotIndexFor(entry.pkg, true);
            const pos = layout.css[i % layout.css.length];
            let s = have.get(entry.pkg);
            const isNew = !s;
            if (!s) {
                s = el('button', 'notice-slot');
                s.type = 'button';
                s.dataset.pkg = entry.pkg;
                s.addEventListener('click', (ev) => { ev.stopPropagation(); perform(machine.tapSlot(entry.pkg)); });
                for (const t of ['mousedown', 'mouseup', 'touchstart', 'touchend']) s.addEventListener(t, (ev) => ev.stopPropagation());
                s.appendChild(el('span', 'notice-slot-icon'));
                s.appendChild(el('span', 'notice-badge notice-slot-count'));
                host.appendChild(s);
            }
            s.style.left = pos.x + 'px';
            s.style.top = pos.y + 'px';
            s.style.width = s.style.height = layout.sizeCss + 'px';
            const known = store().find((n) => entry.keys.includes(n.key));
            const app = (known && known.app) || entry.pkg;
            s.setAttribute('aria-label', app + (entry.keys.length > 1 ? ', ' + entry.keys.length + ' notifications' : ''));
            const icon = s.firstChild;
            const shown = icon.dataset.shown;
            const want = entry.icon + '|' + (known ? known.app : '');
            if (shown !== want) {
                icon.dataset.shown = want;
                PhoneWorld.showLogo(icon, { app: known ? known.app : '', pkg: entry.pkg, icon: entry.icon });
            }
            const badge = s.lastChild;
            badge.textContent = entry.keys.length > 1 ? String(entry.keys.length) : '';
            badge.hidden = entry.keys.length <= 1;
            if (isNew) { s.classList.add('pop'); setTimeout(() => s.classList.remove('pop'), 400); }
        }
    }

    // ---- letter -------------------------------------------------------------------------------
    let letterEl = null;

    function letterNotices() {
        if (!letter) return [];
        const held = new Map(store().map((n) => [n.key, n]));
        return letter.keys.map((k) => held.get(k)).filter((n) => n && machine.notice(n.key));
    }

    // Closing a letter without dismissing it leaves the notice on the phone, so it goes into the
    // carousel (no walk) rather than out of the pet's world.
    function closeLetter() {
        letter = null;
        if (letterEl) letterEl.remove();
        letterEl = null;
        perform(machine.closeLetter());
    }

    function ensureLetterEl() {
        if (letterEl) return letterEl;
        const root = el('div', 'notice-letter');
        root.id = 'notice-letter';
        root.setAttribute('role', 'dialog');
        for (const t of ['mousedown', 'mouseup', 'touchstart', 'touchend', 'mousemove', 'touchmove']) root.addEventListener(t, (ev) => ev.stopPropagation());
        wireSwipe(root);
        document.body.appendChild(root);
        letterEl = root;
        return root;
    }

    function renderLetter() {
        if (!letter) return;
        const list = letterNotices();
        if (!list.length) { closeLetter(); return; }
        letter.index = Math.max(0, Math.min(letter.index, list.length - 1));
        const n = list[letter.index];
        letter.keys = list.map((x) => x.key);
        const root = ensureLetterEl();
        root.replaceChildren();

        const head = el('div', 'notice-head');
        const ic = el('div', 'notice-head-icon');
        PhoneWorld.showLogo(ic, n);
        head.appendChild(ic);
        const meta = el('div', 'notice-head-meta');
        meta.appendChild(el('div', 'notice-app', n.app || n.pkg));
        const when = el('div', 'notice-when', relativeTime(n.postedAt, Date.now()));
        when.dataset.posted = String(n.postedAt);
        meta.appendChild(when);
        head.appendChild(meta);
        if (list.length > 1) {
            const nav = el('div', 'notice-nav');
            const prev = el('button', 'notice-btn notice-nav-btn', '\u2039');
            const next = el('button', 'notice-btn notice-nav-btn', '\u203A');
            prev.type = next.type = 'button';
            prev.setAttribute('aria-label', 'Previous');
            next.setAttribute('aria-label', 'Next');
            prev.disabled = letter.index === 0;
            next.disabled = letter.index === list.length - 1;
            prev.addEventListener('click', () => { letter.index--; renderLetter(); });
            next.addEventListener('click', () => { letter.index++; renderLetter(); });
            nav.appendChild(prev);
            nav.appendChild(el('span', 'notice-count', letter.index + 1 + '/' + list.length));
            nav.appendChild(next);
            head.appendChild(nav);
        }
        root.appendChild(head);

        const body = el('div', 'notice-body');
        if (n.title) body.appendChild(el('div', 'notice-title', n.title));
        const lines = n.lines.filter((l) => l);
        if (lines.length) {
            const ul = el('ul', 'notice-lines');
            for (const l of lines) ul.appendChild(el('li', '', l));
            body.appendChild(ul);
        } else if (n.text) {
            body.appendChild(el('div', 'notice-text', n.text));
        }
        if (body.childNodes.length) root.appendChild(body);

        const actions = el('div', 'notice-actions');
        const open = el('button', 'notice-btn', 'Open on phone');
        const dismiss = el('button', 'notice-btn', 'Dismiss');
        const close = el('button', 'notice-btn', 'Close');
        open.type = dismiss.type = close.type = 'button';
        open.addEventListener('click', () => { PhoneWorld.openNotice(n.key); closeLetter(); });
        dismiss.addEventListener('click', () => {
            PhoneWorld.dismissNotice(n.key);
            perform(machine.removed(n.key));
            renderLetter();
        });
        close.addEventListener('click', closeLetter);
        actions.append(open, dismiss, close);
        root.appendChild(actions);
        if (list.length > 1) root.dataset.paged = '1';
    }

    // Swipe left/right on the letter body pages through the notices (left = older); a mostly
    // vertical drag is the body scrolling and is left alone.
    function wireSwipe(root) {
        let x0 = null, y0 = 0;
        root.addEventListener('touchstart', (ev) => { const t = ev.touches[0]; x0 = t.clientX; y0 = t.clientY; }, { passive: true });
        root.addEventListener('touchend', (ev) => {
            if (x0 === null || !letter) return;
            const t = ev.changedTouches[0];
            const dx = t.clientX - x0, dy = t.clientY - y0;
            x0 = null;
            if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
            const next = letter.index + (dx < 0 ? 1 : -1);
            if (next < 0 || next >= letter.keys.length) return;
            letter.index = next;
            renderLetter();
        });
    }

    function openLetter(notices, index) {
        letter = { keys: notices.map((n) => n.key), index: index || 0 };
        renderLetter();
    }

    // ---- effects --------------------------------------------------------------------------------
    function perform(effects) {
        for (const e of effects) {
            try {
                switch (e.type) {
                    case 'showEnvelope': showEnvelope(e.notice, e.count); break;
                    case 'updateEnvelope': updateEnvelope(e.notice, e.count); break;
                    case 'hideEnvelope': cancelWalk(); removeEnvelope(); break;
                    case 'walkToCarousel': startWalk(e.notice); break;
                    case 'openLetter': openLetter(e.notices, e.index); break;
                    case 'placeInCarousel':
                    case 'removeFromCarousel': break;
                    default: console.warn('unknown notice effect', e);
                }
            } catch (err) { console.warn('notice effect failed', e && e.type, err); }
        }
        if (effects.length) renderCarousel();
    }

    // ---- inputs ---------------------------------------------------------------------------------
    PhoneWorld.onNoticesChange((ev) => {
        const now = Date.now();
        const fx = [];
        if (ev.type === 'added') {
            fx.push(...machine.arrive(ev.notice, now, petBusy()));
        } else if (ev.type === 'removed') {
            fx.push(...machine.removed(ev.key));
        } else {
            fx.push(...machine.syncActive(ev.notices.map((n) => n.key)));
            for (const n of ev.notices) fx.push(...machine.arrive(n, now, petBusy()));
        }
        perform(fx);
        if (letter) renderLetter();
        else renderCarousel();
    });

    // The envelope lives in a scene object the game removes on every scene change; this puts it
    // back when the pet is home again and the notice is still waiting.
    function ensureEnvelope() {
        const a = machine.state().active;
        if (!a || machine.isWalking()) return;
        const intact = envelopeObj && !envelopeObj.isRemoved && envelopeFor === a.key && envelopeObj.parent === App.currentSceneObject;
        if (!canShow()) {
            if (envelopeObj) removeEnvelope();
            machine.envelopeHidden();
            return;
        }
        if (!intact) showEnvelope(a, machine.state().activeCount);
    }

    setInterval(() => {
        try {
            checkWalk();
            const fx = machine.tick(Date.now(), petBusy());
            perform(fx);
            ensureEnvelope();
            if (letterEl) {
                const t = letterEl.querySelector('.notice-when');
                if (t) {
                    const s = relativeTime(Number(t.dataset.posted), Date.now());
                    if (t.textContent !== s) t.textContent = s;
                }
            }
        } catch (e) { console.warn('notice tick failed', e); }
    }, TICK_MS);

    window.addEventListener('resize', renderCarousel);
    PhoneWorld.noticeWorld = { machine, petBusy, perform, letterOpen: () => !!letter };
})();
