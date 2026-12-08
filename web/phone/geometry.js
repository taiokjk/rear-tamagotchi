// Lays the game out on the rear display. Geometry comes in DEVICE pixels; the page's CSS
// pixels are device pixels / devicePixelRatio, so sizes are converted at the end and the
// integer scale is chosen in device pixels (that is what keeps the sprites crisp).
window.PhoneWorld = window.PhoneWorld || {};

(() => {
    const GAME = 96;
    const FALLBACK = { widthPx: 976, heightPx: 596, cutoutPx: 300, cornerPx: 40, bottomBlockedPx: 93 };
    const GAP = 4;

    function scaleFor(g) {
        return Math.max(1, Math.floor(Math.min(g.heightPx, g.widthPx - g.cutoutPx) / GAME));
    }

    function readGeometry() {
        try {
            if (window.AndroidPhone && typeof window.AndroidPhone.geometry === 'function') {
                const g = JSON.parse(window.AndroidPhone.geometry());
                if (g && g.widthPx > 0 && g.heightPx > 0) return Object.assign({}, FALLBACK, g);
            }
        } catch (e) {
            console.warn('geometry unavailable, using the fallback', e);
        }
        return FALLBACK;
    }

    function ensure(id, tag) {
        let el = document.getElementById(id);
        if (!el) {
            el = document.createElement(tag);
            el.id = id;
            document.body.appendChild(el);
        }
        return el;
    }

    function layout(geometry) {
        const g = Object.assign({}, FALLBACK, geometry || readGeometry());
        const dpr = window.devicePixelRatio || 1;
        const scale = scaleFor(g);
        const css = (px) => px / dpr + 'px';
        const style = document.documentElement.style;
        style.setProperty('--rear-scale', String(scale));
        style.setProperty('--rear-game', css(GAME * scale));
        style.setProperty('--rear-left', css(g.cutoutPx + GAP));
        style.setProperty('--rear-cutout', css(g.cutoutPx));
        style.setProperty('--rear-width', css(g.widthPx));
        style.setProperty('--rear-height', css(g.heightPx));
        style.setProperty('--rear-side-left', css(g.cutoutPx + GAP + GAME * scale));
        style.setProperty('--rear-bottom-blocked', css(g.bottomBlockedPx));
        ensure('phone-carousel', 'div');
        ensure('phone-side', 'canvas');
        PhoneWorld.geometry = g;
        PhoneWorld.scale = scale;
        return { scale, geometry: g };
    }

    PhoneWorld.scaleFor = scaleFor;
    PhoneWorld.layout = layout;

    if (typeof module !== 'undefined' && module.exports) module.exports = { scaleFor, FALLBACK };
})();
