// Puppeteer screenshot + layout audit for the wide game.
// Usage: serve app/build/generated/tamaweb/assets on :8099, then
//   NODE_PATH=/tmp/pp/node_modules node tools/widen/shots.js [outDir]
const p = require('puppeteer-core');
const path = require('path');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const OUT = (process.argv[2] || path.join(__dirname, '../../.superpowers/sdd/wide-game-phase-1/shots')) + '/task11-';
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

async function boot(b, hour) {
  const pg = await b.newPage();
  await pg.setViewport({ width: 976, height: 596, deviceScaleFactor: 1 });
  pg.errs = [];
  pg.on('pageerror', (e) => pg.errs.push(e.message));
  pg.on('console', (m) => { if (m.type() === 'error') pg.errs.push('console: ' + m.text()); });
  await pg.evaluateOnNewDocument((hour) => {
    if (hour != null) Date.prototype.getHours = function () { return hour; };
    window.camCalls = 0;
    window.AndroidPhone = { geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}', saveBackup() {}, loadBackup: () => '', openCamera() { window.camCalls++; }, openNotification() {}, dismissNotification() {} };
  }, hour);
  await pg.goto('http://localhost:8099/tamaweb/index.html', { waitUntil: 'networkidle2' });
  await sleep(3500);
  await pg.evaluate(() => { const b = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (b) b.click(); });
  await sleep(2500);
  await pg.evaluate(() => { App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false; document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove())); try { App.toggleGameplayControls(true); } catch (e) {} });
  await sleep(1000);
  return pg;
}
const shot = (pg, n) => pg.screenshot({ path: OUT + n + '.png' });
const closeAll = (pg) => pg.evaluate(() => { try { App.closeAllDisplays(); } catch (e) {} });

// Rects of visible interactive/overlay DOM, in device px.
const rects = (pg) => pg.evaluate(() => {
  const out = [];
  document.querySelectorAll('.screen-wrapper *, body > *').forEach((el) => {
    if (el.matches('canvas, script, style') || el.closest('.cloneables, #phone-layer, .notice-seal, .notice-slot, .camera-tap')) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return;
    for (let a = el.parentElement; a; a = a.parentElement) { const s = getComputedStyle(a); if (s.display === 'none' || s.visibility === 'hidden') return; }
    if (!el.matches('button, .list-item, .grid-item, .generic-btn, input, .popup, .prompt, .ui-food, .modal, dialog, [class*=menu] ')) return;
    const b = el.getBoundingClientRect();
    if (b.width < 2 || b.height < 2) return;
    out.push({ c: (el.className || el.tagName).toString().slice(0, 30), t: (el.textContent || '').trim().slice(0, 14), l: Math.round(b.left), r: Math.round(b.right) });
  });
  return out;
});
async function audit(pg, name) {
  await sleep(700);
  await shot(pg, name);
  const rs = await rects(pg);
  const bad = rs.filter((r) => r.l < 308 || r.r > 974);
  console.log(name, 'n=' + rs.length, 'minL=' + Math.min(...rs.map((r) => r.l)), 'maxR=' + Math.max(...rs.map((r) => r.r)), bad.length ? 'BAD ' + JSON.stringify(bad.slice(0, 5)) : 'ok');
}

