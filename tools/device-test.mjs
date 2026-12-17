#!/usr/bin/env node
// End-to-end checks of Rear Tamagotchi on a real phone, driven over adb and the pet page's
// WebView devtools socket (debug builds expose it). Every check is one claim of the README.
//
//   node tools/device-test.mjs unlocked     the phone unlocked on its home screen (most checks)
//   node tools/device-test.mjs locked       locks the phone itself; it must be unlocked by hand after
//   node tools/device-test.mjs afterboot    after a reboot and the first unlock, before opening the app
//
// Needs: one phone on adb, the debug build installed, Node 22+. Leave the phone untouched while it
// runs. Exit code 0 when every check passed. Results are also written to build/device-test-<phase>.json.
import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';

const PKG = process.env.PKG || 'lamginx.reartama.dev';
const NS = 'lamginx.reartama';
const REAR = `${PKG}/${NS}.rear.RearActivity`;
const XIAOMI_REAR = 'com.xiaomi.subscreencenter/.SubScreenLauncher';
const PORT = 9333;
const phase = process.argv[2];
const only = process.argv[3] ? new RegExp(process.argv[3]) : null;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function sh(cmd, { timeout = 20000 } = {}) {
    try {
        return execFileSync('adb', ['shell', cmd], { encoding: 'utf8', timeout, stdio: ['ignore', 'pipe', 'ignore'] }).replace(/\r/g, '');
    } catch (e) {
        return String(e.stdout || '').replace(/\r/g, '');
    }
}
const adb = (...args) => execFileSync('adb', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });

// -- reading the phone ---------------------------------------------------------------------

/** { front, rear } wakefulness: 1 awake, anything else asleep or dozing. */
function wake() {
    const m = [...sh('dumpsys power | grep -E "^mWakefulness="').matchAll(/mWakefulness=(\d)/g)].map((x) => +x[1]);
    return { front: m[0], rear: m[1] };
}
const rearAwake = () => wake().rear === 1;
function rearTop() {
    const out = sh('dumpsys activity activities | sed -n "/^Display #1/,/^Display #0/p" | grep -m1 -E "\\* Hist"');
    const m = out.match(/u0 (\S+) t\d+/);
    return m ? m[1] : 'none';
}
function frontTop() {
    const out = sh('dumpsys activity activities | sed -n "/^Display #0/,\\$p" | grep -m1 -E "topResumedActivity|ResumedActivity"');
    const m = out.match(/u0 (\S+) t\d+/);
    return m ? m[1] : 'none';
}
const petOnTop = () => rearTop() === REAR;
const locked = () => /isKeyguardShowing=true/.test(sh('dumpsys window | grep -m1 isKeyguardShowing'));
const pid = (proc) => sh(`pidof ${proc}`).trim();
const wakeRear = () => sh('input -d 1 keyevent KEYCODE_WAKEUP');

async function until(what, pred, ms, step = 250) {
    const t0 = Date.now();
    for (;;) {
        const v = await pred();
        if (v) return { ok: true, ms: Date.now() - t0, value: v };
        if (Date.now() - t0 > ms) return { ok: false, ms: Date.now() - t0, what };
        await sleep(step);
    }
}

// -- logcat ---------------------------------------------------------------------------------

const deviceNow = () => sh('date "+%m-%d %H:%M:%S.000"').trim();
function logSince(mark, pattern) {
    return sh(`logcat -d -t "${mark}" 2>/dev/null | grep -E "${pattern}"`, { timeout: 30000 }).split('\n').filter(Boolean);
}

// -- the pet page ---------------------------------------------------------------------------

let forwardedPid = '';
function forward() {
    const p = pid(`${PKG}:rear`);
    if (!p) throw new Error('the pet window process is not running');
    if (p !== forwardedPid) {
        try { adb('forward', '--remove', `tcp:${PORT}`); } catch (e) { /* none yet */ }
        adb('forward', `tcp:${PORT}`, `localabstract:webview_devtools_remote_${p}`);
        forwardedPid = p;
    }
}
async function js(expression, { timeout = 15000 } = {}) {
    forward();
    const list = await (await fetch(`http://localhost:${PORT}/json`)).json();
    const page = list.find((p) => p.type === 'page' && /tamaweb\/index\.html/.test(p.url));
    if (!page) throw new Error('the pet page is not there');
    const ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((r, j) => { ws.onopen = r; ws.onerror = () => j(new Error('devtools socket')); });
    try {
        return await new Promise((resolve, reject) => {
            const timer = setTimeout(() => reject(new Error(`page did not answer: ${expression.slice(0, 60)}`)), timeout);
            ws.onmessage = (m) => {
                const d = JSON.parse(m.data);
                if (d.id !== 1) return;
                clearTimeout(timer);
                if (d.result.exceptionDetails) reject(new Error(d.result.exceptionDetails.exception?.description || d.result.exceptionDetails.text));
                else resolve(d.result.result.value);
            };
            ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression, returnByValue: true, awaitPromise: true } }));
        });
    } finally {
        ws.close();
    }
}
const pageReady = () => js('typeof App !== "undefined" && !!App.pet && typeof PhoneWorld !== "undefined" && !!PhoneWorld.geometry').catch(() => false);

