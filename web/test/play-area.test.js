const test = require('node:test');
const assert = require('node:assert');
const P = require('../../Tamaweb/src/PlayArea.js');

test('resolveX maps percentages into the play area', () => {
    assert.strictEqual(P.resolveX('0%'), 51);
    assert.strictEqual(P.resolveX('100%'), 162);
    assert.strictEqual(P.resolveX('50%'), 106.5);
});

test('resolveX passes absolute numbers through', () => {
    assert.strictEqual(P.resolveX(20), 20);
});

test('clampX keeps an item inside the play area', () => {
    assert.strictEqual(P.clampX(40, 16), 51);
    assert.strictEqual(P.clampX(200, 16), 146);
    assert.strictEqual(P.clampX(100, 16), 100);
});

test('centreX centres a width in the play area', () => {
    assert.strictEqual(P.centreX(96), 58.5);
});

test('bgPlacement: 96 art sits at x 51, 162 art fills the canvas', () => {
    assert.deepStrictEqual(P.bgPlacement(96, 96), { x: 51, width: 96, wide: false });
    assert.deepStrictEqual(P.bgPlacement(162, 96), { x: 0, width: 162, wide: true });
});

test('bgPlacement: 162 wide but not 96 high is not the wide play area', () => {
    assert.deepStrictEqual(P.bgPlacement(162, 64), { x: 51, width: 96, wide: false });
    assert.deepStrictEqual(P.bgPlacement(162, 162), { x: 51, width: 96, wide: false });
});

test('constants', () => {
    assert.deepStrictEqual([P.X, P.WIDTH, P.ART, P.HEIGHT, P.OLD_X, P.OLD], [51, 111, 162, 96, 51, 96]);
});

test('isFixedBackground: only 96x96 and 162x96 are placed; scrolling art is not', () => {
    assert.ok(P.isFixedBackground(96, 96));
    assert.ok(P.isFixedBackground(162, 96));
    for (const [w, h] of [[960, 96], [766, 764], [288, 96], [240, 240]]) assert.ok(!P.isFixedBackground(w, h));
});

test('shift96 keeps 96-art positions aligned with the original art at x 51', () => {
    assert.strictEqual(P.shift96(0), 51);
    assert.strictEqual(P.shift96(95), 146);
    assert.strictEqual(P.shift96(-20), 31);
});

test('rightEdge is where off-screen entrances and exits sit', () => {
    assert.strictEqual(P.rightEdge(), 162);
});

test('pet wander bounds: left edge is the play area, right edge leaves room for the sprite', () => {
    assert.strictEqual(P.clampX(0, 16), 51);
    assert.strictEqual(P.resolveX('100%') - 16, 146);
    assert.strictEqual(P.X + P.WIDTH - 16, 146);
});

test('offLeft sends negative walk-ins to the right edge, keeps the rest', () => {
    assert.strictEqual(P.offLeft('-30%'), 162);
    assert.strictEqual(P.offLeft('0%'), 51);
    assert.strictEqual(P.offLeft(-32), 162);
    assert.strictEqual(P.offLeft('40%'), '40%');
    assert.strictEqual(P.offLeft(80), 80);
    assert.strictEqual(P.offLeft(8), 8);
    assert.strictEqual(P.offLeft(-999), -999);
    assert.strictEqual(P.offLeft(undefined), undefined);
});

test('overlayX places 162x96 overlays at 0 and everything else at the old offset', () => {
    assert.strictEqual(P.overlayX(162, 96), 0);
    assert.strictEqual(P.overlayX(96, 96), 51);
    assert.strictEqual(P.overlayX(162, 100), 51);
    assert.strictEqual(P.overlayX(288, 96), 51);
});

test('garden grid: 4 columns of 24 wide patches, step 23, sit inside the play area', () => {
    const step = 23, patchW = 24, cols = 4;
    const x0 = P.centreX(step * (cols - 1) + patchW);
    for (let c = 0; c < cols; c++) {
        const x = x0 + step * c;
        assert.ok(x >= P.X, 'col ' + c + ' left edge ' + x);
        assert.ok(x + patchW <= P.rightEdge(), 'col ' + c + ' right edge');
    }
});

test('image puzzle board (3x32) centred in the play area', () => {
    const gx = P.centreX(96);
    assert.ok(gx >= P.X && gx + 96 <= P.rightEdge());
});

test('Tamaweb sources use the play area for the audited minigames', () => {
    const fs = require('node:fs');
    const path = require('node:path');
    const src = (f) => fs.readFileSync(path.join(__dirname, '../../Tamaweb/src', f), 'utf8');
    const app = src('App.js'), act = src('Activities.js');
    assert.ok(/PlayArea\.centreX\(step \* \(maxCols - 1\) \+ patchWidth\)/.test(app));
    assert.ok(/const GX = PlayArea\.centreX\(CELL_SIZE \* TILE_SIZE\)/.test(act));
    assert.ok(/me\.x <= PlayArea\.X \|\| me\.x >= PlayArea\.rightEdge\(\)/.test(act));
});

test('cooking pot: base, soup and rim are drawn at the same x', () => {
    const fs = require('node:fs');
    const path = require('node:path');
    const act = fs.readFileSync(path.join(__dirname, '../../Tamaweb/src/Activities.js'), 'utf8');
    // `parent` does not position a child, so each layer needs the pot's own x.
    for (const layer of ['p01', 'p02', 'p03']) {
        const m = act.match(new RegExp(`cooking_pot_${layer}\\.png',\\s*z: [\\d.]+, x: ([^,]+),`));
        assert.ok(m, 'layer ' + layer + ' not found');
        assert.strictEqual(m[1], 'potX', 'layer ' + layer);
    }
});

test('spinCoverSize: a square of that side, centred in the play area, covers the canvas at any angle', () => {
    const side = P.spinCoverSize();
    const cx = P.resolveX('50%'), cy = P.HEIGHT / 2;
    // While it spins, only the square's inscribed circle is always covered.
    for (const [x, y] of [[0, 0], [P.ART, 0], [0, P.HEIGHT], [P.ART, P.HEIGHT]]) {
        assert.ok(Math.hypot(x - cx, y - cy) <= side / 2, 'corner ' + x + ',' + y);
    }
    assert.strictEqual(side % 2, 0);
    assert.ok(side < 240);
});

test('cooking fills the screen: backdrop, foam and result rays', () => {
    const fs = require('node:fs');
    const path = require('node:path');
    const act = fs.readFileSync(path.join(__dirname, '../../Tamaweb/src/Activities.js'), 'utf8');
    const game = act.slice(act.indexOf('static async cookingGame('), act.indexOf('static async getDressed('));
    assert.ok(/solidColor: [^\n]+\n\s*x: 0, y: 0, width: PlayArea\.ART, height: PlayArea\.HEIGHT,/.test(game), 'backdrop');
    assert.ok(/\{ fullWidth: true \}/.test(game), 'foam');
    assert.ok(/light_rays_01\.png',\s*width: PlayArea\.spinCoverSize\(\), height: PlayArea\.spinCoverSize\(\),\s*x: '50%', y: '50%'/.test(game), 'rays');
});
