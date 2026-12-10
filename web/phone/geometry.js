// Lays the game out on the rear display. Geometry comes in DEVICE pixels; the page's CSS
// pixels are device pixels / devicePixelRatio, so sizes are converted at the end and the
// integer scale is chosen in device pixels (that is what keeps the sprites crisp).
window.PhoneWorld = window.PhoneWorld || {};

(() => {
    const ART_W = 162;
    const ART_H = 96;
    const FALLBACK = { widthPx: 976, heightPx: 596, cutoutPx: 300, cornerPx: 40, bottomBlockedPx: 93,
        // Lens circles in device px, estimated (about 8 px) from a photo of the 18 Pro Max; needs a device check.
        lenses: [{ cx: 145, cy: 143, r: 133 }, { cx: 141, cy: 444, r: 134 }],
    };

    function scaleFor(g) {
        return Math.max(1, Math.floor(Math.min(g.heightPx / ART_H, g.widthPx / ART_W)));
    }

    // Left edge of the centred canvas in device px.
    function canvasLeft(g, scale) {
        return Math.floor((g.widthPx - ART_W * scale) / 2);
    }

    // Play area (art x 51..161 of the 162-wide canvas) in device px, for menus. The canvas is centred on the display.
    const PLAY_X = 51;
    const PLAY_W = 111;
    function playRect(g, scale) {
        return { left: canvasLeft(g, scale) + PLAY_X * scale, width: PLAY_W * scale };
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

    // Device px per CSS px. boot.js zooms the page so this is REAR_UI_SCALE on the phone, but
    // devicePixelRatio still reports the panel's ~2.8 there; the visual viewport's scale corrects it.
    function pxRatio() {
        const vv = window.visualViewport;
        const s = vv && vv.scale > 0 ? vv.scale : 1;
        return (window.devicePixelRatio || 1) * s;
    }

    function layout(geometry) {
        const g = geometry ? Object.assign({}, FALLBACK, geometry) : readGeometry();
        if (geometry && !geometry.lenses && (g.widthPx !== FALLBACK.widthPx || g.heightPx !== FALLBACK.heightPx)) delete g.lenses;
        const dpr = pxRatio();
        const scale = scaleFor(g);
        const css = (px) => px / dpr + 'px';
        const style = document.documentElement.style;
        style.setProperty('--rear-scale', String(scale));
        style.setProperty('--rear-game', css(ART_W * scale));
        style.setProperty('--rear-game-h', css(ART_H * scale));
        style.setProperty('--rear-left', css(canvasLeft(g, scale)));
        style.setProperty('--rear-cutout', css(g.cutoutPx));
        style.setProperty('--rear-width', css(g.widthPx));
        style.setProperty('--rear-height', css(g.heightPx));
        const play = playRect(g, scale);
        style.setProperty('--rear-play-left', css(play.left));
        style.setProperty('--rear-play-width', css(play.width));
        style.setProperty('--rear-bottom-blocked', css(g.bottomBlockedPx));
        ensure('phone-backdrop', 'canvas');
        ensure('phone-carousel', 'div');
        PhoneWorld.geometry = g;
        PhoneWorld.scale = scale;
        return { scale, geometry: g };
    }

    PhoneWorld.pxRatio = pxRatio;
    PhoneWorld.scaleFor = scaleFor;
    PhoneWorld.canvasLeft = canvasLeft;
    PhoneWorld.layout = layout;

    if (typeof module !== 'undefined' && module.exports) module.exports = { scaleFor, playRect, canvasLeft, FALLBACK };
})();
