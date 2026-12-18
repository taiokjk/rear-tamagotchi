// Renders the README's pictures: the game exactly as the app draws it on the rear display
// (976x596, the phone's own geometry), in headless Chrome with the phone's side stubbed.
// Nothing here comes from a real phone: the notifications and readings are made up.
//
//   ./gradlew :app:assembleDebug                      (builds the assets this serves)
//   mkdir -p /tmp/pp && (cd /tmp/pp && npm i puppeteer-core)
//   NODE_PATH=/tmp/pp/node_modules node tools/readme-shots.js
//   python3 tools/readme-shots.py                     (lens mask, GIFs; writes docs/images/)
const p = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const { spawn, execFileSync } = require('child_process');

const ROOT = path.join(__dirname, '..');
const ASSETS = path.join(ROOT, 'app/build/generated/tamaweb/assets');
const SERVE = '/tmp/rt-shots-root';
const OUT = '/tmp/rt-shots';
const PORT = 8099;
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// The Xiaomi 18 Pro Max's rear display, as the app reports it (RearGeometry).
const GEOMETRY = { widthPx: 976, heightPx: 596, cutoutPx: 296, cornerPx: 101, bottomBlockedPx: 93, lenses: [{ cx: 145, cy: 143, r: 133 }, { cx: 141, cy: 444, r: 134 }], touchLeftPx: 284 };
const STATE = { wifiLevel: 3, cellLevel: 4, airplane: false, weather: 'cloudy', tempC: 26.4, unit: 'C', batteryPct: 98, charging: false };
const notice = (pkg, app, title, text, n = 1) => ({ key: `0|${pkg}|${n}|demo|1`, pkg, app, title, text, lines: [], postedAt: Date.now(), icon: `/notice-icons/${pkg}.png` });

async function boot(browser, hour) {
    const pg = await browser.newPage();
    await pg.setViewport({ width: GEOMETRY.widthPx, height: GEOMETRY.heightPx, deviceScaleFactor: 1 });
    pg.on('pageerror', (e) => console.log('page error:', e.message));
    await pg.evaluateOnNewDocument((hour, geometry) => {
        if (hour != null) Date.prototype.getHours = function () { return hour; };
        window.AndroidPhone = {
            geometry: () => geometry, uiScale: () => 1, saveBackup() {}, loadBackup: () => '', openCamera() {},
            openNotification() {}, dismissNotification() {}, requestText() {}, cancelText() {}, sleep() {}, ringerSilent: () => true,
        };
    }, hour, JSON.stringify(GEOMETRY));
    await pg.goto(`http://localhost:${PORT}/tamaweb/index.html`, { waitUntil: 'networkidle2' });
    await sleep(3500);
    // A new game asks for a name first.
    await pg.evaluate(() => { const b = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (b) b.click(); });
    await sleep(2500);
    await pg.evaluate((state) => {
        App.pet.stats.is_egg = false;
        App.pet.stats.is_sleeping = false;
        // What a brand-new game leaves about: the hatched egg and the "tap here" hand.
        try { App.pet.eggObject && App.pet.eggObject.removeObject(); } catch (e) { /* no egg */ }
        document.head.appendChild(Object.assign(document.createElement('style'), { textContent: '.tap-reminder { display: none !important; }' }));
        App.settings.playSound = false;
        // A new game's first mail delivery takes the pet outside in the middle of a clip.
        Activities.getMail = () => {};
        document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove()));
        try { App.toggleGameplayControls(true); } catch (e) { /* already on */ }
        App.setScene(App.scene.home);
        PhoneWorld.onState(state);
        // Always the smooth rate: these are for looking at.
        App.frameInterval = () => 1000 / 30;
    }, STATE);
    await sleep(2000);
    return pg;
}

const shot = (pg, name) => pg.screenshot({ path: path.join(OUT, name + '.png') });
async function frames(pg, name, count, everyMs, during) {
    fs.mkdirSync(path.join(OUT, name), { recursive: true });
    for (let i = 0; i < count; i++) {
        if (during) await during(i);
        await pg.screenshot({ path: path.join(OUT, name, String(i).padStart(3, '0') + '.png') });
        await sleep(everyMs);
    }
}
const objectCentre = (pg, kind) => pg.evaluate((kind) => {
    const o = App.drawer.objects.find((o) => o && o.kind === kind && !o.isRemoved && !o.hidden);
    if (!o) return null;
    const b = o.getBoundingBox(), r = App.drawer.gameClientRect(), k = r.width / App.drawer.bounds.width;
    return { x: r.left + (b.x + b.width / 2) * k, y: r.top + (b.y + b.height / 2) * k };
}, kind);
const closeAll = (pg) => pg.evaluate(() => { try { App.closeAllDisplays(); } catch (e) { /* none open */ } });

