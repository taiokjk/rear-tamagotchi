window.gtag = () => {};
window.rudderanalytics = { track() {}, page() {}, identify() {}, load() {} };

// Origins the game may fetch besides its own. script.google.com is App.apiService
// (Tamaweb's online pet features, kept as gameplay). Mirrored by the WebView in Task 5.
window.REAR_FETCH_ALLOWLIST = ['https://script.google.com'];

// One CSS px = UI_SCALE rear-display px. Tamaweb's and rear.css's menus were tuned in the desktop
// Chrome harness at 1 CSS px per rear px; at the WebView's native ~2.8 they render ~2.8x too big,
// at 1 they read too small on the phone. The game canvas is unaffected: geometry.js sizes it in
// device px via PhoneWorld.pxRatio(). Mobile viewports honour this meta (desktop Chrome ignores it).
window.REAR_UI_SCALE = 1.5;
(() => {
    const dpr = window.devicePixelRatio || 1;
    if (dpr === 1) return;
    const ui = window.REAR_UI_SCALE;
    let w = 0;
    try {
        const g = window.AndroidPhone && typeof window.AndroidPhone.geometry === 'function' && JSON.parse(window.AndroidPhone.geometry());
        if (g && g.widthPx > 0) w = Math.round(g.widthPx / ui);
    } catch (e) { /* fall back to scale only */ }
    const s = ui / dpr;
    let meta = document.querySelector('meta[name="viewport"]');
    if (!meta) {
        meta = document.createElement('meta');
        meta.name = 'viewport';
        document.head.appendChild(meta);
    }
    meta.content = (w ? 'width=' + w + ', ' : '') + 'initial-scale=' + s + ', minimum-scale=' + s + ', maximum-scale=' + s + ', user-scalable=no';
})();

(() => {
    const realFetch = window.fetch.bind(window);
    window.fetch = (input, init) => {
        let origin;
        try {
            const url = new URL(typeof input === 'string' ? input : (input && input.url) || String(input), location.href);
            origin = url.protocol === 'data:' || url.protocol === 'blob:' ? location.origin : url.origin;
        } catch (e) {
            return Promise.reject(new TypeError('Blocked fetch: invalid URL'));
        }
        if (origin === location.origin || window.REAR_FETCH_ALLOWLIST.includes(origin)) {
            return realFetch(input, init);
        }
        return Promise.reject(new TypeError('Blocked fetch to ' + origin));
    };

    // Tamaweb's handleServiceWorker returns early when there is no serviceWorker.
    Object.defineProperty(navigator, 'serviceWorker', { value: undefined, configurable: true });
})();

// Restore the pet from the app-side backup whenever WebView storage has no pet (first run
// after a wipe or a rebuilt renderer). localStorage is written synchronously so the game's
// own fallback load finds it even if it starts before IndexedDB is restored; then IndexedDB
// is filled and the page reloads once. A reset leaves a `reset` marker so it is not undone.
(() => {
    try {
        if (!window.AndroidPhone || typeof window.AndroidPhone.loadBackup !== 'function') return;
        if (window.localStorage.getItem('pet') !== null) return;
        // One restore attempt per session: if storage rejects the writes (quota), reloading
        // would find no pet again and loop for ever.
        if (window.sessionStorage.getItem('restoreTried') === '1') return;
        window.sessionStorage.setItem('restoreTried', '1');
        const raw = window.AndroidPhone.loadBackup();
        if (!raw) return;
        const snap = JSON.parse(raw);
        if (!snap || snap.v !== 1 || snap.reset || !snap.local || snap.local.pet == null) return;
        for (const [k, v] of Object.entries(snap.local)) {
            if (typeof v === 'string') window.localStorage.setItem(k, v);
        }
        const idb = snap.idb && typeof snap.idb === 'object' ? snap.idb : {};
        const finish = () => location.reload();
        const s = document.createElement('script');
        s.src = 'src/libs/idb-keyval.js';
        s.onload = () => {
            Promise.resolve(window.idbKeyval.setMany(Object.entries(idb))).then(finish, finish);
        };
        s.onerror = finish;
        document.head.appendChild(s);
    } catch (e) {
        console.warn('restore failed', e);
    }
})();
