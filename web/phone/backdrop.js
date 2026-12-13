// Extends the room's background art over the whole rear display. The art (App.background's image)
// is stretched outward from one edge column per side and one edge row top and bottom, so the pet,
// furniture and wall items never smear. Night and dim rooms are matched by comparing a few wall
// pixels of the finished game frame with the same pixels of the art (see BackdropModel.mulFromSamples).
(() => {
    const GAME = 96;
    const ART_W = 162;
    const OLD_X = 51;
    const REPAINT_DELTA = 0.03;
    const MIN_ART_LUMA = 8;

    // Per-background source columns for art whose edge column is furniture or a pillar. Keys are
    // file names under resources/img/background/. Unlisted files use column 0 (left) and 95 (right).
    const OVERRIDES = {
        // 02.png (the home room): the left edge is a door frame and every nearby column carries furniture
        // lines, so the left side is the plain white wall instead of a stretched column.
        '02.png': { leftFill: [255, 255, 255] },
    };

    const fileOf = (src) => String(src || '').split('?')[0].split('/').pop();
    const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
    const rgb = (c) => (Array.isArray(c) || ArrayBuffer.isView(c) ? [c[0], c[1], c[2]] : [c.r, c.g, c.b]);
    const luma = (c) => { const [r, g, b] = rgb(c); return 0.299 * r + 0.587 * g + 0.114 * b; };

    // Device-px strips around the art. The canvas (162 art px wide) is centred on the display; the 96 art sits at
    // art x `artX` (51 for the square 96 backgrounds, 0 for scrolling ones). A `wide` (162) background fills the
    // canvas itself, so only the bands above and below it are planned.
    function plan(g, scale, gameTop, cols, wide, artX, artW) {
        const canvasLeft = Math.floor((g.widthPx - ART_W * scale) / 2);
        const ax = wide ? 0 : (artX === undefined ? OLD_X : artX);
        const aw = wide ? ART_W : (artW || GAME);
        const size = GAME * scale;
        const left = canvasLeft + ax * scale;
        const width = aw * scale;
        const rightX = left + width;
        const bottomY = gameTop + size;
        const c = Object.assign({ left: 0, right: aw - 1 }, cols);
        const side = (srcX, dstX, dstW) => ({ srcX, dstX, dstW: wide ? 0 : Math.max(0, dstW), dstY: gameTop, dstH: size });
        return {
            left: side(c.left, 0, left),
            right: side(c.right, rightX, g.widthPx - rightX),
            top: { srcY: 0, dstX: left, dstW: width, dstY: 0, dstH: Math.max(0, gameTop) },
            bottom: { srcY: GAME - 1, dstX: left, dstW: width, dstY: bottomY, dstH: Math.max(0, g.heightPx - bottomY) },
        };
    }

    // Candidate source columns per side: the 13 nearest each edge.
    const DEPTH = 13;
    const WINDOW = 4;
    const PREFER_EDGE = 0.5;
    const ROW_SLACK = 6;
    const candidates = (side) => Array.from({ length: DEPTH }, (_, i) => (side === 'left' ? i : GAME - 1 - i));

    const at = (d, x, y) => { const o = (y * GAME + x) * 4; return [d[o], d[o + 1], d[o + 2], d[o + 3]]; };
    const dist = (a, b) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]);

    // Horizontal variance of one row around column x: mean colour change across WINDOW adjacent columns
    // (inward from the edge). Low means plain wall or floor; furniture and pillars score high.
    function rowScore(d, x, y, side) {
        const dir = side === 'left' ? 1 : -1;
        let sum = 0;
        let prev = at(d, x, y);
        if (prev[3] < 255) return 1e6;
        for (let k = 1; k < WINDOW; k++) {
            const cur = at(d, x + dir * k, y);
            if (cur[3] < 255) return 1e6;
            sum += dist(prev, cur);
            prev = cur;
        }
        return sum / (WINDOW - 1);
    }

    function columnScore(d, x, side) {
        let sum = 0;
        for (let y = 0; y < GAME; y++) sum += rowScore(d, x, y, side);
        return sum / GAME;
    }

    // Per side: the best single column, and for every row the column to stretch. A row keeps the single
    // column unless another candidate is clearly more uniform there (furniture standing on that row).
    function chooseSide(d, side) {
        const cands = candidates(side);
        const edge = cands[0];
        const scores = cands.map((x, i) => columnScore(d, x, side) + PREFER_EDGE * i);
        let bi = 0;
        scores.forEach((v, i) => { if (v < scores[bi]) bi = i; });
        const col = cands[bi];
        const rows = [];
        for (let y = 0; y < GAME; y++) {
            const own = rowScore(d, col, y, side);
            let best = col;
            let bestV = own;
            cands.forEach((x, i) => {
                const v = rowScore(d, x, y, side) + PREFER_EDGE * i;
                if (v < bestV) { bestV = v; best = x; }
            });
            rows.push(own <= bestV + ROW_SLACK ? col : best);
        }
        return { col, rows, score: scores[bi], edge };
    }

    function chooseColumns(d, overrides) {
        const o = overrides || {};
        const left = chooseSide(d, 'left');
        const right = chooseSide(d, 'right');
        const out = { left: left.col, right: right.col, leftRows: left.rows, rightRows: right.rows, scores: { left: left.score, right: right.score } };
        if (o.left !== undefined) { out.left = o.left; out.leftRows = Array(GAME).fill(o.left); }
        if (o.right !== undefined) { out.right = o.right; out.rightRows = Array(GAME).fill(o.right); }
        if (o.leftFill) out.leftFill = o.leftFill;
        return out;
    }

    function sourceColumns(imageSrc) {
        const o = OVERRIDES[fileOf(imageSrc)] || {};
        const cols = { left: o.left === undefined ? 0 : o.left, right: o.right === undefined ? GAME - 1 : o.right };
        if (o.leftFill) cols.leftFill = o.leftFill;
        return cols;
    }

    // How much darker the finished frame is than the art at one pixel: frame / art luminance.
    function tintFrom(artPixel, framePixel) {
        const a = luma(artPixel);
        if (a < MIN_ART_LUMA) return { mul: 1 };
        return { mul: clamp(luma(framePixel) / a, 0, 1) };
    }

    // Median over wall samples, so a pet or furniture standing on a few of them does not count.
    function mulFromSamples(pairs) {
        const muls = (pairs || []).filter(([a]) => luma(a) >= MIN_ART_LUMA).map(([a, f]) => tintFrom(a, f).mul).sort((p, q) => p - q);
        if (!muls.length) return 1;
        const m = muls.length >> 1;
        return muls.length % 2 ? muls[m] : (muls[m - 1] + muls[m]) / 2;
    }

    const shouldRepaint = (prev, next) => Math.abs(prev - next) > REPAINT_DELTA;

    function opaque(rgba) {
        for (let i = 3; i < rgba.length; i += 4) if (rgba[i] < 255) return false;
        return rgba.length > 0;
    }

    function medianColor(rgba) {
        const ch = [[], [], []];
        for (let i = 0; i + 3 < rgba.length; i += 4) for (let k = 0; k < 3; k++) ch[k].push(rgba[i + k]);
        return ch.map((v) => v.sort((a, b) => a - b)[v.length >> 1] || 0);
    }

    const BackdropModel = { OVERRIDES, plan, sourceColumns, rowScore, columnScore, chooseSide, chooseColumns, tintFrom, mulFromSamples, shouldRepaint, opaque, medianColor };

    if (typeof module !== 'undefined' && module.exports) { module.exports = { BackdropModel }; return; }
    window.BackdropModel = BackdropModel;
    window.PhoneWorld = window.PhoneWorld || {};

    const TICK_MS = 500;
    const SAMPLE_GRID = 7;
    const artCanvases = {};
    let frameCanvas = null;
    let lastKey = '';
    let lastMul = 1;
    let lastFill = '';
    const stats = { paints: 0, ticks: 0, tickMs: 0, paintMs: 0 };

    const mk = (w, h, opts) => {
        const c = document.createElement('canvas');
        c.width = w;
        c.height = h;
        const x = c.getContext('2d', opts);
        x.imageSmoothingEnabled = false;
        return [c, x];
    };

    function backdropEl() {
        let el = document.getElementById('phone-backdrop');
        if (!el) {
            el = document.createElement('canvas');
            el.id = 'phone-backdrop';
            document.body.appendChild(el);
        }
        return el;
    }

    function gameTopPx(g, scale, dpr) {
        const c = typeof App !== 'undefined' && App.drawer && App.drawer.canvas;
        const r = c && c.getBoundingClientRect();
        if (r && r.height > 0) return Math.round(r.top * dpr);
        return Math.floor((g.heightPx - GAME * scale) / 2);
    }

    function artSource() {
        const bg = typeof App !== 'undefined' && App.background;
        const img = bg && bg.image;
        if (!img || !bg.imageSrc) return null;
        const w = img.naturalWidth || img.width;
        const h = img.naturalHeight || img.height;
        if (!w || !h || img.complete === false) return null;
        return { img, w, h, src: bg.imageSrc };
    }

    function readArt(src, aw) {
        if (!artCanvases[aw]) artCanvases[aw] = mk(aw, GAME, { willReadFrequently: true });
        const [c, x] = artCanvases[aw];
        x.clearRect(0, 0, aw, GAME);
        x.drawImage(src.img, 0, 0, src.w, src.h, 0, 0, aw, GAME);
        return { canvas: c, data: x.getImageData(0, 0, aw, GAME).data };
    }

    function readFrame() {
        if (!frameCanvas) frameCanvas = mk(ART_W, GAME, { willReadFrequently: true });
        const [, x] = frameCanvas;
        x.clearRect(0, 0, ART_W, GAME);
        x.drawImage(App.drawer.canvas, 0, 0, ART_W, GAME);
        return x.getImageData(0, 0, ART_W, GAME).data;
    }

    // Scrolling scenes have no single still image to stretch, so the visible 96 columns of the game frame are the art.
    function readFrameArt(artX) {
        if (!artCanvases.scroll) artCanvases.scroll = mk(GAME, GAME, { willReadFrequently: true });
        const [c, x] = artCanvases.scroll;
        x.clearRect(0, 0, GAME, GAME);
        x.drawImage(frameCanvas[0], artX, 0, GAME, GAME, 0, 0, GAME, GAME);
        return { canvas: c, data: x.getImageData(0, 0, GAME, GAME).data };
    }

    const px = (d, x, y, stride) => [d[(y * stride + x) * 4], d[(y * stride + x) * 4 + 1], d[(y * stride + x) * 4 + 2]];

    // Art pixel (x, y) of an `aw`-wide art sits at frame pixel (x + artX, y); the frame is always 162 wide.
    function wallSamples(art, frame, aw, artX) {
        const pairs = [];
        for (let j = 0; j < SAMPLE_GRID; j++) {
            for (let i = 0; i < SAMPLE_GRID; i++) {
                const x = Math.round(((i + 0.5) / SAMPLE_GRID) * (aw - 1));
                const y = Math.round(((j + 0.5) / SAMPLE_GRID) * (GAME - 1));
                const oa = (y * aw + x) * 4;
                const of = (y * ART_W + x + artX) * 4;
                if (art[oa + 3] < 255 || frame[of + 3] < 255) continue;
                pairs.push([px(art, x, y, aw), px(frame, x + artX, y, ART_W)]);
            }
        }
        return pairs;
    }

    function row(d, y, aw) { return Array.from(d.slice(y * aw * 4, (y + 1) * aw * 4)); }

    // Whether an image's top and bottom rows are fully opaque, cached per source: a transparent
    // background (the outside scenes' transparent_wide.png) has nothing to stretch.
    const opaqueEdges = {};
    function artHasEdges(src, aw) {
        const k = src.src + ':' + src.w + ':' + aw;
        if (!(k in opaqueEdges)) {
            const { data } = readArt(src, aw);
            opaqueEdges[k] = opaque(row(data, 0, aw)) && opaque(row(data, GAME - 1, aw));
        }
        return opaqueEdges[k];
    }

    // How the current scene's background sits in the 162-wide canvas. 'frame': a wide scene whose
    // background image is transparent, so the picture is the game frame itself and its edge rows
    // and columns are what gets stretched (a single colour from the middle of the scene was used
    // before: a purple band above the sky outside).
    function modeOf() {
        const bg = typeof App !== 'undefined' && App.background;
        const src = artSource();
        if (!bg || !src) return { kind: 'scroll', artX: 0, aw: GAME };
        if (bg.width === ART_W && src.w === ART_W) {
            return artHasEdges(src, ART_W) ? { kind: 'wide', artX: 0, aw: ART_W } : { kind: 'frame', artX: 0, aw: ART_W };
        }
        if (src.w === src.h && bg.width === GAME) return { kind: 'old', artX: bg.x || 0, aw: GAME };
        return { kind: 'scroll', artX: bg.x || 0, aw: GAME };
    }

    function paint(el, g, scale, dpr) {
        if (el.width !== g.widthPx || el.height !== g.heightPx) {
            el.width = g.widthPx;
            el.height = g.heightPx;
        }
        const x = el.getContext('2d');
        x.imageSmoothingEnabled = false;
        x.clearRect(0, 0, el.width, el.height);
        const top = gameTopPx(g, scale, dpr);
        const frame = readFrame();
        const m = modeOf();
        const aw = m.aw;
        const wide = m.kind === 'wide' || m.kind === 'frame';
        let drawn = false;
        let mul = 1;
        const art = m.kind === 'scroll' ? readFrameArt(m.artX)
            : m.kind === 'frame' ? { canvas: frameCanvas[0], data: frame }
            : readArt(artSource(), aw);
        const { canvas, data } = art;
        // The game canvas's outermost device pixels come out partly transparent where the WebView
        // scales it (on the 18 Pro Max, white edge pixels read 220: ~14% of the black page behind), so what is behind them must be
        // the same picture, not the black page: a dark hairline round the game otherwise.
        const canvasX = Math.floor((g.widthPx - ART_W * scale) / 2);
        x.drawImage(frameCanvas[0], 0, 0, ART_W, GAME, canvasX, top, ART_W * scale, GAME * scale);
        if (opaque(row(data, 0, aw)) && opaque(row(data, GAME - 1, aw))) {
            const cols = wide
                ? { left: 0, right: aw - 1, leftRows: Array(GAME).fill(0), rightRows: Array(GAME).fill(aw - 1) }
                : chooseColumns(data, m.kind === 'old' ? OVERRIDES[fileOf(artSource().src)] : undefined);
            const p = plan(g, scale, top, cols, wide, m.artX, aw);
            const s = wide ? plan(g, scale, top, cols, false, 0, aw) : p;
            const bands = (rows, q) => {
                for (let y = 0; y < GAME; y++) {
                    const y0 = q.dstY + Math.round((y * q.dstH) / GAME);
                    const y1 = q.dstY + Math.round(((y + 1) * q.dstH) / GAME);
                    x.drawImage(canvas, rows[y], y, 1, 1, q.dstX, y0, q.dstW, y1 - y0);
                }
            };
            if (cols.leftFill) {
                x.fillStyle = `rgb(${cols.leftFill.join(',')})`;
                x.fillRect(s.left.dstX, s.left.dstY, s.left.dstW, s.left.dstH);
            } else {
                bands(cols.leftRows, s.left);
            }
            bands(cols.rightRows, s.right);
            x.drawImage(canvas, 0, p.top.srcY, aw, 1, p.top.dstX, p.top.dstY, p.top.dstW, p.top.dstH);
            x.drawImage(canvas, 0, p.bottom.srcY, aw, 1, p.bottom.dstX, p.bottom.dstY, p.bottom.dstW, p.bottom.dstH);
            const corner = (cx, cy, dx, dy, dw, dh) => {
                const [r, gg, b] = cx === null ? cols.leftFill : px(data, cx, cy, aw);
                x.fillStyle = `rgb(${r},${gg},${b})`;
                x.fillRect(dx, dy, dw, dh);
            };
            corner(cols.leftFill ? null : cols.leftRows[0], 0, 0, 0, s.left.dstW, p.top.dstH);
            corner(cols.leftFill ? null : cols.leftRows[GAME - 1], GAME - 1, 0, p.bottom.dstY, s.left.dstW, p.bottom.dstH);
            corner(cols.rightRows[0], 0, s.right.dstX, 0, s.right.dstW, p.top.dstH);
            corner(cols.rightRows[GAME - 1], GAME - 1, s.right.dstX, p.bottom.dstY, s.right.dstW, p.bottom.dstH);
            // The frame already carries night and dimming; only a separate art image needs matching.
            if (m.kind === 'old' || m.kind === 'wide') mul = mulFromSamples(wallSamples(data, frame, aw, m.artX));
            if (mul < 1) {
                x.fillStyle = `rgba(0,0,0,${1 - mul})`;
                x.fillRect(0, 0, el.width, el.height);
            }
            drawn = true;
        }
        if (!drawn) {
            // Not a plain image (or none): one colour taken from the frame's own edge.
            const edge = frameEdge(frame, m.artX, aw);
            const [r, gg, b] = medianColor(edge);
            x.fillStyle = `rgb(${r},${gg},${b})`;
            x.fillRect(0, 0, el.width, el.height);
            mul = 1;
        }
        stats.paints++;
        return { mul, top, drawn };
    }

    // The left and right edge columns of the art as it sits in the frame: art x artX and artX + aw - 1.
    function frameEdge(frame, artX, aw = GAME) {
        const edge = [];
        const right = Math.min(ART_W - 1, artX + aw - 1);
        for (let y = 0; y < GAME; y++) {
            const a = (y * ART_W + artX) * 4;
            const b = (y * ART_W + right) * 4;
            edge.push(...frame.slice(a, a + 4), ...frame.slice(b, b + 4));
        }
        return edge;
    }

    function frameSignature(frame) {
        let h = 0;
        const mix = (o) => { h = (Math.imul(h, 31) + (frame[o] << 16 | frame[o + 1] << 8 | frame[o + 2])) | 0; };
        for (let x = 0; x < ART_W; x++) { mix(x * 4); mix(((GAME - 1) * ART_W + x) * 4); }
        for (let y = 0; y < GAME; y++) { mix(y * ART_W * 4); mix((y * ART_W + ART_W - 1) * 4); }
        return String(h);
    }

    function keyOf(g, scale, dpr) {
        const src = artSource();
        const bg = typeof App !== 'undefined' && App.background;
        return [g.widthPx, g.heightPx, g.cutoutPx, scale, dpr, src ? src.src + ':' + src.w : 'none', bg && bg.x, bg && bg.width, bg && bg.image && bg.image.complete, typeof App !== 'undefined' && App.currentScene && App.currentScene.image].join('|');
    }

    function tick(force) {
        if (typeof App === 'undefined' || !App.drawer || !App.drawer.canvas || !App.background || !PhoneWorld.geometry || !PhoneWorld.scale) return;
        // The game canvas covers the display and paints its own edges each frame (Drawer.fillMargins);
        // this timer-driven fill is only the fallback for a drawer without margins.
        if (typeof App.drawer.hasMargins === 'function' && App.drawer.hasMargins()) {
            const el = document.getElementById('phone-backdrop');
            if (el && !el.hidden) { el.hidden = true; el.width = 1; el.height = 1; }
            lastKey = '';
            return;
        }
        const t0 = performance.now();
        const g = PhoneWorld.geometry;
        const scale = PhoneWorld.scale;
        const dpr = PhoneWorld.pxRatio ? PhoneWorld.pxRatio() : window.devicePixelRatio || 1;
        const key = keyOf(g, scale, dpr);
        const el = backdropEl();
        el.hidden = false;
        let mul = lastMul;
        let changed = force || key !== lastKey;
        if (!changed) {
            const m = modeOf();
            try {
                const frame = readFrame();
                if (m.kind === 'scroll') {
                    const fill = medianColor(frameEdge(frame, m.artX)).join(',');
                    if (fill !== lastFill) { lastFill = fill; changed = true; }
                } else if (m.kind === 'frame') {
                    // The stretched edges are live game pixels: repaint when they change (sky
                    // tint, night, something walking along an edge).
                    const sig = frameSignature(frame);
                    if (sig !== lastFill) { lastFill = sig; changed = true; }
                } else {
                    mul = mulFromSamples(wallSamples(readArt(artSource(), m.aw).data, frame, m.aw, m.artX));
                    if (shouldRepaint(lastMul, mul)) changed = true;
                }
            } catch (e) { /* unreadable frame: keep what is shown */ }
        }
        stats.ticks++;
        stats.tickMs += performance.now() - t0;
        if (!changed) return;
        const t1 = performance.now();
        try {
            const r = paint(el, g, scale, dpr);
            lastKey = key;
            lastMul = r.mul;
        } catch (e) {
            console.warn('backdrop paint failed', e);
        }
        stats.paintMs += performance.now() - t1;
    }

    PhoneWorld.backdrop = { tick: () => tick(true), stats };

    const origSetScene = typeof App !== 'undefined' && App.setScene;
    if (origSetScene) {
        App.setScene = function (...args) {
            const r = origSetScene.apply(this, args);
            lastKey = '';
            return r;
        };
    }
    setInterval(() => tick(false), TICK_MS);
})();