(async () => {
  const b = await p.launch({ executablePath: CHROME, headless: 'new' });
  let pg = await boot(b, 13);
  await pg.evaluate(() => { App.setScene(App.scene.home); }); await sleep(1500);
  await shot(pg, 'home-day');

  // menus
  const menus = [
    ['menu-main', 'App.handlers.open_main_menu()'],
    ['menu-feed', 'App.handlers.open_feeding_menu()'],
    ['menu-foodlist', 'App.handlers.open_food_list({})'],
    ['menu-shop', 'App.handlers.open_item_list(true)'],
    ['menu-market', 'App.handlers.open_market_menu()'],
    ['menu-textprompt', 'App.handlers.show_set_username_dialog()'],
    ['menu-popup', 'App.displayPopup("Hello this is a popup with some text", 60000)'],
    ['menu-activities', 'App.handlers.open_activity_list()'],
    ['menu-settings', 'App.handlers.open_settings()'],
  ];
  for (const [n, code] of menus) {
    await closeAll(pg);
    try { await pg.evaluate(code); } catch (e) { console.log(n, 'threw', e.message); }
    await audit(pg, n);
  }
  await closeAll(pg);
  // uiFood
  await pg.evaluate(() => { App.uiFood.style.visibility = 'visible'; });
  await sleep(300);
  console.log('uiFood rect', JSON.stringify(await pg.evaluate(() => { const r = App.uiFood.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; })));
  await pg.evaluate(() => { App.uiFood.style.visibility = 'hidden'; });

  // furniture edit clamp
  await closeAll(pg);
  const fe = await pg.evaluate(async () => {
    const objs = App.activeFurnitureObjects || [];
    let g = objs[0];
    if (!g) {
      g = new Object2d({ img: 'resources/img/background/house/10_icon.png', x: 100, y: 40, z: 2, width: 12, height: 12 });
      g.def = {};
    }
    window.__g = g;
    App.editFurniture(g);
    return { n: objs.length, w: g.width || g.image?.width, x: g.x };
  });
  await sleep(500);
  const press = (id, n) => pg.evaluate((id, n) => { for (let i = 0; i < n; i++) document.querySelector('.control#' + id).click(); return window.__g.x; }, id, n);
  const xl = await press('left', 120);
  await shot(pg, 'furniture-left-edge');
  const xr = await press('right', 200);
  await shot(pg, 'furniture-right-edge');
  console.log('furniture', JSON.stringify(fe), 'leftX', xl, 'rightX', xr, 'right edge', xr + (fe.w || 0));
  await closeAll(pg); await pg.evaluate(() => { try { App.toggleGameplayControls(true); } catch (e) {} });

  // activities / visitors / minigames
  const scenes = [
    ['act-activities', () => Activities.goToActivities({ activities: App.definitions.outside_activities }), 4],
    ['act-park', () => Activities.goToPark(), 5],
    ['act-school', () => Activities.goToSchool(), 5],
    ['act-visitor', () => Activities.inviteGiveGift ? Activities.inviteGiveGift() : 0, 8],
    ['act-restaurant', () => Activities.goToRestaurant(), 5],
    ['mini-flags', () => Activities.flagsGame(), 3],
    ['mini-leaves', () => Activities.leavesGame(), 3],
    ['mini-foodknowledge', () => Activities.foodKnowledgeGame(), 3],
  ];
  for (const [n, fn, w] of scenes) {
    try { await pg.evaluate(fn); } catch (e) { console.log(n, 'threw', e.message); }
    await sleep(w * 1000);
    await shot(pg, n);
    const low = await pg.evaluate(() => (App.drawer.objects || []).filter((o) => o && o !== App.background && o.x < 51 && o.opacity !== 0 && o.hidden !== true && (o.width || 0) < 60 && o.constructor.name !== 'Object2d').map((o) => o.constructor.name + '@' + Math.round(o.x)).slice(0, 8));
    const pets = await pg.evaluate(() => (App.drawer.objects || []).filter((o) => o instanceof Pet).map((o) => Math.round(o.x)));
    console.log(n, 'bg', await pg.evaluate(() => App.background && App.background.imageSrc), 'petsX', JSON.stringify(pets), 'objs<51', JSON.stringify(low));
    await pg.evaluate(() => { try { App.closeAllDisplays(); App.toggleGameplayControls(true); App.setScene(App.scene.home); } catch (e) {} });
    await sleep(1500);
  }
  console.log('ERRORS main', JSON.stringify(pg.errs));
  await pg.close();

  // night on wide + fallback scenes
  for (const [n, img] of [['home-night', null], ['night-fallback-03', 'resources/img/background/house/03.png']]) {
    pg = await boot(b, 23);
    await pg.evaluate((img) => { if (img) App.scene.home.image = img; App.setScene(App.scene.home); App.applySky && App.applySky(); }, img);
    await sleep(2500);
    console.log(n, await pg.evaluate(() => App.background.imageSrc + ' w' + App.background.width + ' x' + App.background.x));
    await shot(pg, n);
    console.log('ERRORS', n, JSON.stringify(pg.errs));
    await pg.close();
  }

  // envelope, carousel, camera
  pg = await boot(b, 13);
  await pg.evaluate(() => App.setScene(App.scene.home)); await sleep(1500);
  const cam = await pg.evaluate(() => { const L = WorldModel.layoutFor(App.background.imageSrc); const r = App.drawer.canvas.getBoundingClientRect(); const k = r.width / App.drawer.canvas.width; return { x: r.left + (L.camera[0] + 9) * k, y: r.top + (L.camera[1] + 6.5) * k }; });
  await pg.mouse.click(cam.x, cam.y); await sleep(900);
  console.log('camCalls', await pg.evaluate(() => window.camCalls));
  await pg.evaluate(() => PhoneWorld.onNotice({ postedAt: Date.now(), key: 'k1', pkg: 'com.test.a', app: 'Messages', icon: '', title: 'Hi', text: 'Hello', lines: [] }));
  for (let t = 0; t < 30; t++) {
    await sleep(1000);
    const st = await pg.evaluate(() => ({ walking: PhoneWorld.noticeWorld.machine.isWalking(), px: Math.round(App.pet.x), slots: document.querySelectorAll('.notice-slot').length, seal: !!document.querySelector('.notice-seal') }));
    if (t % 3 === 0) console.log(t + 1, JSON.stringify(st));
    if (t === 2) await shot(pg, 'envelope-closed');
    if (t === 11) await shot(pg, 'envelope-walk-mid');
  }
  await shot(pg, 'carousel-after-walk');
  await pg.evaluate(() => PhoneWorld.onNotice({ postedAt: Date.now(), key: 'k2', pkg: 'com.test.b', app: 'Mail', icon: '', title: 'Yo', text: 'Open me', lines: [] }));
  await sleep(3000);
  const seal = await pg.evaluate(() => { const s = document.querySelector('.notice-seal'); const r = s && s.getBoundingClientRect(); return r && [r.left + r.width / 2, r.top + r.height / 2]; });
  if (seal) { await pg.mouse.move(seal[0], seal[1]); await sleep(200); await pg.mouse.down(); await sleep(250); await pg.mouse.up(); await sleep(1200); }
  console.log('letter open', await pg.evaluate(() => !!document.querySelector('.notice-card, .notice-letter')));
  await shot(pg, 'envelope-open');
  console.log('ERRORS notice', JSON.stringify(pg.errs));
  await b.close();
})();
