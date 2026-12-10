// Phone-emulated audit: runs each game / activity / menu and reports every visible tappable DOM element
// that reaches under the camera lenses (device x < play-left), past the right edge, or into the
// untouchable bottom band. Device px = CSS px * PhoneWorld.pxRatio().
// Usage: serve app/build/generated/tamaweb/assets on :8113, then
//   NODE_PATH=/tmp/pp/node_modules node tools/widen/edge_audit.js TAG [uiScale] [filter,..]
const p = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TAG = process.argv[2] || 'audit';
const UI = Number(process.argv[3] || 1.5);
const FILTER = process.argv[4] ? process.argv[4].split(',') : null;
const OUT = path.join(__dirname, '../../.superpowers/sdd/wide-game-phase-2/edge');
fs.mkdirSync(OUT, { recursive: true });
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const A = (s) => `Activities.${s}`;
const H = (n, args = '') => `App.handlers.${n}(${args})`;
const CASES = [
  ['guessnum', A('guessTheNumberGame()')],
  ['island', A('islandCollectionGame()')],
  ['flags', A('flagsGame()')],
  ['dogwash', A('dogWashingGame()')],
  ['plantmatch', A('plantMatchingGame()')],
  ['bartiming', A('barTimingGame()')],
  ['falling', A('fallingStuffGame()')],
  ['mimic', A('opponentMimicGame()')],
  ['parkrng', A('parkRngGame()')],
  ['trick', A('trickOrTreatGame()')],
  ['leaves', A('leavesGame()')],
  ['foodknow', A('foodKnowledgeGame()')],
  ['imagepuzzle', A('imagePuzzleGame()')],
  ['expr', A('school_ExpressionGame()')],
  ['exprx', A('school_ExpressionGameX()')],
  ['exprx2', A('school_ExpressionGameX2()')],
  ['endurance', A('school_EnduranceGame()')],
  ['cardshuffle', A('school_CardShuffleGame()')],
  ['cooking', A('cookingGame({})')],
  ['fishing', A('goFishing()')],
  ['aquarium', A('goToAquarium()')],
  ['dig', A('digGardenTreasure()')],
  ['garden_inner', A('goToInnerGarden()')],
  ['garden_back', A('goToGarden()')],
  ['scratch', A('openScratchCard({})')],
  ['gift', A('openGenericGift({})')],
  ['postoffice', A('goToPostOffice()')],
  ['restaurant', A('goToRestaurant()')],
  ['ghost', A('ghost_befriendingGame()')],
  ['school', A('goToSchool()')],
  ['fortune', A('goToFortuneTeller()')],
  ['date', A('goOnDate()')],
  ['onlinehub', A('goToOnlineHub()')],
  ['stand', A('standWork()')],
  ['office', A('officeWork()')],
  ['teacher', A('teacherClassroomWork()')],
  ['bodybuilder', A('bodyBuilderWork()')],
  ['battle', A('battle()')],
  ['clinic', A('goToClinic()')],
  ['park', A('goToPark()')],
  ['arcade', A('goToArcade()')],
  ['market', A('goToMarket()')],
  ['mall', A('goToMall()')],
  ['walkway', A('goToWalkwayMall()')],
  ['underworld', A('goToUnderworldEntrance()')],
  ['devil', A('goToDevilTownGathering()')],
  ['rabbithole', A('goToCurrentRabbitHole()')],
  ['main', H('open_main_menu')],
  ['stats', H('open_stats_menu')],
  ['food', H('open_feeding_menu')],
  ['foodlist', H('open_food_list', '{}')],
  ['bath', H('open_bathroom_menu')],
  ['care', H('open_care_menu')],
  ['goout', H('open_activity_list')],
  ['items', H('open_stuff_menu')],
  ['itemlist', H('open_item_list', 'false')],
  ['phone', H('open_phone')],
  ['settings', H('open_settings')],
  ['gamelist', H('open_game_list')],
  ['furniture', H('open_furniture_list')],
  ['rooms', H('open_room_background_list')],
  ['accessories', H('open_accessory_list')],
  ['achievements', H('open_achievements_list')],
  ['collections', H('open_collections')],
  ['profile', H('open_profile')],
  ['marketmenu', H('open_market_menu')],
  ['sell', H('open_sell_list')],
  ['mallmenu', H('open_mall_activity_list')],
  ['schoolmenu', H('open_school_activity_list')],
  ['works', H('open_works_list')],
  ['traits', H('open_traits')],
  ['popup', `App.displayPopup('You found a lovely item in the park today and it is yours now', 60000)`],
  ['confirm', `App.displayConfirm('Are you sure you want to do this?', [{name:'yes',onclick:()=>{}},{name:'back',onclick:()=>{}}])`],
  ['prompt', `App.displayPrompt('Name your pet:', [{name:'ok',onclick:()=>{}},{name:'cancel',class:'back-btn',onclick:()=>{}}], 'Tama')`],
  ['slider', `App.displaySlider([{name:'<b>Apple</b><br>Tasty fruit',onclick:()=>{}},{name:'<b>Pear</b>',onclick:()=>{}}], 0, {accept:'Buy'})`],
  ['letter', `App.handlers.show_letter({headline:'Dear friend',text:'Hello there, how are you doing today? I wrote you a long letter.',sender:'Mom',onClose(){}})`],
  ['newspaper', `App.handlers.show_newspaper('Big News','Something happened in town today.')`],
];

