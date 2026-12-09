// The pet's room: the phone's clock, date, weather, temperature, Wi-Fi, signal and camera drawn as
// objects in Tamaweb's home scene. Tamaweb is not edited: App.setScene and App.applySky are wrapped,
// and the objects are children of App.currentSceneObject so the game removes them with the scene.
(() => {
    // App and Object2d are top-level consts in Tamaweb's classic scripts: globals, but not on window.
    if (typeof window === 'undefined' || typeof App === 'undefined' || !window.WorldModel || !window.PhoneWorld) return;
    const M = window.WorldModel;
    const IMG_DIR = '../phone/img/';
    const NAMES = ['camera', 'clock', 'calendar', 'thermometer', 'table', 'frame', 'weather', 'router', 'radio', 'flash', 'font'];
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
        weather: ['frame', 'weather'], router: ['router'], radio: ['radio'],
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

    function line(ctx, x0, y0, x1, y1, color) {
        ctx.fillStyle = color;
        const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1);
        for (let i = 0; i <= n; i++) ctx.fillRect(Math.round(x0 + ((x1 - x0) * i) / n), Math.round(y0 + ((y1 - y0) * i) / n), 1, 1);
    }

    const renderers = {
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
        table() {
            const c = makeCanvas(22, 13);
            c.getContext('2d').drawImage(IMG.table, 0, 0);
            return c;
        },
        calendar(date) {
            const c = makeCanvas(16, 26);
            const x = c.getContext('2d');
            x.drawImage(IMG.calendar, 0, 0);
            const t = M.calendarText(date);
            drawCentered(x, t.month, 7.5, 2, WHITE);
            drawCentered(x, t.day, 8, 10, INK, 2);
            drawCentered(x, t.weekday, 7.5, 20, RED);
            return c;
        },
        weather(state) {
            const c = makeCanvas(11, 11);
            const x = c.getContext('2d');
            x.drawImage(IMG.frame, 0, 0);
            const i = state.weather in WEATHER_FRAME ? WEATHER_FRAME[state.weather] : 6;
            x.drawImage(IMG.weather, i * 11 + 1, 1, 9, 9, 1, 1, 9, 9);
            return c;
        },
        thermometer(state) {
            const c = makeCanvas(11, 15);
            const x = c.getContext('2d');
            x.drawImage(IMG.thermometer, 0, 0);
            const known = state.tempC !== null;
            x.fillStyle = known ? RED : '#9aa0aa';
            x.fillRect(4, 5, 3, 3);
            const h = Math.round(M.thermoFill(state.tempC) * 4);
            if (known && h > 0) x.fillRect(5, 5 - h, 1, h);
            x.fillStyle = '#2f3342';
            x.fillRect(0, 9, 11, 6);
            let label = M.tempLabel(state.tempC, state.unit);
            if (textWidth(label, 1) > 11) label = label.replace('°', '');
            drawCentered(x, label, 5.5, 10, WHITE);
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

    function make(kind, x, y, render, extra) {
        const o = new Object2d(Object.assign({ x, y, z: WALL_Z, parent: sceneObj }, extra));
        o.image = render();
        o.kind = kind;
        o.render = render;
        return o;
    }

    // The camera claims its touch before the game sees it. Tamaweb listens on document (bubble) and
    // on the canvas' inline onclick; these listeners are on window in the capture phase, which runs
    // before every one of those regardless of registration order, and stopImmediatePropagation()
    // keeps the gesture from reaching them at all.
    const DOWN = { pointerdown: 'pointer', touchstart: 'touch', mousedown: 'mouse' };
    const MOVE = { pointermove: 'pointer', touchmove: 'touch', mousemove: 'mouse' };
    const UP = { pointerup: 'pointer', touchend: 'touch', mouseup: 'mouse' };
    const CANCEL = { pointercancel: 'pointer', touchcancel: 'touch' };
    let camBusy = false;

    function eventOf(e, src) {
        const dpr = window.devicePixelRatio || 1;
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

    function cameraTapArea() {
        const cam = objects.find((o) => o.kind === 'camera' && !o.isRemoved);
        if (!cam || cam.hidden || !window.CameraTap) return null;
        const others = objects.filter((o) => o !== cam && !o.isRemoved && !o.hidden).map((o) => o.getBoundingBox());
        const c = App.drawer.canvas;
        return window.CameraTap.tapArea(cam.getBoundingBox(), others, { x: PLAY_X, y: 0, width: c.width - PLAY_X, height: c.height });
    }

    function toGame(p) {
        const c = App.drawer.canvas;
        const r = c.getBoundingClientRect();
        if (!r.width || !r.height) return null;
        return { x: (p.x - r.left) * (c.width / r.width), y: (p.y - r.top) * (c.height / r.height) };
    }

    function hitsCamera(p) {
        if (App.currentScene !== App.scene.home || !window.CameraTap) return false;
        const area = cameraTapArea();
        const g = toGame(p);
        return !!(area && g && window.CameraTap.cameraHit(g, area, menuOpen()));
    }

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

    const gesture = window.CameraTap ? window.CameraTap.createGesture({ hit: hitsCamera, busy: () => camBusy, slopPx: 24, idleMs: 5000, tailMs: 700 }) : null;
    const opts = { capture: true, passive: false };
    const bind = (types, method) => {
        for (const type of Object.keys(types)) {
            window.addEventListener(type, (e) => {
                if (!gesture) return;
                const r = gesture[method](eventOf(e, types[type]));
                if (r.swallow) swallow(e);
                if (r.open) openCamera();
            }, opts);
        }
    };
    bind(DOWN, 'down');
    bind(MOVE, 'move');
    bind(UP, 'up');
    bind(CANCEL, 'cancel');
    window.addEventListener('click', (e) => {
        if (gesture && gesture.click({ src: 'click', dpr: window.devicePixelRatio || 1, points: [{ id: 'mouse', x: e.clientX, y: e.clientY }] }).swallow) swallow(e);
    }, opts);
    window.addEventListener('blur', () => gesture && gesture.reset());
    document.addEventListener('visibilitychange', () => gesture && gesture.reset());

    function buildRoom() {
        const scene = App.currentSceneObject;
        if (!scene) return;
        sceneObj = scene;
        objects = [];
        const L = layoutFor(App.background && App.background.imageSrc);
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
        add('router', () => make('router', L.router[0], L.router[1], () => renderers.router(state)));
        add('radio', () => make('radio', L.radio[0], L.radio[1], () => renderers.radio(state)));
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
        if (App.currentScene === App.scene.home) {
            const mine = App.currentSceneObject;
            whenLoaded(() => {
                if (App.currentSceneObject === mine && App.currentScene === App.scene.home) buildRoom();
            });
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
        if (App.currentScene === App.scene.home && !objects.length && App.currentSceneObject) buildRoom();
    });
})();
