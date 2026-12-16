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
        // Leftmost device x the rear digitizer answers at; the lens column (between the lenses too) is dead.
        touchLeftPx: 284,
    };
    // Measured for the fallback panel only; another size falls back to notice-machine.js's estimate.
    const PANEL_ONLY = ['lenses', 'touchLeftPx'];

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

    // Device px from the top of the display to the game area (the wrapper is centred vertically).
    function gameTop(g, scale) {
        return Math.max(0, Math.floor((g.heightPx - ART_H * scale) / 2));
    }

    // Whole art px the game canvas extends past the 162x96 game area on each side, so the
    // canvas covers the entire display and the game draws the strips round it itself.
    function canvasMargins(g, scale) {
        const left = canvasLeft(g, scale);
        const top = gameTop(g, scale);
        const cells = (px) => Math.max(0, Math.ceil(px / scale));
        return {
            top: cells(top),
            bottom: cells(g.heightPx - top - ART_H * scale),
            left: cells(left),
            right: cells(g.widthPx - left - ART_W * scale),
        };
    }

    // Device px from the display's top and right edges that a corner control keeps clear of.
    function cornerInset(g) {
        const r = Math.max(g.cornerPx || 0, 90);
        return Math.round(r * 0.3 + 18);
    }

    function readGeometry() {
        try {
            if (window.AndroidPhone && typeof window.AndroidPhone.geometry === 'function') {
                const g = JSON.parse(window.AndroidPhone.geometry());
                if (g && g.widthPx > 0 && g.heightPx > 0) {
                    const merged = Object.assign({}, FALLBACK, g);
                    if (g.widthPx !== FALLBACK.widthPx || g.heightPx !== FALLBACK.heightPx) {
                        for (const k of PANEL_ONLY) if (g[k] == null) delete merged[k];
                    }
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
        if (geometry && (g.widthPx !== FALLBACK.widthPx || g.heightPx !== FALLBACK.heightPx)) {
            for (const k of PANEL_ONLY) if (geometry[k] == null) delete g[k];
        }
        const dpr = pxRatio();
        const scale = scaleFor(g);
        const css = (px) => px / dpr + 'px';
        const style = document.documentElement.style;
        style.setProperty('--rear-scale', String(scale));
        // CSS px per art px, unitless, for transform: scale() on DOM sprites laid over the canvas.
        style.setProperty('--rear-art-px', String(scale / dpr));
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
        // Controls near the top-right corner sit inside the panel's rounded corner and the case's
        // bevel. The reported radius is a floor (the bevel hides more), so it is never taken below
        // 90 px. These are offsets from the game screen's top and right edges.
        const inset = cornerInset(g);
        style.setProperty('--rear-safe-top', css(Math.max(0, inset - Math.floor((g.heightPx - ART_H * scale) / 2))));
        style.setProperty('--rear-safe-right', css(Math.max(0, inset - (g.widthPx - canvasLeft(g, scale) - ART_W * scale))));
        // The same inset from the display's own edges, for things laid out against the whole panel.
        style.setProperty('--rear-corner-inset', css(inset));
        const m = canvasMargins(g, scale);
        style.setProperty('--rear-canvas-left', css(-m.left * scale));
        style.setProperty('--rear-canvas-top', css(-m.top * scale));
        style.setProperty('--rear-canvas-w', css((ART_W + m.left + m.right) * scale));
        style.setProperty('--rear-canvas-h', css((ART_H + m.top + m.bottom) * scale));
        ensure('phone-backdrop', 'canvas');
        ensure('phone-carousel', 'div');
        PhoneWorld.geometry = g;
        PhoneWorld.scale = scale;
        PhoneWorld.margins = m;
        applyMargins();
        return { scale, geometry: g, margins: m };
    }

    // The drawer exists once App.init has started; Main.js runs it before the phone scripts, but
    // retry for a while in case it is later.
    let marginTries = 0;
    function applyMargins() {
        const d = typeof App !== 'undefined' && App.drawer;
        if (d && typeof d.setMargins === 'function') {
            marginTries = 0;
            d.setMargins(PhoneWorld.margins);
            return;
        }
        if (marginTries++ < 600) requestAnimationFrame(applyMargins);
    }

    PhoneWorld.pxRatio = pxRatio;
    PhoneWorld.canvasMargins = canvasMargins;
    PhoneWorld.cornerInset = cornerInset;
    PhoneWorld.scaleFor = scaleFor;
    PhoneWorld.canvasLeft = canvasLeft;
    PhoneWorld.layout = layout;

    if (typeof module !== 'undefined' && module.exports) module.exports = { scaleFor, playRect, canvasLeft, cornerInset, canvasMargins, gameTop, FALLBACK };
})();
