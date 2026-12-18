// The README's three feature clips, on a 3D model of the phone (tools/readme-3d/phone.html).
// Needs the pet's frames from tools/readme-shots.js first (/tmp/rt-shots/room-life).
//
//   (cd /tmp/pp && npm i puppeteer-core three)
//   NODE_PATH=/tmp/pp/node_modules node tools/readme-3d.js [clip]
//   python3 tools/readme-shots.py 3d                  (writes docs/images/phone-*.gif)
//
//   NODE_PATH=/tmp/pp/node_modules node tools/readme-3d.js check
//       stills of the model alone, turned about, in /tmp/rt-3d-check: for comparing with the
//       product pictures in xiaomi-18-pro-max/
const p = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');

const SERVE = '/tmp/rt-3d-root';
const OUT = '/tmp/rt-3d';
const CHECK = '/tmp/rt-3d-check';
const FRAMES = '/tmp/rt-shots/room-life';
const PORT = 8098;
const FPS = 12;
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// Yaw is about the phone's upright axis: 0 shows the front, pi the back.
const VIEWS = {
    back: [Math.PI, { at: [0, 4.6, 0], distance: 20 }],
    'back-full': [Math.PI, { at: [0, 0, 0], distance: 34 }],
    'back-left': [Math.PI - 0.6, { pitch: 0.25, at: [0, 4.6, 0], distance: 20 }],
    'back-right': [Math.PI + 0.6, { pitch: -0.2, at: [0, 4.6, 0], distance: 20 }],
    'back-low': [Math.PI - 0.25, { pitch: 0.75, at: [0, 3.2, 1], distance: 17 }],
    side: [Math.PI / 2, { at: [0, 5, 0], distance: 16 }],
    front: [0, { at: [0, 0, 0], distance: 34 }],
    'front-left': [0.5, { at: [0, 4.6, 0], distance: 20 }],
    lenses: [Math.PI - 0.15, { pitch: 0.1, at: [1.7, 5.4, 0], distance: 9 }],
};

(async () => {
    if (!fs.existsSync(path.join(FRAMES, '000.png'))) throw new Error('render the pet first: node tools/readme-shots.js');
    const three = path.dirname(path.dirname(require.resolve('three')));
    fs.rmSync(SERVE, { recursive: true, force: true });
    fs.mkdirSync(SERVE, { recursive: true });
    fs.symlinkSync(three, path.join(SERVE, 'three'));
    fs.symlinkSync(FRAMES, path.join(SERVE, 'frames'));
    for (const f of ['phone.html', 'photo.jpg']) fs.copyFileSync(path.join(__dirname, 'readme-3d', f), path.join(SERVE, f));
    const server = spawn('python3', ['-m', 'http.server', String(PORT), '--directory', SERVE], { stdio: 'ignore' });
    await sleep(1200);
    const browser = await p.launch({ executablePath: CHROME, headless: 'new', args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    try {
        const pg = await browser.newPage();
        // Twice the clip's size, so the GIF's frames are scaled down from it and their edges are smooth.
        await pg.setViewport({ width: 720, height: 440, deviceScaleFactor: 2 });
        pg.on('pageerror', (e) => console.log('page error:', e.message));
        pg.on('console', (m) => { if (m.type() === 'error') console.log('console:', m.text()); });
        await pg.goto(`http://localhost:${PORT}/phone.html${process.env.ENV_YAW ? '?env=' + process.env.ENV_YAW : ''}`, { waitUntil: 'networkidle0' });
        await pg.evaluate(() => window.ready);
        const only = process.argv[2];
        if (only === 'check') {
            fs.rmSync(CHECK, { recursive: true, force: true });
            fs.mkdirSync(CHECK, { recursive: true });
            for (const [name, [yaw, how]] of Object.entries(VIEWS)) {
                await pg.evaluate((y, h) => window.turntable(y, h), yaw, how);
                await pg.screenshot({ path: path.join(CHECK, name + '.png') });
            }
            console.log('check:', Object.keys(VIEWS).join(' '));
            return;
        }
        const clips = await pg.evaluate(() => window.clips);
        for (const [name, seconds] of Object.entries(clips)) {
            if (only && only !== name) continue;
            const dir = path.join(OUT, name);
            fs.rmSync(dir, { recursive: true, force: true });
            fs.mkdirSync(dir, { recursive: true });
            const count = Math.round(seconds * FPS);
            for (let i = 0; i < count; i++) {
                await pg.evaluate((n, t) => window.renderAt(n, t), name, i / FPS);
                await pg.screenshot({ path: path.join(dir, String(i).padStart(3, '0') + '.png') });
            }
            console.log(name, count, 'frames');
        }
    } finally {
        await browser.close();
        server.kill();
    }
})().catch((e) => { console.error(e); process.exit(1); });