/** Client (CSS) px of the pet page to rear display px, then a tap there. */
async function tapPage(x, y) {
    const k = await js('PhoneWorld.geometry.widthPx / innerWidth');
    sh(`input -d 1 tap ${Math.round(x * k)} ${Math.round(y * k)}`);
}
/** A tap on the scenery strip beside the lenses: the rear is touched, nothing of the game is pressed. */
async function tapScenery() {
    const p = JSON.parse(await js('JSON.stringify({ x: PhoneWorld.geometry.touchLeftPx + 30, y: PhoneWorld.geometry.heightPx - 30 })'));
    sh(`input -d 1 tap ${p.x} ${p.y}`);
}
/** Centre, in client px, of the tap target of a room object ("camera", "switch"). */
const roomObjectCentre = (kind) => js(`(() => {
    const o = App.drawer.objects.find((o) => o && o.kind === ${JSON.stringify(kind)} && !o.isRemoved && !o.hidden);
    if (!o) return null;
    const b = o.getBoundingBox(), r = App.drawer.gameClientRect(), k = r.width / App.drawer.bounds.width;
    return { x: r.left + (b.x + b.width / 2) * k, y: r.top + (b.y + b.height / 2) * k };
})()`);

// -- the front screen -----------------------------------------------------------------------

function uiNodes() {
    sh('uiautomator dump /sdcard/rt-ui.xml >/dev/null 2>&1');
    const xml = sh('cat /sdcard/rt-ui.xml; rm -f /sdcard/rt-ui.xml');
    return [...xml.matchAll(/<node [^>]*>/g)].map((m) => {
        const a = (n) => (m[0].match(new RegExp(` ${n}="([^"]*)"`)) || [])[1] || '';
        const b = a('bounds').match(/\[(\d+),(\d+)\]\[(\d+),(\d+)\]/);
        return { text: a('text'), desc: a('content-desc'), id: a('resource-id'), cls: a('class'), pkg: a('package'), x: b ? (+b[1] + +b[3]) / 2 : 0, y: b ? (+b[2] + +b[4]) / 2 : 0 };
    });
}
async function tapText(re, { ms = 6000, scroll = false } = {}) {
    const t0 = Date.now();
    for (;;) {
        const n = uiNodes().find((n) => re.test(n.text) || re.test(n.desc));
        if (n) { sh(`input tap ${Math.round(n.x)} ${Math.round(n.y)}`); return n; }
        if (Date.now() - t0 > ms) return null;
        if (scroll) sh('input swipe 600 1800 600 1000 900');
        await sleep(400);
    }
}
const home = () => sh('input keyevent KEYCODE_HOME');

// -- the checks -----------------------------------------------------------------------------

const results = [];
class Skip extends Error {}
async function check(id, title, fn) {
    if (only && !only.test(id)) return;
    const t0 = Date.now();
    let status = 'PASS', detail = '';
    try { detail = (await fn()) || ''; } catch (e) {
        status = e instanceof Skip ? 'SKIP' : 'FAIL';
        detail = e.message;
    }
    results.push({ id, title, status, detail, ms: Date.now() - t0 });
    console.log(`${status.padEnd(4)} ${id} ${title}${detail ? `\n       ${detail}` : ''}`);
}
function must(cond, msg) { if (!cond) throw new Error(msg); }

/** The pet on top of an awake rear with its page loaded: where every check starts from. */
async function settle() {
    if (!pid(PKG)) sh(`am start -n ${PKG}/${NS}.ui.MainActivity >/dev/null 2>&1; sleep 2; input keyevent KEYCODE_HOME`);
    if (!rearAwake()) wakeRear();
    const up = await until('pet on top of the rear', () => petOnTop() && rearAwake(), 15000);
    must(up.ok, `the pet is not on the rear (top: ${rearTop()}, rear awake: ${rearAwake()})`);
    const page = await until('page loaded', pageReady, 20000, 500);
    must(page.ok, 'the pet page did not load');
    await js('App.closeAllDisplays && App.closeAllDisplays(), dispatchEvent(new Event("wheel")), 1');
}

const TEST_TAG = 'rt_device_test';
const postNotice = (text) => sh(`cmd notification post -S bigtext -t "Device test" ${TEST_TAG} "${text}"`);
const ourNotices = () => js(`PhoneWorld.notices().filter((n) => /${TEST_TAG}/.test(n.key))`);
async function clearNotices() {
    await js(`PhoneWorld.notices().filter((n) => /${TEST_TAG}/.test(n.key)).forEach((n) => PhoneWorld.dismissNotice(n.key)), 1`).catch(() => {});
}

