// Lays the game out on the rear display. Geometry comes in DEVICE pixels; the page's CSS
// pixels are device pixels / devicePixelRatio, so sizes are converted at the end and the
// integer scale is chosen in device pixels (that is what keeps the sprites crisp).
window.PhoneWorld = window.PhoneWorld || {};

(() => {
    const GAME = 96;
    const FALLBACK = { widthPx: 976, heightPx: 596, cutoutPx: 300, cornerPx: 40, bottomBlockedPx: 93,
        // Lens circles in device px, estimated (about 8 px) from a photo of the 18 Pro Max; needs a device check.
        lenses: [{ cx: 145, cy: 143, r: 133 }, { cx: 141, cy: 444, r: 134 }],
    };
    const GAP = 4;

    function scaleFor(g) {
        return Math.max(1, Math.floor(Math.min(g.heightPx, g.widthPx - g.cutoutPx) / GAME));
    }

    // Play area (art x 51..161 of the 162-wide canvas) in device px, for menus. The canvas is centred on the display.
    const PLAY_X = 51;
    const PLAY_W = 111;
    const ART_W = 162;
    function playRect(g, scale) {
        const canvasLeft = Math.floor((g.widthPx - ART_W * scale) / 2);
        return { left: canvasLeft + PLAY_X * scale, width: PLAY_W * scale };
    }

    function readGeometry() {
        try {
            if (window.AndroidPhone && typeof window.AndroidPhone.geometry === 'function') {
                const g = JSON.parse(window.AndroidPhone.geometry());
                if (g && g.widthPx > 0 && g.heightPx > 0) {
                    const merged = Object.assign({}, FALLBACK, g);
                    if (!g.lenses && (g.widthPx !== FALLBACK.widthPx || g.heightPx !== FALLBACK.heightPx)) delete merged.lenses;
                    return merged;
                }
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
        const g = geometry ? Object.assign({}, FALLBACK, geometry) : readGeometry();
        if (geometry && !geometry.lenses && (g.widthPx !== FALLBACK.widthPx || g.heightPx !== FALLBACK.heightPx)) delete g.lenses;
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
        const play = playRect(g, scale);
        style.setProperty('--rear-play-left', css(play.left));
        style.setProperty('--rear-play-width', css(play.width));
        style.setProperty('--rear-bottom-blocked', css(g.bottomBlockedPx));
        ensure('phone-backdrop', 'canvas');
        ensure('phone-carousel', 'div');
        ensure('phone-side', 'canvas');
        PhoneWorld.geometry = g;
        PhoneWorld.scale = scale;
        return { scale, geometry: g };
    }

    PhoneWorld.scaleFor = scaleFor;
    PhoneWorld.layout = layout;

    if (typeof module !== 'undefined' && module.exports) module.exports = { scaleFor, playRect, FALLBACK };
})();
