// Copies the pet's save to the app's own storage (AndroidPhone.saveBackup) so it survives
// the WebView's storage being cleared or rebuilt. The restore half lives in boot.js.
(() => {
    const LOCAL_KEYS = [
        'user_name', 'user_id', 'pet', 'records', 'ingame_events_history', 'missions',
        'furniture', 'plants', 'animals', 'play_time', 'last_time', 'settings',
        // Goes with 'furniture': without it a restore reads as a save from the 96-wide world and the
        // game shifts every piece right by 51 a second time (seen on the phone, 2026-12-17).
        'furnitureWide',
        // The room's light switch (room.js).
        'rearLightOff',
    ];
    const INTERVAL_MS = 5 * 60 * 1000;
    const FIRST_MS = 20 * 1000;

    function buildSnapshot(local, idb, now) {
        return { v: 1, local, idb, at: now };
    }

    // A deliberate reset leaves this behind so boot.js does not bring the old pet back.
    function buildTombstone(now) {
        return { v: 1, local: {}, idb: {}, at: now, reset: true };
    }

    function shouldWrite(snapshot) {
        return !!(snapshot && snapshot.local && snapshot.local.pet != null);
    }

    const api = { LOCAL_KEYS, INTERVAL_MS, buildSnapshot, buildTombstone, shouldWrite };
    if (typeof module !== 'undefined' && module.exports) {
        module.exports = api;
    }
    if (typeof window === 'undefined' || !window.AndroidPhone || typeof window.AndroidPhone.saveBackup !== 'function') {
        return;
    }
    window.PhoneBackup = api;

    async function backupNow() {
        try {
            const local = {};
            for (const k of LOCAL_KEYS) {
                const v = window.localStorage.getItem(k);
                if (v !== null) local[k] = v;
            }
            const idb = window.App && App.getDBItems ? await App.getDBItems() : {};
            const snap = buildSnapshot(local, idb, Date.now());
            if (shouldWrite(snap)) window.AndroidPhone.saveBackup(JSON.stringify(snap));
        } catch (e) {
            console.warn('backup failed', e);
        }
    }

    function writeTombstone() {
        try {
            window.AndroidPhone.saveBackup(JSON.stringify(buildTombstone(Date.now())));
        } catch (e) {
            console.warn('tombstone failed', e);
        }
    }

    const proto = Storage.prototype;
    const realRemove = proto.removeItem;
    const realClear = proto.clear;
    proto.removeItem = function (key) {
        if (this === window.localStorage && key === 'pet') writeTombstone();
        return realRemove.apply(this, arguments);
    };
    proto.clear = function () {
        if (this === window.localStorage) writeTombstone();
        return realClear.apply(this, arguments);
    };

    api.backupNow = backupNow;
    window.setInterval(backupNow, INTERVAL_MS);
    // And once soon after the game has loaded, so a copy written by an older build (one without
    // every key above) is replaced before it could ever be restored from.
    window.setTimeout(backupNow, FIRST_MS);
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'hidden') backupNow();
    });
})();