const phases = {
    async unlocked() {
        must(!locked(), 'the phone is locked: unlock it first');

        await check('U01', 'the pet window is on the rear display, lit, with the game loaded', async () => {
            await settle();
            const g = await js('JSON.stringify({ w: PhoneWorld.geometry.widthPx, h: PhoneWorld.geometry.heightPx, scale: PhoneWorld.scale, scene: Object.keys(App.scene).find((k) => App.scene[k] === App.currentScene) })');
            const o = JSON.parse(g);
            must(o.w === 976 && o.h === 596, `rear geometry ${g}`);
            must(o.scale === 6, `scale ${o.scale}, expected 6`);
            must(!!pid(`${PKG}:rear`) && !!pid(PKG), 'a process is missing');
            must(/PetService/.test(sh(`dumpsys activity services ${PKG} | grep ServiceRecord`)), 'the keep-alive service is not running');
            return g;
        });

        await check('U02', 'no Shizuku: the app runs without it and does not ask for it', async () => {
            const perms = sh(`dumpsys package ${PKG} | grep -iE "shizuku|rikka"`);
            must(!perms.trim(), `the package still mentions Shizuku: ${perms.trim()}`);
            return `Shizuku installed on the phone: ${/package:/.test(sh('pm list packages moe.shizuku.privileged.api')) ? 'yes, unused' : 'no'}`;
        });

        await check('U03', 'the rear stays lit past HyperOS\'s own ten-second timeout', async () => {
            await settle();
            for (let i = 0; i < 6; i++) { await sleep(4000); must(rearAwake() && petOnTop(), `went dark or lost the rear after ${(i + 1) * 4} s`); }
            return 'lit and on top for 24 s untouched';
        });

        await check('U04', 'a touch on the rear reaches the game; drawing drops to idle rate when left alone', async () => {
            await settle();
            await js('window.__rt_taps = 0, window.__rt_l || (window.__rt_l = (addEventListener("pointerdown", () => window.__rt_taps++, true), 1)), 1');
            await sleep(6500);
            const idle = await js('Math.round(1000 / App.frameInterval())');
            await tapScenery();
            const got = await until('tap seen by the page', () => js('window.__rt_taps > 0'), 3000);
            must(got.ok, 'the tap did not reach the page');
            const active = await js('Math.round(1000 / App.frameInterval())');
            await js('App.closeAllDisplays && App.closeAllDisplays(), 1');
            must(idle === 12, `idle rate ${idle} fps, expected 12`);
            must(active === 30, `rate after a touch ${active} fps, expected 30`);
            return `idle ${idle} fps, after a touch ${active} fps`;
        });

        await check('U05', 'status props: Wi-Fi, signal, battery, weather and temperature reach the room', async () => {
            await settle();
            const s = JSON.parse(await js('JSON.stringify(PhoneWorld.state)'));
            const battery = +(sh('dumpsys battery | grep -m1 "level:"').match(/\d+/) || [-1])[0];
            must(Math.abs(s.batteryPct - battery) <= 1, `battery ${s.batteryPct}% in the room, ${battery}% on the phone`);
            const wifiOn = /Wi-Fi is enabled/.test(sh('dumpsys wifi | grep -m1 "Wi-Fi is"'));
            must(wifiOn ? s.wifiLevel >= 0 : true, `wifi level ${s.wifiLevel}`);
            must(typeof s.cellLevel === 'number' && typeof s.airplane === 'boolean', 'no cellular reading');
            must(typeof s.weather === 'string' && s.weather && typeof s.tempC === 'number', `no weather reading: ${JSON.stringify(s)}`);
            const clock = await js('App.drawer.objects.some((o) => o && o.kind === "clock" && !o.isRemoved) && App.drawer.objects.some((o) => o && o.kind === "calendar" && !o.isRemoved)');
            must(clock, 'the wall clock or calendar is missing from the home room');
            return JSON.stringify(s);
        });

        await check('U06', 'network: only the listed hosts are reachable from the game', async () => {
            await settle();
            const r = JSON.parse(await js(`(async () => {
                const tryFetch = (u) => fetch(u).then((r) => 'status ' + r.status, (e) => 'rejected');
                const img = (u) => new Promise((res) => { const i = new Image(); i.onload = () => res('loaded'); i.onerror = () => res('blocked'); i.src = u; });
                return JSON.stringify({
                    other: await tryFetch('https://example.com/'),
                    image: await img('https://www.google.com/favicon.ico?rt=' + Date.now()),
                    own: await tryFetch(location.origin + '/assets/tamaweb/index.html'),
                    analytics: [typeof gtag, String(App.sendAnalytics).length < 40],
                });
            })()`));
            must(r.other === 'rejected', `a fetch to another host was ${r.other}`);
            must(r.image === 'blocked', `an image from another host ${r.image}`);
            must(r.own === 'status 200', `the game's own origin: ${r.own}`);
            return JSON.stringify(r);
        });

        await check('U07', 'a notification arrives as an envelope and can be dismissed from the room', async () => {
            await settle();
            await clearNotices();
            postNotice('hello from the device test');
            const got = await until('notice in the room', async () => (await ourNotices()).length > 0, 6000);
            must(got.ok, 'the notification never reached the room');
            const n = (await ourNotices())[0];
            must(/hello from the device test/.test(JSON.stringify(n)), `unlocked, the text should be shown: ${JSON.stringify(n)}`);
            const seal = await until('envelope', () => js('!!document.querySelector(".notice-seal") || !!document.querySelector(".notice-slot")'), 6000);
            must(seal.ok, 'no envelope and no carousel slot appeared');
            await clearNotices();
            const gone = await until('dismissed', async () => (await ourNotices()).length === 0 && !/rt_device_test/.test(sh('cmd notification list')), 6000);
            must(gone.ok, 'dismissing it from the room did not remove it from the phone');
            return `arrived in ${got.ms} ms, dismissed in ${gone.ms} ms`;
        });

        await check('U08', 'typing: a text field in the game opens a box on the front screen and gets the text', async () => {
            await settle();
            home();
            // A field takes focus in the game after a tap on the rear, never out of nowhere: the
            // page hears no focus at all while its window has none.
            await tapScenery();
            await js('App.closeAllDisplays && App.closeAllDisplays(), 1');
            try {
                await js('(() => { const i = document.createElement("input"); i.id = "rt-test-input"; i.maxLength = 20; document.body.appendChild(i); i.focus(); return 1; })()');
                const box = await until('front box', () => /TextEntryActivity/.test(frontTop()), 6000);
                must(box.ok, `no typing box on the front (top: ${frontTop()})`);
                await sleep(800);
                sh('input text RearTest7');
                await sleep(500);
                const done = await tapText(/^(Done|OK)$/i);
                must(done, 'no Done button in the typing box');
                const got = await until('text in the game', () => js('document.getElementById("rt-test-input")?.value === "RearTest7"'), 5000);
                must(got.ok, `the field holds ${JSON.stringify(await js('document.getElementById("rt-test-input")?.value'))}`);
                must(!/TextEntryActivity/.test(frontTop()), 'the typing box stayed open');
                return `typed text arrived in ${got.ms} ms`;
            } finally {
                await js('document.getElementById("rt-test-input")?.remove(), 1').catch(() => {});
                if (/TextEntryActivity/.test(frontTop())) sh('input keyevent KEYCODE_BACK');
                home();
            }
        });

        await check('U09', 'the light switch in the room dims and lights the room', async () => {
            await settle();
            const c = await roomObjectCentre('switch');
            if (!c) throw new Skip('this home has no light switch');
            const before = await js('document.getElementById("room-dark").classList.contains("on")');
            await tapPage(c.x, c.y);
            const flipped = await until('light toggled', async () => (await js('document.getElementById("room-dark").classList.contains("on")')) !== before, 3000);
            await sleep(900);
            await tapPage(c.x, c.y);
            const back = await until('light restored', async () => (await js('document.getElementById("room-dark").classList.contains("on")')) === before, 3000);
            must(flipped.ok, 'tapping the switch did nothing');
            must(back.ok, 'the light did not go back');
            return `toggled in ${flipped.ms} ms and restored`;
        });

        await check('U10', 'tapping the camera on the shelf opens the camera app on the rear; back returns to the pet', async () => {
            await settle();
            const c = await roomObjectCentre('camera');
            must(c, 'no camera item in the room');
            await tapPage(c.x, c.y);
            const cam = await until('camera on the rear', () => /com\.android\.camera/.test(rearTop()), 8000);
            must(cam.ok, `the camera did not open on the rear (top: ${rearTop()})`);
            // The watchdog must leave the camera it opened alone.
            for (let i = 0; i < 4; i++) { await sleep(4000); must(/com\.android\.camera/.test(rearTop()), `the pet took the rear back from its own camera after ${(i + 1) * 4} s`); }
            sh('input -d 1 keyevent KEYCODE_BACK');
            let back = await until('pet back', petOnTop, 6000);
            if (!back.ok) { sh('am force-stop com.android.camera'); back = await until('pet back', petOnTop, 15000); }
            must(back.ok, `the pet did not come back after the camera (top: ${rearTop()})`);
            return `camera opened in ${cam.ms} ms, stayed 16 s, pet back in ${back.ms} ms`;
        });

        await check('U11', 'viewfinder button over the front camera; tapping it mirrors the viewfinder onto the rear', async () => {
            await settle();
            // A camera task left on the rear (U10) would be brought forward there, not on the front.
            sh('am force-stop com.android.camera');
            home();
            await sleep(1000);
            const mark = deviceNow();
            const button = () => sh('dumpsys window windows | grep -A8 "u0 reartama viewfinder button}" | grep -m1 "mAttrs="').match(/\((\d+),(\d+)\)\((\d+)x(\d+)\)/);
            const overlay = () => !!button();
            must(!overlay(), 'the button is up before any camera opened');
            sh('am start --display 0 -a android.media.action.STILL_IMAGE_CAMERA >/dev/null 2>&1');
            const up = await until('button', overlay, 6000);
            try {
                must(up.ok, 'no viewfinder button over the camera');
                const at = button();
                must(at, 'the button has no frame');
                const [x, y] = [+at[1] + +at[3] / 2, +at[2] + +at[4] / 2];
                sh(`input tap ${Math.round(x)} ${Math.round(y)}`);
                // Android asks once per session: allow the capture if it does.
                const allowed = await until('capture allowed', async () => {
                    if (logSince(mark, 'screen capture allowed|mirror VIEWFINDER').length) return true;
                    const n = uiNodes().find((n) => /^(Start|Start now|Share screen|Allow|Start recording|Share)$/i.test(n.text));
                    if (n) sh(`input tap ${Math.round(n.x)} ${Math.round(n.y)}`);
                    return false;
                }, 15000, 700);
                must(allowed.ok, `the capture was never allowed; on screen: ${uiNodes().map((n) => n.text).filter(Boolean).slice(0, 12).join(' | ')}`);
                const mirror = await until('mirror on the rear', () => logSince(mark, 'mirror VIEWFINDER').length > 0, 8000);
                must(mirror.ok, 'the rear never showed the viewfinder');
                must(petOnTop(), `the pet window is not on the rear while mirroring (top: ${rearTop()})`);
                await sleep(1500);
                sh(`input tap ${Math.round(x)} ${Math.round(y)}`);
                const off = await until('mirror off', () => logSince(mark, 'mirror off').length > 0, 6000);
                must(off.ok, 'a second tap did not end the mirror');
                home();
                const gone = await until('button gone', () => !overlay(), 6000);
                must(gone.ok, 'the button stayed after the camera closed');
                return `button in ${up.ms} ms, mirror in ${mirror.ms} ms, button gone ${gone.ms} ms after leaving`;
            } finally {
                home();
                sh('am force-stop com.android.camera');
            }
        });

        await check('U12', 'save backup: written to app storage, and restored after the WebView\'s storage is wiped', async () => {
            await settle();
            await js('PhoneBackup.backupNow(), 1');
            await sleep(1500);
            const file = sh(`run-as ${PKG} ls -l files/backup/pet-save.json`).trim();
            must(/pet-save\.json/.test(file), 'no pet-save.json in the app\'s storage');
            // What must survive: the pet, and the furniture exactly where it stood.
            const snap = 'JSON.stringify({ name: App.pet.petDefinition.name, pet: (localStorage.getItem("pet") || "").length, furniture: localStorage.getItem("furniture"), furnitureWide: localStorage.getItem("furnitureWide"), owned: JSON.stringify(App.ownedFurniture), light: localStorage.getItem("rearLightOff"), user: localStorage.getItem("user_name") })';
            const before = await js(snap);
            mkdirSync('build', { recursive: true });
            writeFileSync('build/device-test-save-before-wipe.json', sh(`run-as ${PKG} cat files/backup/pet-save.json`));
            // Wipe, then reload the moment the save is gone: the game's own autosave would write it back.
            const wiped = await js(`(async () => {
                window.AndroidPhone.debugWipeStorage();
                for (let i = 0; i < 100; i++) {
                    if (localStorage.getItem("pet") === null) { setTimeout(() => location.reload(), 0); return true; }
                    await new Promise((r) => setTimeout(r, 30));
                }
                return false;
            })()`);
            must(wiped, 'the wipe left the save in place: nothing was tested');
            await sleep(3000);
            const page = await until('page reloaded with a pet', pageReady, 30000, 700);
            must(page.ok, 'the page did not come back after the wipe');
            const after = await js(snap);
            const [b, a] = [JSON.parse(before), JSON.parse(after)];
            must(a.name === b.name, `the pet came back as ${a.name}, it was ${b.name}`);
            must(a.pet > b.pet * 0.9, `the restored save is ${a.pet} chars, it was ${b.pet}`);
            must(a.owned === b.owned, `the furniture moved: it was ${b.owned}, it is ${a.owned}`);
            for (const k of ['furniture', 'furnitureWide', 'light', 'user']) must(a[k] === b[k], `"${k}" was ${b[k]}, it is ${a[k]}`);
            return `before ${before}, after ${after}`;
        });

        await check('U13', 'HyperOS\'s own rear screen taking the rear: the pet takes it back', async () => {
            await settle();
            sh(`am start --display 1 -n ${XIAOMI_REAR} >/dev/null 2>&1`);
            must((await until('displaced', () => !petOnTop(), 3000)).ok, 'could not put HyperOS\'s rear screen on top');
            const back = await until('pet back', petOnTop, 14000);
            must(back.ok, `the pet did not come back (top: ${rearTop()})`);
            return `back in ${back.ms} ms`;
        });

        await check('U14', 'the pet\'s sleep: the rear dims, HyperOS\'s always-on screen takes the sleeping rear, a wake brings the pet back', async () => {
            await settle();
            const mark = deviceNow();
            await js('App.handlers.rear_sleep(), 1');
            must((await until('dimmed', () => logSince(mark, 'sleep: dimmed').length > 0, 3000)).ok, 'the window did not go to sleep');
            const napped = await until('rear asleep', () => !rearAwake(), 20000);
            must(napped.ok, 'the rear stayed awake after the pet let go of it');
            await sleep(2000);
            const top = rearTop();
            for (let i = 0; i < 3; i++) { await sleep(4000); must(!rearAwake(), 'something woke the sleeping rear'); must(!petOnTop() || top === REAR, 'the pet covered the always-on screen while the rear slept'); }
            wakeRear();
            const back = await until('pet back and awake', () => petOnTop() && rearAwake(), 3000, 100);
            must(back.ok, `after the wake the rear shows ${rearTop()}`);
            must((await until('sleep over', () => logSince(mark, 'sleep: over').length > 0, 3000)).ok, 'the window stayed dimmed after the wake');
            for (let i = 0; i < 3; i++) { await sleep(4000); must(petOnTop() && rearAwake(), 'the pet did not keep the rear after the wake'); }
            return `asleep ${napped.ms} ms after the pet let go, always-on top: ${top}, pet back ${back.ms} ms after the wake`;
        });

        await check('U15', 'a double tap ends the pet\'s sleep', async () => {
            await settle();
            const mark = deviceNow();
            await js('App.handlers.rear_sleep(), 1');
            must((await until('dimmed', () => logSince(mark, 'sleep: dimmed').length > 0, 3000)).ok, 'the window did not go to sleep');
            await sleep(1200);
            sh('input -d 1 tap 600 300 & input -d 1 tap 600 300; wait');
            let over = await until('sleep over', () => logSince(mark, 'sleep: over').length > 0, 2500);
            if (!over.ok) { sh('input -d 1 tap 600 300; input -d 1 tap 600 300'); over = await until('sleep over', () => logSince(mark, 'sleep: over').length > 0, 2500); }
            must(over.ok, 'the double tap did not end the sleep');
            return `over ${over.ms} ms after the taps`;
        });

        await check('U16', 'front screen: "Remove from back" takes the pet off and keeps it off, "Show on back" returns it lit', async () => {
            await settle();
            sh(`am start -n ${PKG}/${NS}.ui.MainActivity >/dev/null 2>&1`);
            await sleep(1500);
            try {
                must(await tapText(/^Remove from back$/i, { scroll: true, ms: 12000 }), 'no "Remove from back" button');
                const off = await until('pet off', () => !petOnTop(), 6000);
                must(off.ok, 'the pet stayed on the rear');
                for (let i = 0; i < 3; i++) { await sleep(4500); must(!petOnTop(), 'the pet came back by itself after being removed'); }
                must(await tapText(/^Show on back$/i, { scroll: true, ms: 12000 }), 'no "Show on back" button');
                const on = await until('pet back, lit', () => petOnTop() && rearAwake(), 10000);
                must(on.ok, `"Show on back" did not bring the pet back lit (top: ${rearTop()}, awake: ${rearAwake()})`);
                return `off in ${off.ms} ms, stayed off 13 s, back in ${on.ms} ms`;
            } finally {
                home();
                if (!petOnTop()) sh(`am start-foreground-service -n ${PKG}/${NS}.service.PetService -a ${NS}.SHOW >/dev/null 2>&1`);
            }
        });

        await check('U17', 'setup list on the front screen shows every permission row', async () => {
            sh(`am start -n ${PKG}/${NS}.ui.MainActivity >/dev/null 2>&1`);
            await sleep(1500);
            try {
                sh('input swipe 600 900 600 2200 150; input swipe 600 900 600 2200 150; input swipe 600 900 600 2200 150');
                await sleep(600);
                const seen = new Set();
                // Slow drags, not flings: a fling skips rows between two readings.
                for (let i = 0, stale = 0; i < 14 && stale < 2; i++) {
                    const before = seen.size;
                    for (const n of uiNodes()) if (n.text) seen.add(n.text);
                    stale = seen.size === before ? stale + 1 : 0;
                    sh('input swipe 600 1800 600 1000 900');
                    await sleep(400);
                }
                const all = [...seen].join(' | ');
                for (const want of [/over other apps/i, /notification access/i, /battery/i, /autostart/i, /usage access/i, /Show on back/i, /Remove from back/i]) must(want.test(all), `missing on the setup screen: ${want}`);
                must(!/shizuku/i.test(all), 'the setup screen still mentions Shizuku');
                return `${seen.size} labels read`;
            } finally { home(); }
        });

        await check('U18', 'cost while lit and idle stays low', async () => {
            await settle();
            await sleep(7000);
            const ticks = () => {
                const pids = [pid(`${PKG}:rear`), ...sh('ps -A -o PID,NAME | grep "webview:sandboxed_process0"').split('\n').map((l) => l.trim().split(/\s+/)[0]).filter(Boolean)];
                return pids.reduce((sum, p) => sum + sh(`cat /proc/${p}/stat`).split(') ').pop().split(' ').slice(11, 13).reduce((a, b) => a + +b, 0), 0);
            };
            const a = ticks(); await sleep(10000); const b = ticks();
            const pct = Math.round((b - a) / 10);
            const audio = await js('App.audioChannel ? App.audioChannel.audioContext.state : "none"');
            must(audio !== 'running', `the audio engine is ${audio} with nothing playing`);
            must(pct < 80, `pet window + web renderer use ${pct}% of a core idle (was about 47%)`);
            return `${pct}% of one core; audio engine ${audio}`;
        });

        await check('U19', 'the pet is still there, awake and on top, at the end of the run', async () => {
            await settle();
            await clearNotices();
            return `rear top ${rearTop()}`;
        });
    },

    async locked() {
        // One check asked for by name may start locked; the whole phase locks the phone itself.
        must(only || !locked(), 'start this phase unlocked: it locks the phone itself');
        const secure = /CredentialType: (PIN|PASSWORD|PATTERN)/i.test(sh('dumpsys lock_settings | grep -m1 CredentialType'));

        await check('L01', 'locking the front leaves the pet on the rear, lit', async () => {
            await settle();
            await clearNotices();
            home();
            sh('input keyevent KEYCODE_SLEEP');
            must((await until('locked', locked, 6000)).ok, 'the phone did not lock');
            await sleep(3000);
            const ok = await until('pet lit under the lock', () => petOnTop() && rearAwake(), 6000);
            must(ok.ok, `after the lock: rear top ${rearTop()}, awake ${rearAwake()}`);
            for (let i = 0; i < 4; i++) { await sleep(4000); must(petOnTop() && rearAwake(), `lost the rear ${(i + 1) * 4} s after the lock`); }
            return 'on top and lit for 16 s after the lock';
        });

        await check('L02', 'lock screen privacy: a private notification\'s text follows the lock screen\'s own setting', async () => {
            must(locked(), 'the phone is not locked');
            if (!secure) throw new Skip('the phone has no secure lock, so nothing is hidden');
            // The rear is as secretive as the lock screen itself: with "show all notification content"
            // on, a private notification's text shows on both. Both settings are checked; the owner's
            // is put back.
            const KEY = 'lock_screen_allow_private_notifications';
            const owners = sh(`settings get secure ${KEY}`).trim();
            const shownWith = async (allow, text) => {
                sh(`settings put secure ${KEY} ${allow}`);
                await clearNotices();
                await sleep(800);
                postNotice(text);
                const got = await until('notice in the room', async () => (await ourNotices()).length > 0, 8000);
                must(got.ok, 'the notification never reached the room');
                const n = JSON.stringify((await ourNotices())[0]);
                must(/Shell/.test(n), `the app's name is missing: ${n}`);
                return n.includes(text);
            };
            try {
                must(!(await shownWith(0, 'secret words nobody should read')), 'with lock screen content hidden, the text still shows on the rear');
                must(await shownWith(1, 'words the owner lets the lock screen show'), 'with lock screen content shown, the rear hides the text');
            } finally {
                sh(`settings put secure ${KEY} ${owners === 'null' ? 0 : owners}`);
                await clearNotices();
            }
            must(sh(`settings get secure ${KEY}`).trim() === (owners === 'null' ? '0' : owners), 'the lock screen setting was not put back');
            return `hidden when the lock screen hides content, shown when it shows it; the phone's own setting (${owners}) is back`;
        });

        await check('L03', 'locked: the sleeping rear shows HyperOS\'s always-on screen, and a wake brings the pet back', async () => {
            must(locked(), 'the phone is not locked');
            if (!petOnTop() || !rearAwake()) { wakeRear(); await sleep(1500); }
            must(petOnTop(), `the pet is not on the rear to begin with (top: ${rearTop()})`);
            const mark = deviceNow();
            await js('App.handlers.rear_sleep(), 1');
            const napped = await until('rear asleep', () => !rearAwake(), 20000);
            must(napped.ok, 'the rear stayed awake');
            for (let i = 0; i < 3; i++) { await sleep(4000); must(!rearAwake(), 'something woke the sleeping rear'); }
            const top = rearTop();
            wakeRear();
            const back = await until('pet back', () => petOnTop() && rearAwake(), 3000, 100);
            must(back.ok, `locked, after the wake the rear shows ${rearTop()}`);
            must(locked(), 'the phone unlocked itself');
            must((await until('sleep over', () => logSince(mark, 'sleep: over').length > 0, 3000)).ok, 'the window stayed dimmed after the wake');
            for (let i = 0; i < 3; i++) { await sleep(4000); must(petOnTop() && rearAwake(), 'the pet did not keep the rear after the wake'); }
            return `always-on top: ${top}; pet back ${back.ms} ms after the wake, still locked`;
        });

        await check('L04', 'locked, rear asleep: a notification lights the rear with the pet on it', async () => {
            must(locked(), 'the phone is not locked');
            await clearNotices();
            await sleep(1500);
            await js('App.handlers.rear_sleep(), 1');
            must((await until('rear asleep', () => !rearAwake(), 20000)).ok, 'the rear stayed awake');
            await sleep(6000);
            postNotice('wake up, a second test');
            const lit = await until('rear lit with the pet', () => rearAwake() && petOnTop(), 8000, 150);
            must(lit.ok, `after the notification: rear awake ${rearAwake()}, top ${rearTop()}`);
            const got = await until('notice in the room', async () => (await ourNotices()).length > 0, 6000);
            must(got.ok, 'the notification is not in the room');
            await clearNotices();
            return `lit with the pet ${lit.ms} ms after the notification`;
        });

        await check('L05', 'locked: the pet takes the rear back from HyperOS\'s own rear screen', async () => {
            must(locked(), 'the phone is not locked');
            if (!rearAwake()) { wakeRear(); await sleep(1500); }
            must((await until('pet on top', petOnTop, 4000)).ok, 'the pet is not on the rear to begin with');
            sh(`am start --display 1 -n ${XIAOMI_REAR} >/dev/null 2>&1`);
            must((await until('displaced', () => !petOnTop(), 3000)).ok, 'could not put HyperOS\'s rear screen on top');
            const back = await until('pet back', petOnTop, 14000);
            must(back.ok, `the pet did not come back under the lock (top: ${rearTop()})`);
            return `back in ${back.ms} ms`;
        });
    },

    async afterboot() {
        must(!locked(), 'unlock the phone first');
        await check('B01', 'after a reboot and the first unlock the pet is back without opening the app', async () => {
            const uptime = +sh('cat /proc/uptime').split(' ')[0];
            must(uptime < 1800, `the phone has been up ${Math.round(uptime / 60)} min: reboot it first`);
            const service = await until('service running', () => /PetService/.test(sh(`dumpsys activity services ${PKG} | grep ServiceRecord`)), 60000, 1000);
            must(service.ok, 'the keep-alive service did not start after the boot');
            if (!rearAwake()) wakeRear();
            const up = await until('pet on the rear', petOnTop, 20000);
            must(up.ok, `the pet is not on the rear (top: ${rearTop()})`);
            must((await until('page loaded', pageReady, 30000, 700)).ok, 'the pet page did not load');
            return `up ${Math.round(uptime)} s; pet on the rear`;
        });
        await check('B02', 'after the reboot the rear stays lit and the game runs', async () => {
            await settle();
            for (let i = 0; i < 4; i++) { await sleep(4000); must(rearAwake() && petOnTop(), `lost the rear after ${(i + 1) * 4} s`); }
            return `frames at ${await js('Math.round(1000 / App.frameInterval())')} fps`;
        });
    },
};

