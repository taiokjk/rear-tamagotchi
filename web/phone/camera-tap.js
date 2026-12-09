// Pure geometry for the camera's tap area, in game pixels. The camera sprite is only 18x13, far
// smaller than a fingertip, so the area around it is grown (but never into another wall item).
(() => {
    const MIN_SIZE = 28;

    const right = (b) => b.x + b.width;
    const bottom = (b) => b.y + b.height;
    const intersects = (a, b) => a.x < right(b) && b.x < right(a) && a.y < bottom(b) && b.y < bottom(a);

    function fitAxis(pos, size, lo, hi) {
        if (size >= hi - lo) return [lo, hi - lo];
        const p = Math.min(Math.max(pos, lo), hi - size);
        return [p, size];
    }

    // Grows camBox to at least MIN_SIZE square, centred on it; slides (not shrinks) to stay inside
    // gameBox, then trims away from every other box it would touch.
    function tapArea(camBox, otherBoxes, gameBox) {
        const w = Math.max(camBox.width, MIN_SIZE);
        const h = Math.max(camBox.height, MIN_SIZE);
        const cx = camBox.x + camBox.width / 2;
        const cy = camBox.y + camBox.height / 2;
        const [x, fw] = fitAxis(cx - w / 2, w, gameBox.x, right(gameBox));
        const [y, fh] = fitAxis(cy - h / 2, h, gameBox.y, bottom(gameBox));
        let a = { x, y, width: fw, height: fh };
        for (const o of otherBoxes || []) {
            if (!intersects(a, o)) continue;
            // Cut along the side the other box sits on, whichever overlaps least.
            const cuts = [];
            if (o.x + o.width / 2 >= cx) cuts.push({ d: right(a) - o.x, f: () => { a = { ...a, width: o.x - a.x }; } });
            else cuts.push({ d: right(o) - a.x, f: () => { const nx = right(o); a = { ...a, x: nx, width: right(a) - nx }; } });
            if (o.y + o.height / 2 >= cy) cuts.push({ d: bottom(a) - o.y, f: () => { a = { ...a, height: o.y - a.y }; } });
            else cuts.push({ d: bottom(o) - a.y, f: () => { const ny = bottom(o); a = { ...a, y: ny, height: bottom(a) - ny }; } });
            cuts.sort((p, q) => p.d - q.d)[0].f();
        }
        return a;
    }

    function cameraHit(point, area, menuOpen) {
        if (menuOpen || !area || !point) return false;
        return point.x >= area.x && point.x < right(area) && point.y >= area.y && point.y < bottom(area);
    }

    const api = { MIN_SIZE, tapArea, cameraHit };
    if (typeof module !== 'undefined' && module.exports) module.exports = api;
    else window.CameraTap = api;
})();