const SCAN = () => {
  const k = PhoneWorld.pxRatio();
  const g = PhoneWorld.geometry;
  const canvas = App.drawer.canvas.getBoundingClientRect();
  const playLeft = (canvas.left + 51 * (canvas.width / 162)) * k;
  const right = g.widthPx;
  const bottom = g.heightPx - g.bottomBlockedPx;
  const SEL = 'button, input, select, textarea, a, [onclick], [choice], .generic-btn, .grid-item, .clickable, .list-item, .back-btn, .slider-arrow';
  const bad = [];
  const wrap = document.querySelector('.screen-wrapper');
  for (const e of wrap.querySelectorAll('*')) {
    if (e.tagName === 'CANVAS') continue;
    const cs = getComputedStyle(e);
    const tappable = e.matches(SEL) || cs.cursor === 'pointer' || typeof e.onclick === 'function';
    if (!tappable) continue;
    if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) === 0 || cs.pointerEvents === 'none') continue;
    const r = e.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) continue;
    let anc = e.parentElement, hidden = false;
    while (anc && anc !== wrap) { const a = getComputedStyle(anc); if (a.display === 'none' || a.visibility === 'hidden' || Number(a.opacity) === 0) { hidden = true; break; } anc = anc.parentElement; }
    if (hidden) continue;
    // Scrolled-out items of a scroll list are not on screen; clip by the nearest scrolling ancestor.
    let clip = { left: -1e9, right: 1e9, top: -1e9, bottom: 1e9 };
    anc = e.parentElement;
    while (anc && anc !== document.body) {
      const a = getComputedStyle(anc);
      // A zero-size wrapper (UI.empty around an absolute child) clips nothing that matters: skip it.
      const ar0 = anc.getBoundingClientRect();
      if (ar0.width > 0 && ar0.height > 0 && /(auto|scroll|hidden)/.test(a.overflowY + a.overflowX)) { const ar = ar0; clip = { left: Math.max(clip.left, ar.left), right: Math.min(clip.right, ar.right), top: Math.max(clip.top, ar.top), bottom: Math.min(clip.bottom, ar.bottom) }; }
      anc = anc.parentElement;
    }
    const L = Math.max(r.left, clip.left) * k, R = Math.min(r.right, clip.right) * k, T = Math.max(r.top, clip.top) * k, B = Math.min(r.bottom, clip.bottom) * k;
    if (R - L < 4 || B - T < 4) continue;
    const why = [];
    if (L < playLeft - 1) why.push('lens ' + Math.round(L));
    if (R > right + 1) why.push('right ' + Math.round(R));
    if (T >= bottom) why.push('bottom-band ' + Math.round(T));
    // Rounded corner / bevel: flag a control when over a quarter of it lies in the top-right corner square.
    const inset = PhoneWorld.cornerInset(g);
    const cw = Math.max(0, R - Math.max(L, right - inset)), ch = Math.max(0, Math.min(B, inset) - T);
    if (cw * ch > 0.25 * (R - L) * (B - T)) why.push('corner ' + Math.round(R) + ',' + Math.round(T));
    // A lone icon control smaller than a fingertip; not icons inside a bigger tappable, and not text rows.
    let inTappable = false;
    for (let a2 = e.parentElement; a2 && a2 !== wrap; a2 = a2.parentElement) {
      if (a2.matches(SEL) || typeof a2.onclick === 'function') { inTappable = true; break; }
    }
    if (!inTappable && (R - L < 44 || B - T < 44) && !(e.textContent || '').trim()) why.push('small ' + Math.round(R - L) + 'x' + Math.round(B - T));
    if (!why.length) continue;
    const label = (e.textContent || e.className || e.tagName).toString().trim().replace(/\s+/g, ' ').slice(0, 24);
    bad.push(`${e.tagName.toLowerCase()}.${String(e.className).split(' ')[0]} "${label}" [${why.join(', ')}]`);
  }
  return { playLeft: Math.round(playLeft), bad };
};

