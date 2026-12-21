(function (root, factory) {
    const api = factory();
    if (typeof module !== "undefined" && module.exports) module.exports = api;
    else root.PlayArea = api;
})(typeof window !== "undefined" ? window : globalThis, function () {
    const X = 51;
    const WIDTH = 111;
    const ART = 162;
    const HEIGHT = 96;
    const OLD_X = 51;
    const OLD = 96;

    function resolveX(v) {
        if (typeof v === "string" && v.indexOf("%") >= 0) {
            return X + (parseFloat(v) / 100) * WIDTH;
        }
        return v;
    }
    function clampX(x, w) {
        return Math.min(Math.max(x, X), X + WIDTH - w);
    }
    function centreX(w) {
        return X + (WIDTH - w) / 2;
    }
    function bgPlacement(imgW, imgH) {
        if (imgW === ART && imgH === HEIGHT) return { x: 0, width: ART, wide: true };
        return { x: OLD_X, width: OLD, wide: false };
    }
    // overlays/underlays follow the same rule as backgrounds: 162x96 sits at 0, anything else at OLD_X
    function overlayX(imgW, imgH) {
        return imgW === ART && imgH === HEIGHT ? 0 : OLD_X;
    }
    // true for images the engine places itself (square 96 or 162x96); others scroll
    function isFixedBackground(imgW, imgH) {
        return (imgW === OLD && imgH === OLD) || (imgW === ART && imgH === HEIGHT);
    }

    function shift96(x) {
        return x + OLD_X;
    }
    function rightEdge() {
        return X + WIDTH;
    }
    // Side of a square that, centred in the play area, still covers the whole canvas while it spins
    // (only its inscribed circle is covered at every angle). Even, so it centres on whole pixels.
    function spinCoverSize() {
        const cx = X + WIDTH / 2;
        const reach = Math.hypot(Math.max(cx, ART - cx), HEIGHT / 2);
        return Math.ceil(reach) * 2;
    }

    // Walk-ins/outs that used to start or end off-screen left ('-30%') would now be
    // visible in the lens strip (x < X); send them via the right edge instead.
    // '0%' (pet centred on the left edge) becomes a pet standing at the left edge.
    function offLeft(v) {
        if (typeof v === "string" && v.indexOf("%") >= 0) {
            const p = parseFloat(v);
            if (p < 0) return rightEdge();
            if (p === 0) return X;
        } else if (typeof v === "number" && v < 0 && v > -500) {
            return rightEdge();
        }
        return v;
    }

    return { offLeft, shift96, rightEdge, spinCoverSize, X, WIDTH, ART, HEIGHT, OLD_X, OLD, resolveX, clampX, centreX, bgPlacement, overlayX, isFixedBackground };
});
