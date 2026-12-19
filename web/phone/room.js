// The pet's room: the phone's clock, date, weather, temperature, Wi-Fi, signal and camera drawn as
// objects in Tamaweb's home scene. Tamaweb is not edited: App.setScene and App.applySky are wrapped,
// and the objects are children of App.currentSceneObject so the game removes them with the scene.
// The Hospital's wall clock is the one object outside the home: its hands follow the phone's time.
(() => {
    // App and Object2d are top-level consts in Tamaweb's classic scripts: globals, but not on window.
    if (typeof window === 'undefined' || typeof App === 'undefined' || !window.WorldModel || !window.PhoneWorld) return;
    const M = window.WorldModel;
    const IMG_DIR = '../phone/img/';
    const NAMES = ['camera', 'clock', 'calendar', 'thermometer', 'table', 'weather', 'router', 'radio', 'switch', 'flash', 'font'];
    const WALL_Z = App.constants.BACKGROUND_Z + 0.5;
    const CAMERA_DELAY_MS = 400;
    const PLAY_X = 51;
    const WEATHER_FRAME = { clear: 0, cloudy: 1, fog: 2, rain: 3, snow: 4, storm: 5 };

    const INK = '#3a2a3e';
    const WHITE = '#ffffff';
    const GREEN_ON = '#7CE08A';
    const GREEN_OFF = '#1e3428';
    const RED = '#d8434b';

    const layoutFor = M.layoutFor;

    const IMG = {};
    const FAILED = new Set();
    let loaded = false;
    const waiting = [];
    let pending = NAMES.length;
    for (const n of NAMES) {
        const im = new Image();
        const settle = () => {
            if (--pending === 0) {
                loaded = true;
                if (FAILED.size) console.warn('room sprites failed to load, their objects are skipped:', [...FAILED].join(', '));
                waiting.splice(0).forEach((f) => f());
            }
        };
        im.onload = settle;
        im.onerror = () => { FAILED.add(n); settle(); };
        im.src = IMG_DIR + n + '.png';
        IMG[n] = im;
    }
    const whenLoaded = (f) => (loaded ? f() : waiting.push(f));

    const NEEDS = {
        camera: ['camera'], clock: ['clock', 'font'], table: ['table'], calendar: ['calendar', 'font'], thermometer: ['thermometer', 'font'],
        weather: ['weather'], router: ['router'], radio: ['radio'], switch: ['switch'],
    };
    const usable = (kind) => NEEDS[kind].every((n) => !FAILED.has(n));

    function makeCanvas(w, h) {
        const c = document.createElement('canvas');
        c.width = w;
        c.height = h;
        // Object2d and Drawer ask the image for naturalWidth; a canvas has none of its own.
        c.naturalWidth = w;
        c.naturalHeight = h;
        const ctx = c.getContext('2d');
        ctx.imageSmoothingEnabled = false;
        return c;
    }

    const FONT = '0123456789°-ABCDEFGHIJKLMNOPQRSTUVWXYZ%';
    const tinted = {};
    function fontFor(color) {
        if (!tinted[color]) {
            const c = makeCanvas(IMG.font.width || 1, IMG.font.height || 1);
            const x = c.getContext('2d');
            x.drawImage(IMG.font, 0, 0);
            x.globalCompositeOperation = 'source-in';
            x.fillStyle = color;
            x.fillRect(0, 0, c.width, c.height);
            tinted[color] = c;
        }
        return tinted[color];
    }
    const textWidth = (t, k) => t.length * 4 * k - k;
    function drawText(ctx, text, x, y, color, k = 1) {
        const f = fontFor(color);
        let cx = x;
        for (const ch of String(text).toUpperCase()) {
            const i = FONT.indexOf(ch);
            if (i >= 0) ctx.drawImage(f, i * 3, 0, 3, 5, cx, y, 3 * k, 5 * k);
            cx += 4 * k;
        }
    }
    const drawCentered = (ctx, text, cx, y, color, k = 1) => drawText(ctx, text, Math.round(cx - textWidth(text, k) / 2), y, color, k);

    // The 3x5 font at 5x8: strokes 2 px, gaps 1 px. One step below the doubled font, for the calendar's day.
    const MID_X = [0, 2, 3], MID_W = [2, 1, 2], MID_Y = [0, 2, 3, 5, 6], MID_H = [2, 1, 2, 1, 2];
    function drawMidCentered(ctx, text, cx, y, color) {
        const f = fontFor(color);
        const t = String(text).toUpperCase();
        let x = Math.round(cx - (t.length * 6 - 1) / 2);
        for (const ch of t) {
            const i = FONT.indexOf(ch);
            if (i >= 0) for (let c = 0; c < 3; c++) for (let r = 0; r < 5; r++) ctx.drawImage(f, i * 3 + c, r, 1, 1, x + MID_X[c], y + MID_Y[r], MID_W[c], MID_H[r]);
            x += 6;
        }
    }

    function line(ctx, x0, y0, x1, y1, color) {
        ctx.fillStyle = color;
        const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1);
        for (let i = 0; i <= n; i++) ctx.fillRect(Math.round(x0 + ((x1 - x0) * i) / n), Math.round(y0 + ((y1 - y0) * i) / n), 1, 1);
    }

    // The room's light. Off lays a night-blue multiply layer over the whole rear display (room, menus and the
    // notification ring alike), so the panel stays dim in a dark room. Remembered across restarts.
    const LIGHT_KEY = 'rearLightOff';
    let lightOff = false;
    try { lightOff = window.localStorage.getItem(LIGHT_KEY) === '1'; } catch (e) { /* storage unavailable */ }
    const shade = document.createElement('div');
    shade.id = 'room-dark';
    const applyLight = () => shade.classList.toggle('on', lightOff);
    applyLight();
    (document.body || document.documentElement).appendChild(shade);

    const renderers = {
        switch() {
            const c = makeCanvas(5, 7);
            c.getContext('2d').drawImage(IMG.switch, lightOff ? 5 : 0, 0, 5, 7, 0, 0, 5, 7);
            return c;
        },
        clock(date, st) {
            const c = makeCanvas(22, 18);
            const x = c.getContext('2d');
            x.drawImage(IMG.clock, 0, 0);
            const t = M.clockDigits(date, st.hour12);
            const LCD_INK = '#23331f';
            const digits = t.hh + t.mm;
            const w = digits.length * 4 + 1;
            let cx = Math.round(11 - w / 2);
            drawText(x, t.hh, cx, 3, LCD_INK);
            cx += t.hh.length * 4;
            x.fillStyle = LCD_INK;
            x.fillRect(cx, 4, 1, 1);
            x.fillRect(cx, 6, 1, 1);
            drawText(x, t.mm, cx + 2, 3, LCD_INK);
            const known = st.batteryPct >= 0;
            const fill = known ? Math.max(1, Math.round((st.batteryPct / 100) * 16)) : 0;
            x.fillStyle = '#8fa886';
            x.fillRect(3, 9, 16, 1);
            x.fillStyle = known ? LCD_INK : '#8fa886';
            if (fill) x.fillRect(3, 9, fill, 1);
            const label = M.batteryText(st.batteryPct);
            drawCentered(x, label, st.charging ? 9.5 : 11, 11, LCD_INK);
            if (st.charging) {
                x.fillStyle = LCD_INK;
                for (const [bx, by] of [[17, 11], [16, 12], [17, 12], [16, 13], [17, 14]]) x.fillRect(bx - 1, by, 1, 1);
            }
            return c;
        },
        // A wall shelf in the camera shelf's wood (skinned per room): plank, shadow line and two brackets.
        shelf(w) {
            const c = makeCanvas(w, 5);
            const x = c.getContext('2d');
            x.fillStyle = '#b0773c';
            x.fillRect(0, 0, w, 2);
            x.fillStyle = '#7a4a24';
            x.fillRect(0, 2, w, 1);
            for (const bx of [2, w - 4]) x.fillRect(bx, 3, 2, 1), x.fillRect(bx + 1, 4, 1, 1);
            return c;
        },
        table() {
            const c = makeCanvas(22, 13);
            c.getContext('2d').drawImage(IMG.table, 0, 0);
            return c;
        },
        calendar(date) {
            const c = makeCanvas(16, 26);
            const x = c.getContext('2d');
            x.drawImage(IMG.calendar, 0, 0);
            const t = M.calendarText(date, PhoneWorld.lang);
            drawCentered(x, t.month, 7.5, 2, WHITE);
            drawMidCentered(x, t.day, 8, 10, INK);
            drawCentered(x, t.weekday, 7.5, 20, RED);
            return c;
        },
        weather(state) {
            const c = makeCanvas(11, 11);
            const x = c.getContext('2d');
            const i = state.weather in WEATHER_FRAME ? WEATHER_FRAME[state.weather] : 6;
            x.drawImage(IMG.weather, i * 11, 0, 11, 11, 0, 0, 11, 11);
            return c;
        },
        thermometer(state) {
            const c = makeCanvas(13, 7);
            const x = c.getContext('2d');
            x.drawImage(IMG.thermometer, 0, 0);
            const t = state.tempC;
            const color = t === null ? '#9aa0aa' : t < 10 ? '#8fd0ff' : t >= 28 ? '#ff7a6a' : WHITE;
            drawCentered(x, M.tempLabel(state.tempC, state.unit), 6.5, 1, color);
            return c;
        },
        router(state) {
            const c = makeCanvas(16, 12);
            const x = c.getContext('2d');
            x.drawImage(IMG.router, 0, 0);
            const lit = M.wifiLeds(state.wifiLevel);
            for (let i = 0; i < 3; i++) {
                x.fillStyle = i < lit ? GREEN_ON : '#5c606e';
                x.fillRect(3 + i * 3, 9, 2, 2);
            }
            if (M.wifiOff(state.wifiLevel)) {
                x.fillStyle = RED;
                x.fillRect(12, 9, 2, 2);
            }
            return c;
        },
        radio(state) {
            const c = makeCanvas(16, 16);
            const x = c.getContext('2d');
            x.drawImage(IMG.radio, 0, 0);
            const glyph = M.cellGlyph(state);
            if (glyph === 'bars') {
                const n = M.cellBars(state.cellLevel);
                for (let i = 0; i < 4; i++) {
                    x.fillStyle = i < n ? GREEN_ON : GREEN_OFF;
                    x.fillRect(4 + i * 2, 11 - i - 1, 1, i + 2);
                }
            } else if (glyph === 'x') {
                for (let i = 0; i < 4; i++) {
                    x.fillStyle = RED;
                    x.fillRect(6 + i, 7 + i, 1, 1);
                    x.fillRect(9 - i, 7 + i, 1, 1);
                }
            } else {
                x.fillStyle = GREEN_ON;
                x.fillRect(4, 9, 8, 1);
                x.fillRect(7, 7, 2, 5);
                x.fillRect(5, 11, 6, 1);
                x.fillRect(6, 8, 4, 1);
            }
            return c;
        },
    };

    let state = PhoneWorld.state;
    let objects = [];
    let flash = null;
    let sceneObj = null;

    const minuteKey = (d) => d.getFullYear() * 1e8 + d.getMonth() * 1e6 + d.getDate() * 1e4 + d.getHours() * 100 + d.getMinutes();

    // Everywhere but the home room (which has the wall clock): a small clock in the display's bottom-right corner.
    // A DOM canvas over the game rather than an Object2d, so scenes, menus and mini-games cannot remove or cover it.
    const CLOCK_W = 23;
    const CLOCK_H = 9;
    const cornerClock = makeCanvas(CLOCK_W, CLOCK_H);
    cornerClock.id = 'corner-clock';
    cornerClock.hidden = true;
    cornerClock.style.setProperty('--corner-clock-w', `calc(${CLOCK_W}px * var(--rear-art-px, 2))`);
    cornerClock.style.setProperty('--corner-clock-h', `calc(${CLOCK_H}px * var(--rear-art-px, 2))`);
    (document.body || document.documentElement).appendChild(cornerClock);
    let cornerClockKey = null;

    function drawCornerClock(date) {
        const x = cornerClock.getContext('2d');
        x.clearRect(0, 0, CLOCK_W, CLOCK_H);
        x.globalAlpha = 0.85;
        x.fillStyle = INK;
        x.fillRect(1, 0, CLOCK_W - 2, CLOCK_H);
        x.fillRect(0, 1, CLOCK_W, CLOCK_H - 2);
        x.globalAlpha = 1;
        const t = M.clockDigits(date, state.hour12);
        let cx = Math.round((CLOCK_W - (t.hh.length * 4 + 2 + textWidth(t.mm, 1))) / 2);
        drawText(x, t.hh, cx, 2, WHITE);
        cx += t.hh.length * 4;
        x.fillStyle = WHITE;
        x.fillRect(cx, 3, 1, 1);
        x.fillRect(cx, 5, 1, 1);
        drawText(x, t.mm, cx + 2, 2, WHITE);
    }

    function updateCornerClock() {
        const show = loaded && !FAILED.has('font') && !!App.scene && !!App.currentScene && App.currentScene !== App.scene.home;
        if (show) {
            const now = new Date();
            const k = minuteKey(now);
            if (k !== cornerClockKey) {
                cornerClockKey = k;
                drawCornerClock(now);
            }
        }
        if (cornerClock.hidden === show) cornerClock.hidden = !show;
    }
    setInterval(updateCornerClock, 1000);

    // Recolours a finished sprite canvas with the room's skin (WorldModel.skinFor) in place.
    let skin = null;
    const hex = (r, g, b) => ((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1);
    function applySkin(c) {
        if (!skin || !c || !c.width) return c;
        const x = c.getContext('2d');
        const d = x.getImageData(0, 0, c.width, c.height);
        const p = d.data;
        for (let i = 0; i < p.length; i += 4) {
            if (!p[i + 3]) continue;
            if (skin.mono) {
                const v = 0.299 * p[i] + 0.587 * p[i + 1] + 0.114 * p[i + 2] < 120 ? 0 : 255;
                p[i] = p[i + 1] = p[i + 2] = v;
                continue;
            }
            const to = skin[hex(p[i], p[i + 1], p[i + 2])];
            if (!to) continue;
            const n = parseInt(to, 16);
            p[i] = n >> 16;
            p[i + 1] = (n >> 8) & 255;
            p[i + 2] = n & 255;
        }
        x.putImageData(d, 0, 0);
        return c;
    }

    function make(kind, x, y, render, extra) {
        const o = new Object2d(Object.assign({ x, y, z: WALL_Z, parent: sceneObj }, extra));
        const skinned = () => applySkin(render());
        o.image = skinned();
        o.kind = kind;
        o.render = skinned;
        return o;
    }

    // The camera and the light switch claim their touch before the game sees it. Tamaweb listens on document (bubble) and
    // on the canvas' inline onclick; these listeners are on window in the capture phase, which runs
    // before every one of those regardless of registration order, and stopImmediatePropagation()
    // keeps the gesture from reaching them at all.
    const DOWN = { pointerdown: 'pointer', touchstart: 'touch', mousedown: 'mouse' };
    const MOVE = { pointermove: 'pointer', touchmove: 'touch', mousemove: 'mouse' };
    const UP = { pointerup: 'pointer', touchend: 'touch', mouseup: 'mouse' };
    const CANCEL = { pointercancel: 'pointer', touchcancel: 'touch' };
    let camBusy = false;

    function eventOf(e, src) {
        const dpr = PhoneWorld.pxRatio ? PhoneWorld.pxRatio() : window.devicePixelRatio || 1;
        if (src === 'touch') {
            const list = e.changedTouches && e.changedTouches.length ? e.changedTouches : e.touches || [];
            return { src, dpr, points: [...list].map((t) => ({ id: t.identifier, x: t.clientX, y: t.clientY })) };
        }
        const id = src === 'pointer' ? e.pointerId : 'mouse';
        return { src, dpr, points: [{ id, x: e.clientX, y: e.clientY }] };
    }

    function menuOpen() {
        // The notice letter lives on body, not in the game's wrapper, and covers the camera.
        if (window.PhoneWorld.noticeWorld && window.PhoneWorld.noticeWorld.letterOpen()) return true;
        const wrap = document.querySelector('.screen-wrapper');
        if (!wrap || !window.CameraTap) return false;
        return window.CameraTap.overlayOpen(wrap.children, (el) => window.getComputedStyle(el));
    }

    function tapAreaOf(kind) {
        const cam = objects.find((o) => o.kind === kind && !o.isRemoved);
        if (!cam || cam.hidden || !window.CameraTap) return null;
        const others = objects.filter((o) => o !== cam && !o.isRemoved && !o.hidden).map((o) => o.getBoundingBox());
        const b = App.drawer.bounds;
        // Bounded at TAP_SAFE_X, not PLAY_X: an expanded tap area must not reach under the lens bump either.
        const left = M.TAP_SAFE_X;
        return window.CameraTap.tapArea(cam.getBoundingBox(), others, { x: left, y: 0, width: b.width - left, height: b.height });
    }

    // Game px; the canvas carries margins around the game area (Drawer.setMargins).
    function toGame(p) {
        return App.drawer.clientToGame(p.x, p.y);
    }

    const hits = (kind) => (p) => {
        if (App.currentScene !== App.scene.home || !window.CameraTap) return false;
        const area = tapAreaOf(kind);
        const g = toGame(p);
        return !!(area && g && window.CameraTap.cameraHit(g, area, menuOpen()));
    };

    function swallow(e) {
        e.stopImmediatePropagation();
        if (e.cancelable) e.preventDefault();
    }

    function openCamera() {
        if (camBusy) return;
        camBusy = true;
        if (App.pet && typeof App.pet.jump === 'function') App.pet.jump();
        setTimeout(() => {
            camBusy = false;
            try { window.AndroidPhone && window.AndroidPhone.openCamera(); } catch (e) { console.warn('openCamera failed', e); }
        }, CAMERA_DELAY_MS);
    }

    function toggleLight() {
        lightOff = !lightOff;
        try { window.localStorage.setItem(LIGHT_KEY, lightOff ? '1' : '0'); } catch (e) { /* stays for this session */ }
        applyLight();
        for (const o of objects) if (o.kind === 'switch' && !o.isRemoved) o.image = o.render();
    }

    const GESTURE = { slopPx: 24, idleMs: 5000, tailMs: 700 };
    const gestures = window.CameraTap ? [
        [window.CameraTap.createGesture(Object.assign({ hit: hits('camera'), busy: () => camBusy }, GESTURE)), openCamera],
        [window.CameraTap.createGesture(Object.assign({ hit: hits('switch') }, GESTURE)), toggleLight],
    ] : [];
    const opts = { capture: true, passive: false };
    const bind = (types, method) => {
        for (const type of Object.keys(types)) {
            window.addEventListener(type, (e) => {
                for (const [gesture, act] of gestures) {
                    const r = gesture[method](eventOf(e, types[type]));
                    if (r.swallow) swallow(e);
                    if (r.open) act();
                }
            }, opts);
        }
    };
    bind(DOWN, 'down');
    bind(MOVE, 'move');
    bind(UP, 'up');
    bind(CANCEL, 'cancel');
    window.addEventListener('click', (e) => {
        const ev = { src: 'click', dpr: PhoneWorld.pxRatio ? PhoneWorld.pxRatio() : window.devicePixelRatio || 1, points: [{ id: 'mouse', x: e.clientX, y: e.clientY }] };
        for (const [gesture] of gestures) if (gesture.click(ev).swallow) swallow(e);
    }, opts);
    const resetGestures = () => gestures.forEach(([gesture]) => gesture.reset());
    window.addEventListener('blur', resetGestures);
    document.addEventListener('visibilitychange', resetGestures);

    function buildRoom() {
        const scene = App.currentSceneObject;
        if (!scene) return;
        sceneObj = scene;
        objects = [];
        const src = App.background && App.background.imageSrc;
        const L = layoutFor(src);
        skin = M.skinFor ? M.skinFor(src) : null;
        const dated = (kind, fn) => {
            let key = null;
            return make(kind, L[kind][0], L[kind][1], () => fn(new Date()), {
                onDraw: (me) => {
                    const k = minuteKey(new Date());
                    if (k !== key) {
                        key = k;
                        me.image = me.render();
                    }
                },
            });
        };
        const add = (kind, o) => { if (usable(kind)) objects.push(o()); };
        add('calendar', () => dated('calendar', renderers.calendar));
        add('clock', () => dated('clock', (d) => renderers.clock(d, state)));
        if (L.table) add('table', () => make('table', L.table[0], L.table[1], () => renderers.table(), { z: WALL_Z - 0.1 }));
        add('weather', () => make('weather', L.weather[0], L.weather[1], () => renderers.weather(state)));
        add('thermometer', () => make('thermometer', L.thermometer[0], L.thermometer[1], () => renderers.thermometer(state)));
        add('camera', () => {
            const cam = make('camera', L.camera[0], L.camera[1], () => { const c = makeCanvas(18, 13); c.getContext('2d').drawImage(IMG.camera, 0, 0); return c; });
            return cam;
        });
        for (const [sx, sy, sw] of L.shelves || []) objects.push(make('shelf', sx, sy, () => renderers.shelf(sw), { z: WALL_Z - 0.1 }));
        add('router', () => make('router', L.router[0], L.router[1], () => renderers.router(state)));
        add('radio', () => make('radio', L.radio[0], L.radio[1], () => renderers.radio(state)));
        add('switch', () => make('switch', L.switch[0], L.switch[1], () => renderers.switch()));
    }

    // The Hospital's wall clock (clinic_01 art x 95..102, y 15..22) shows the phone's time: a fresh white face
    // with both hands, laid over the hand painted into the background.
    const CLINIC_CLOCK = [95, 15];
    function wallClock(date) {
        const c = makeCanvas(8, 8);
        const x = c.getContext('2d');
        x.fillStyle = WHITE;
        x.fillRect(1, 0, 6, 8);
        x.fillRect(0, 1, 8, 6);
        const hands = M.wallClockHands(date);
        x.fillStyle = '#3d61ff';
        for (const [px, py] of hands.minute) x.fillRect(px, py, 1, 1);
        x.fillStyle = '#394a9c';
        for (const [px, py] of hands.hour) x.fillRect(px, py, 1, 1);
        return c;
    }

    function buildClinic() {
        const scene = App.currentSceneObject;
        if (!scene) return;
        sceneObj = scene;
        skin = null;
        let key = null;
        objects = [make('wallclock', CLINIC_CLOCK[0], CLINIC_CLOCK[1], () => wallClock(new Date()), {
            onDraw: (me) => {
                const k = minuteKey(new Date());
                if (k !== key) {
                    key = k;
                    me.image = me.render();
                }
            },
        })];
    }

    function refresh() {
        for (const o of objects) {
            if (o.isRemoved) continue;
            if (o.kind === 'weather' || o.kind === 'thermometer' || o.kind === 'clock' || o.kind === 'router' || o.kind === 'radio') o.image = o.render();
        }
    }

    function applyWeather() {
        const sky = window.WorldModel.skyFor(state.weather);
        if (!sky || !App.skyWeather) return;
        if (sky.effect) App.setWeather(sky.effect);
        App.skyWeather.hidden = sky.hidden;
    }

    function updateFlash() {
        const sky = M.skyFor(state.weather);
        const want = !!(sky && sky.flash) && !FAILED.has('flash');
        if (want && !flash) {
            let next = 0;
            let until = 0;
            flash = new Object2d({
                x: 0, y: 0, z: 999.2, width: 162, height: 96, static: true, opacity: 0,
                onDraw: (me) => {
                    const t = App.time;
                    if (!next) next = t + 4000 + Math.random() * 8000;
                    if (t >= next) {
                        until = t + 120;
                        next = t + 6000 + Math.random() * 12000;
                    }
                    me.opacity = t < until ? 0.45 : 0;
                },
            });
            flash.image = IMG.flash;
        } else if (!want && flash) {
            flash.removeObject();
            flash = null;
        }
    }

    const origSetScene = App.setScene;
    App.setScene = function (...args) {
        const r = origSetScene.apply(this, args);
        objects = [];
        sceneObj = null;
        updateCornerClock();
        if (App.currentScene === App.scene.home) {
            const mine = App.currentSceneObject;
            whenLoaded(() => {
                if (App.currentSceneObject === mine && App.currentScene === App.scene.home) buildRoom();
            });
        } else if (App.currentScene === App.scene.hospitalInterior) {
            buildClinic();
        }
        return r;
    };

    const origApplySky = App.applySky;
    App.applySky = function (...args) {
        const r = origApplySky.apply(this, args);
        applyWeather();
        return r;
    };

    let lastWeather;
    PhoneWorld.onStateChange((s) => {
        state = s;
        if (loaded) {
            refresh();
            updateFlash();
        }
        if (s.weather !== lastWeather && App.skyWeather && App.currentScene) {
            lastWeather = s.weather;
            App.applySky();
        }
    });
    whenLoaded(() => {
        refresh();
        updateFlash();
        updateCornerClock();
        if (App.currentScene === App.scene.home && !objects.length && App.currentSceneObject) buildRoom();
    });
})();
