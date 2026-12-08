// The phone's notifications, as the pet's world holds them. Android calls PhoneWorld.onNotice(obj),
// onNoticeRemoved(key) and onNoticesActive(array). Everything in a notice is untrusted text from
// another app: it is validated and length-capped here, and whatever draws it must use textContent
// or canvas text, never innerHTML. The visuals (envelope, letter, carousel) subscribe through
// PhoneWorld.onNoticesChange.
window.PhoneWorld = window.PhoneWorld || {};

(() => {
    const MAX_HELD = 64;
    const MAX = { key: 512, pkg: 255, app: 40, title: 80, text: 240, line: 240, lines: 8 };
    const ICON = /^\/notice-icons\/[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+\.png$/;

    const str = (v, max) => (typeof v === 'string' ? v.slice(0, max) : '');

    /** A valid notice, or null when it has no usable key. */
    function normalize(raw) {
        if (!raw || typeof raw !== 'object') return null;
        const key = str(raw.key, MAX.key);
        if (!key) return null;
        return {
            key,
            pkg: str(raw.pkg, MAX.pkg),
            app: str(raw.app, MAX.app),
            title: str(raw.title, MAX.title),
            text: str(raw.text, MAX.text),
            lines: Array.isArray(raw.lines) ? raw.lines.slice(0, MAX.lines).map((l) => str(l, MAX.line)) : [],
            postedAt: Number.isFinite(raw.postedAt) ? raw.postedAt : 0,
            icon: typeof raw.icon === 'string' && ICON.test(raw.icon) ? raw.icon : '',
        };
    }

    /** Insertion-ordered, oldest evicted first; a re-post of a key moves it to newest. */
    class NoticeStore {
        constructor(max = MAX_HELD) { this.max = max; this.map = new Map(); }
        add(raw) {
            const n = normalize(raw);
            if (!n) return null;
            this.map.delete(n.key);
            this.map.set(n.key, n);
            while (this.map.size > this.max) this.map.delete(this.map.keys().next().value);
            return n;
        }
        remove(key) { return this.map.delete(key); }
        /** Replaces everything with the relay's full list. */
        replace(list) {
            this.map = new Map();
            if (Array.isArray(list)) for (const raw of list) this.add(raw);
        }
        has(key) { return this.map.has(key); }
        get(key) { return this.map.get(key) || null; }
        list() { return Array.from(this.map.values()); }
    }

    const store = new NoticeStore();
    const listeners = [];

    // event: {type: 'added'|'removed'|'active', notice?, key?, notices}
    function emit(event) {
        event.notices = store.list();
        for (const fn of listeners) {
            try { fn(event); } catch (e) { console.warn('notice listener failed', e); }
        }
    }

    PhoneWorld.onNotice = (raw) => {
        const n = store.add(raw);
        if (n) emit({ type: 'added', notice: n });
    };
    PhoneWorld.onNoticeRemoved = (key) => {
        if (typeof key === 'string' && store.remove(key)) emit({ type: 'removed', key });
    };
    PhoneWorld.onNoticesActive = (list) => {
        store.replace(list);
        emit({ type: 'active' });
    };

    /** fn gets every change; called once now with the current list. */
    PhoneWorld.onNoticesChange = (fn) => {
        listeners.push(fn);
        try { fn({ type: 'active', notices: store.list() }); } catch (e) { console.warn('notice listener failed', e); }
    };
    PhoneWorld.notices = () => store.list();

    // Android acts only on a key it holds; the page never sends anything else.
    const bridge = () => (typeof AndroidPhone !== 'undefined' ? AndroidPhone : null);
    PhoneWorld.openNotice = (key) => { if (store.has(key)) bridge()?.openNotification(key); };
    PhoneWorld.dismissNotice = (key) => {
        if (!store.has(key)) return;
        bridge()?.dismissNotification(key);
        if (store.remove(key)) emit({ type: 'removed', key });
    };

    if (typeof module !== 'undefined' && module.exports) module.exports = { normalize, NoticeStore };
})();
