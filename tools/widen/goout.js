// Go-out browser + arcade list screenshots. Usage: NODE_PATH=... node tools/widen/goout.js <prefix> [hour]
const p = require('puppeteer-core');
const path = require('path');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const OUT = path.join(__dirname, '../../.superpowers/sdd/wide-game-phase-2/shots/');
const prefix = process.argv[2] || 'goout-before';
const hours = (process.argv[3] || '12,20').split(',').map(Number);
(async () => {
  const b = await p.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new' });
  for (const hour of hours) {
    const pg = await b.newPage();
    await pg.setViewport({ width: 976, height: 596, deviceScaleFactor: 1 });
    pg.on('pageerror', (e) => console.log('ERR', e.message));
    await pg.evaluateOnNewDocument((hour) => {
      Date.prototype.getHours = function () { return hour; };
      window.AndroidPhone = { geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}', saveBackup() {}, loadBackup: () => '', openCamera() {}, openNotification() {}, dismissNotification() {} };
    }, hour);
    await pg.goto('http://localhost:8111/tamaweb/index.html', { waitUntil: 'networkidle2' });
    await sleep(3500);
    await pg.evaluate(() => { const b = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (b) b.click(); });
    await sleep(2500);
    await pg.evaluate(() => { App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false; document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove())); try { App.toggleGameplayControls(true); } catch (e) {} });
    await sleep(800);
    await pg.evaluate(() => App.handlers.open_activity_list());
    await sleep(2500);
    const n = await pg.evaluate(() => App.definitions.outside_activities.length);
    for (let i = 0; i < n; i++) {
      await pg.screenshot({ path: `${OUT}${prefix}-h${hour}-${i}.png` });
      await pg.evaluate(() => document.querySelector('#right').click());
      await sleep(2800);
    }
    await pg.close();
  }
  await b.close();
})();
