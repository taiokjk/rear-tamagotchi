// Screenshots every Tamaweb menu/display on the rear layout.
// Usage: serve app/build/generated/tamaweb/assets on :8112, then
//   NODE_PATH=/tmp/pp/node_modules node tools/widen/menu_shots.js before|after [theme] [filter]
const p = require('puppeteer-core');
const path = require('path');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TAG = process.argv[2] || 'after';
const THEME = process.argv[3] || '';
const FILTER = process.argv[4] || '';
const OUT = path.join(__dirname, '../../.superpowers/sdd/wide-game-phase-2/shots/menus-' + TAG + '-' + (THEME ? THEME + '-' : ''));
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const H = (n, args = '') => `App.handlers.${n}(${args})`;
const CASES = {
  main: 'App.handlers.open_main_menu()',
  stats: H('open_stats_menu'),
  stats_old: H('open_stats'),
  food: H('open_feeding_menu'),
  foodlist: H('open_food_list', '{}'),
  foodbuy: H('open_food_list', '{buyMode:true}'),
  seeds: H('open_seed_list', 'true'),
  bath: H('open_bathroom_menu'),
  care: H('open_care_menu'),
  goout: H('open_activity_list'),
  items: H('open_stuff_menu'),
  itemlist: H('open_item_list', 'false'),
  itembuy: H('open_item_list', 'true'),
  ingredients: H('open_ingredient_list'),
  craft: H('open_craftables_list'),
  phone: H('open_phone'),
  social: H('open_social_media'),
  settings: H('open_settings'),
  credits: H('open_credits'),
  friends: H('open_friends_list'),
  gamelist: H('open_game_list'),
  furniture: H('open_furniture_list'),
  activefurn: H('open_active_furniture_list'),
  rooms: H('open_room_background_list'),
  patterns: H('open_background_pattern_list'),
  overlays: H('open_decoration_overlay_list'),
  accessories: H('open_accessory_list'),
  achievements: H('open_achievements_list'),
  collections: H('open_collections'),
  profile: H('open_profile'),
  market: H('open_market_menu'),
  sell: H('open_sell_list'),
  fishsell: H('open_fish_sell_list'),
  mall: H('open_mall_activity_list'),
  school: H('open_school_activity_list'),
  works: H('open_works_list'),
  fortune: H('open_fortune_teller'),
  underworld: H('open_underworld_menu'),
  rabbit: H('open_rabbitholes_list'),
  traits: H('open_traits'),
  buffs: H('open_active_buffs'),
  popup: `App.displayPopup('You found a lovely item in the park today and it is yours now', 60000)`,
  confirm: `App.displayConfirm('Are you sure you want to do this?', [{name:'yes',onclick:()=>{}},{name:'back',onclick:()=>{}}])`,
  prompt: `App.displayPrompt('Name your pet:', [{name:'ok',onclick:()=>{}},{name:'cancel',class:'back-btn',onclick:()=>{}}], 'Tama')`,
  slider: `App.displaySlider([{name:'<b>Apple</b><br>Tasty fruit',onclick:()=>{}},{name:'<b>Pear</b>',onclick:()=>{}},{name:'<b>Plum</b>',onclick:()=>{}}], 0, {accept:'Buy'})`,
  list: `App.displayList([{name:'One',onclick:()=>{}},{name:'Two',onclick:()=>{}},{name:'Three',onclick:()=>{}}], ()=>{}, 'Back')`,
  letter: `App.handlers.show_letter({headline:'Dear friend',text:'Hello there, how are you doing today? I wrote you a long letter.',sender:'Mom',onClose(){}})`,
  newspaper: `App.handlers.show_newspaper('Big News','Something happened in town today.')`,
};

(async () => {
  const b = await p.launch({ executablePath: CHROME, headless: 'new' });
  const pg = await b.newPage();
  await pg.setViewport({ width: 976, height: 596, deviceScaleFactor: 1 });
  const errs = [];
  pg.on('pageerror', (e) => errs.push(e.message));
  await pg.evaluateOnNewDocument(() => {
    window.AndroidPhone = { geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}', saveBackup() {}, loadBackup: () => '', openCamera() {}, openNotification() {}, dismissNotification() {} };
  });
  await pg.goto('http://localhost:8112/tamaweb/index.html', { waitUntil: 'networkidle2' });
  await sleep(3500);
  await pg.evaluate(() => { const b = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (b) b.click(); });
  await sleep(2500);
  await pg.evaluate((theme) => {
    App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false;
    document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove()));
    try { App.toggleGameplayControls(true); } catch (e) {}
    App.settings.playSound = false;
    if (theme) { document.body.className = 'theme-' + theme; }
    App.pet.stats.current_food && 0;
    try { App.pet.inventory.item = App.pet.inventory.item || {}; } catch (e) {}
  }, THEME);
  await sleep(800);
  for (const [name, code] of Object.entries(CASES)) {
    if (FILTER && !FILTER.split(',').includes(name)) continue;
    errs.length = 0;
    try { await pg.evaluate(`(async()=>{try{App.closeAllDisplays();}catch(e){}; await (${'async()=>{'+code+'}'})();})()`); } catch (e) { console.log(name, 'EVAL ERR', e.message.slice(0, 80)); }
    await sleep(500);
    const info = await pg.evaluate(() => {
      const ds = [...document.querySelectorAll('.screen-wrapper > :not(canvas)')].filter((e) => getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 20 && !e.matches('.full-device-overlay, .save-indicator'));
      return ds.map((e) => { const r = e.getBoundingClientRect(); return `${e.className.toString().slice(0, 40)}@${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.width)}x${Math.round(r.height)}`; });
    });
    console.log(name, JSON.stringify(info), errs.length ? 'ERR ' + errs[0].slice(0, 80) : '');
    await pg.screenshot({ path: OUT + name + '.png' });
  }
  await b.close();
})();