(async () => {
    if (!fs.existsSync(path.join(ASSETS, 'tamaweb/index.html'))) throw new Error('build the app first: ./gradlew :app:assembleDebug');
    fs.rmSync(OUT, { recursive: true, force: true });
    fs.mkdirSync(OUT, { recursive: true });
    fs.rmSync(SERVE, { recursive: true, force: true });
    fs.mkdirSync(path.join(SERVE, 'notice-icons'), { recursive: true });
    fs.symlinkSync(path.join(ASSETS, 'tamaweb'), path.join(SERVE, 'tamaweb'));
    fs.symlinkSync(path.join(ASSETS, 'phone'), path.join(SERVE, 'phone'));
    execFileSync('python3', [path.join(__dirname, 'readme-shots.py'), 'icons', path.join(SERVE, 'notice-icons')]);
    const server = spawn('python3', ['-m', 'http.server', String(PORT), '--directory', SERVE], { stdio: 'ignore' });
    await sleep(1200);
    const browser = await p.launch({ executablePath: CHROME, headless: 'new' });
    try {
        const pg = await boot(browser, 13);

        await shot(pg, 'room');
        await frames(pg, 'room-life', 48, 110);

        // A notification: the envelope, then the letter.
        await pg.evaluate((n) => PhoneWorld.onNotice(n), notice('com.example.chat', 'Chat', 'Mai', 'Dinner at 7? I booked the table by the window.'));
        await frames(pg, 'notice', 16, 110);
        // What a tap on the envelope does (notice-world.js onRelease).
        await pg.evaluate(() => PhoneWorld.noticeWorld.perform(PhoneWorld.noticeWorld.machine.tapEnvelope(Date.now())));
        await frames(pg, 'notice-b', 10, 110);
        await sleep(600);
        await shot(pg, 'letter');
        await frames(pg, 'notice-c', 8, 110);
        const buttons = await pg.evaluate(() => { const all = [...document.querySelectorAll('.notice-btn')]; const b = all.find((e) => /close/i.test(e.textContent)) || all[all.length - 1]; const names = all.map((e) => e.textContent).join(' | '); if (b) b.click(); return names; });
        console.log('letter buttons:', buttons);
        await sleep(1200);

        // Left unopened, each envelope is carried to the carousel around the lenses.
        const later = [notice('com.example.mail', 'Mail', 'Your parcel is on its way', 'Arriving tomorrow before noon.'), notice('com.example.photos', 'Photos', 'One year ago today', '12 new memories.'), notice('com.example.chat', 'Chat', 'Mai', 'See you there!', 2), notice('com.example.music', 'Music', 'New this week', 'A playlist made for you.')];
        for (const [i, n] of later.entries()) {
            await pg.evaluate((n) => PhoneWorld.onNotice(n), n);
            if (i === 0) await frames(pg, 'carry', 120, 110);
            else await sleep(17000);
        }
        await sleep(15000);
        await closeAll(pg);
        await sleep(600);
        await shot(pg, 'carousel');

        // The game's own menu, in the play area beside the lenses.
        const mid = { x: 620, y: 420 };
        await pg.mouse.click(mid.x, mid.y);
        await sleep(1500);
        await shot(pg, 'menu');
        await closeAll(pg);
        await sleep(700);

        // The light switch.
        const sw = await objectCentre(pg, 'switch');
        if (sw) { await pg.mouse.click(sw.x, sw.y); await sleep(900); await shot(pg, 'light-off'); await pg.mouse.click(sw.x, sw.y); await sleep(600); }
        else console.log('no light switch in this room:', await pg.evaluate(() => App.drawer.objects.filter((o) => o && o.kind).map((o) => o.kind).join(',')));
        await pg.close();

        const night = await boot(browser, 22);
        await shot(night, 'night');
        await night.close();
    } finally {
        await browser.close();
        server.kill();
    }
    console.log('frames in', OUT);
})().catch((e) => { console.error(e); process.exit(1); });