(async () => {
  const b = await p.launch({ executablePath: CHROME, headless: 'new' });
  const results = {};
  const runOne = async ([name, code]) => {
    const pg = await b.newPage();
    await pg.setViewport({ width: 347, height: 212, deviceScaleFactor: 976 / 347, isMobile: true, hasTouch: true });
    const errs = [];
    pg.on('pageerror', (e) => errs.push(e.message));
    await pg.evaluateOnNewDocument((ui) => {
      window.AndroidPhone = { geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}', uiScale: () => ui, saveBackup() {}, loadBackup: () => '', openCamera() {}, openNotification() {}, dismissNotification() {}, ringerSilent: () => false, requestText() {}, cancelText() {} };
    }, UI);
    await pg.goto('http://localhost:8113/tamaweb/index.html', { waitUntil: 'networkidle2' });
    await sleep(3000);
    await pg.evaluate(() => { const x = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (x) x.click(); });
    await sleep(2000);
    await pg.evaluate(() => {
      App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false;
      try { App.petDefinition.lifeStage = 2; } catch (e) {}
      App.settings.playSound = false;
      document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove()));
      try { App.toggleGameplayControls(true); } catch (e) {}
    });
    await sleep(500);
    pg.evaluate(`(async()=>{ ${code} })()`).catch((e) => errs.push('eval: ' + String(e).slice(0, 80)));
    const seen = new Map();
    let playLeft = 0;
    for (let i = 0; i < 8; i++) {
      await sleep(900);
      try {
        const s = await pg.evaluate(SCAN);
        playLeft = s.playLeft;
        s.bad.forEach((x) => seen.set(x, (seen.get(x) || 0) + 1));
        if (i === 1 || (s.bad.length && !fs.existsSync(`${OUT}/${TAG}-${name}.png`))) await pg.screenshot({ path: `${OUT}/${TAG}-${name}.png` });
      } catch (e) { errs.push('scan: ' + String(e).slice(0, 80)); }
    }
    results[name] = { bad: [...seen.keys()], errs: errs.slice(0, 2) };
    console.log((seen.size ? 'BAD ' : 'ok  ') + name.padEnd(14), seen.size ? [...seen.keys()].slice(0, 6).join(' | ') : '', errs.length ? ' ERR ' + errs[0].slice(0, 70) : '', 'playLeft', playLeft);
    await pg.close();
  };
  const queue = CASES.filter(([n]) => !FILTER || FILTER.includes(n));
  const workers = Array.from({ length: 4 }, async () => { while (queue.length) await runOne(queue.shift()); });
  await Promise.all(workers);
  fs.writeFileSync(`${OUT}/${TAG}.json`, JSON.stringify(results, null, 1));
  await b.close();
})().catch((e) => { console.log('ERR', e.message); process.exit(1); });