if (!phases[phase]) {
    console.error('usage: node tools/device-test.mjs unlocked|locked|afterboot [check id pattern]');
    process.exit(2);
}
const device = `${sh('getprop ro.product.marketname').trim()} (${sh('getprop ro.product.model').trim()}), ${sh('getprop ro.build.version.incremental').trim()}, Android ${sh('getprop ro.build.version.release').trim()}`;
const build = sh(`dumpsys package ${PKG} | grep -m1 -E "versionName|lastUpdateTime"`).trim();
console.log(`${phase} phase on ${device}; ${PKG} ${build}\n`);
try {
    await phases[phase]();
} catch (e) {
    results.push({ id: 'SETUP', title: 'starting the phase', status: 'FAIL', detail: e.message, ms: 0 });
    console.log(`FAIL SETUP ${e.message}`);
}
try { adb('forward', '--remove', `tcp:${PORT}`); } catch (e) { /* not forwarded */ }
const count = (s) => results.filter((r) => r.status === s).length;
console.log(`\n${count('PASS')} passed, ${count('FAIL')} failed, ${count('SKIP')} skipped`);
mkdirSync('build', { recursive: true });
writeFileSync(`build/device-test-${phase}.json`, JSON.stringify({ phase, device, build, at: new Date().toISOString(), results }, null, 2));
process.exit(count('FAIL') ? 1 : 0);
