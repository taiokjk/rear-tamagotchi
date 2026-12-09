// Notifications in the pet's world: an envelope drops into the home scene, and if the user does not
// tap it within the window the pet carries the app's icon to the ring of slots by the cameras.
// notice-machine.js decides what happens; this file performs it. Everything from a notice is
// untrusted text: it only ever reaches the page through textContent or an <img>/CSS url that
// notices.js already validated as /notice-icons/<pkg>.png.
(() => {
    // App and Object2d are top-level consts in Tamaweb's classic scripts: globals, but not on window.
    if (typeof window === 'undefined' || typeof App === 'undefined' || !window.NoticeMachine || !window.PhoneWorld || !PhoneWorld.onNoticesChange) return;
    const { createNotices, carouselSlots, relativeTime, walkStatus } = window.NoticeMachine;
    const Card = window.NoticeCard;

    const TICK_MS = 250;
    const ENVELOPE = { w: 22, h: 16, x: 37, y: 30 };
    const WALK_SPEED = 0.03;
    const WALK_MAX_MS = 20000;
    const FLY_MS = 650;
    const CLOSE_MS = 450;
    const IMG_DIR = '../phone/img/';

    const machine = createNotices({ windowMs: 12000, slots: 8, maxQueue: 3 });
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

    function drawEnvelope(notice, icon) {
        const c = makeCanvas(ENVELOPE.w, ENVELOPE.h);
        const x = c.getContext('2d');
        x.imageSmoothingEnabled = false;
        if (sprites.envelope.complete && sprites.envelope.naturalWidth) x.drawImage(sprites.envelope, 0, 0);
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

    // ---- the opened envelope: a DOM card over the canvas, because 96 px of canvas cannot hold text ----
    let card = null; // {el, paper, key, token, closing}
    let cardToken = 0;
    const CARD_DOWN = ['mousedown', 'touchstart', 'pointerdown'];
    // Down events and click always stop here; up and move only while the press began on the card.
    const CARD_UP = ['mouseup', 'touchend', 'touchcancel', 'pointerup', 'pointercancel'];
    const CARD_MOVE = ['mousemove', 'touchmove', 'pointermove'];
    let pressOnCard = false;
    const cardDown = (ev) => { pressOnCard = true; ev.stopPropagation(); };
    const cardMove = (ev) => { if (pressOnCard) ev.stopPropagation(); };
    // A pointer press fires pointerup then mouseup in one task, so the flag is cleared a task later
    // to let both families of the same release be swallowed.
    const endPress = () => setTimeout(() => { pressOnCard = false; }, 0);
    const cardUp = (ev) => { if (pressOnCard) ev.stopPropagation(); endPress(); };
    // A release or cancel that reaches the window, wherever it ends, clears the flag.
    for (const t of CARD_UP) window.addEventListener(t, endPress);

    function placeCardEl() {
        if (!card) return;
        const canvas = App.drawer && App.drawer.canvas;
        if (!canvas) return;
        const r = canvas.getBoundingClientRect();
        if (!r.width) return;
        const p = Card.placeCard(r, ENVELOPE);
        card.el.style.left = p.left + 'px';
        card.el.style.width = p.width + 'px';
        card.el.style.top = Math.max(0, p.bottom - card.el.offsetHeight) + 'px';
    }

    function removeCard() {
        cardToken++;
        if (card) card.el.remove();
        card = null;
    }

    function mountCard(notice, obj) {
        removeCard();
        const m = Card.cardModel(notice);
        const root = el('div', 'notice-card');
        root.setAttribute('role', 'button');
        root.setAttribute('aria-label', (m.app || 'Notification') + (m.title ? ': ' + m.title : '') + '. Tap to read');
        const bob = el('div', 'notice-card-bob');
        const paper = el('div', 'notice-card-paper');
        const head = el('div', 'notice-card-head');
        const ic = el('div', 'notice-card-icon');
        PhoneWorld.showLogo(ic, notice);
        head.append(ic, el('div', 'notice-card-app', m.app));
        paper.appendChild(head);
        if (m.title) paper.appendChild(el('div', 'notice-card-title', m.title));
        if (m.body) paper.appendChild(el('div', 'notice-card-body', m.body));
        bob.append(paper, el('div', 'notice-card-pocket'));
        root.appendChild(bob);
        // The game must not also act on a tap that lands on the card. Down events and click are always
        // ours; up and move only belong to us when the press began on the card (a drag from elsewhere
        // onto the card is the game's).
        for (const t of CARD_DOWN) root.addEventListener(t, cardDown);
        for (const t of CARD_UP) root.addEventListener(t, cardUp);
        for (const t of CARD_MOVE) root.addEventListener(t, cardMove);
        // click fires only when press and release were both on the card, so a drag across it is no tap.
        root.addEventListener('click', (ev) => {
            ev.stopPropagation();
            if (!card || card.el !== root || card.closing) return;
            perform(machine.tapEnvelope(Date.now()));
        });
        document.body.appendChild(root);
        card = { el: root, paper, key: notice.key, token: ++cardToken, closing: false };
        obj.hidden = true;
        placeCardEl();
    }

    // The letter slides back into the envelope, then the closed envelope takes its place.
    function closeCard(done) {
        const c = card;
        if (!c) { done(); return; }
        c.closing = true;
        c.el.style.pointerEvents = 'none';
        c.paper.style.transform = 'translateY(' + (c.paper.offsetHeight + 8) + 'px)';
        const token = c.token;
        setTimeout(() => {
            // The tick may have removed this card already (the page stopped being allowed to show it);
            // the walk still has to start, or the machine waits on it forever.
            if (card && card.token === token) removeCard();
            if (!canShow()) removeEnvelope();
            else if (envelopeObj && !envelopeObj.isRemoved) { envelopeObj.y = ENVELOPE.y; envelopeObj.hidden = false; }
            done();
        }, CLOSE_MS);
    }

    function removeEnvelope() {
        removeCard();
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

    function showEnvelope(notice) {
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
        o.image = drawEnvelope(notice, null);
        o.onClick = () => {
            if (!pressedOnEnvelope) return;
            pressedOnEnvelope = false;
            App.mouse.isDown = false;
            App.preventNextGameplayControl = true;
            perform(machine.tapEnvelope(Date.now()));
        };
        icon.onload = () => { if (!o.isRemoved) o.image = drawEnvelope(notice, icon); };
        if (notice.icon) icon.src = notice.icon;
        envelopeObj = o;
        envelopeFor = notice.key;
        try { if (Card) mountCard(notice, o); } catch (e) { removeCard(); o.hidden = false; console.warn('notice card failed', e); }
        machine.envelopeShown(Date.now());
        const pet = App.pet;
        if (!petBusy() && pet) {
            try {
                pet.inverted = ENVELOPE.x > pet.x;
                if (typeof pet.showThought === 'function') pet.showThought('thought_exclaim', undefined, 3000);
            } catch (e) { console.warn('pet could not react to the envelope', e); }
        }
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
        o.onDraw = (me) => {
            if (!walk || walk.key !== notice.key) return;
            const cell = (pet.spritesheet && pet.spritesheet.cellSize) || 32;
            me.x = pet.inverted ? pet.x + cell * 0.55 : pet.x - ENVELOPE.w * 0.55;
            me.y = pet.y + (pet.additionalY || 0) + cell * 0.3;
        };
        const end = () => finishWalk(w, notice);
        pet.speedOverride = WALK_SPEED;
        pet.stopMove();
        pet.targetX = 0;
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
        setTimeout(land, FLY_MS + 150);
    }

    function envelopeRect() {
        const canvas = App.drawer && App.drawer.canvas;
        const r = canvas ? canvas.getBoundingClientRect() : { left: 0, top: 0, width: 576 };
        const k = r.width / 96 || 6;
        if (!envelopeObj || envelopeObj.isRemoved) return { cx: r.left + 12 * k, cy: r.top + 40 * k };
        const b = envelopeObj.getBoundingBox();
        return { cx: r.left + (b.x + b.width / 2) * k, cy: r.top + (b.y + b.height / 2) * k };
    }

    // ---- carousel -----------------------------------------------------------------------------
    function currentRing() {
        const g = PhoneWorld.geometry || { widthPx: 976, heightPx: 596, cutoutPx: 300, bottomBlockedPx: 93 };
        const dpr = window.devicePixelRatio || 1;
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
                s.appendChild(el('span', 'notice-slot-count'));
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
        return letter.keys.map((k) => held.get(k)).filter(Boolean);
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
        dismiss.addEventListener('click', () => { PhoneWorld.dismissNotice(n.key); });
        close.addEventListener('click', closeLetter);
        actions.append(open, dismiss, close);
        root.appendChild(actions);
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
                    case 'showEnvelope': showEnvelope(e.notice); break;
                    case 'hideEnvelope': cancelWalk(); removeEnvelope(); break;
                    case 'walkToCarousel':
                        if (card) closeCard(() => startWalk(e.notice));
                        else startWalk(e.notice);
                        break;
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
        if (!intact) showEnvelope(a);
    }

    setInterval(() => {
        try {
            checkWalk();
            const fx = machine.tick(Date.now(), petBusy());
            perform(fx);
            if (card && !canShow()) removeCard();
            ensureEnvelope();
            placeCardEl();
            if (letterEl) {
                const t = letterEl.querySelector('.notice-when');
                if (t) {
                    const s = relativeTime(Number(t.dataset.posted), Date.now());
                    if (t.textContent !== s) t.textContent = s;
                }
            }
        } catch (e) { console.warn('notice tick failed', e); }
    }, TICK_MS);

    window.addEventListener('resize', () => { renderCarousel(); placeCardEl(); });
    PhoneWorld.noticeWorld = { machine, petBusy, perform, letterOpen: () => !!letter };
})();
