// Home-room screenshots (day/night, per background). Serve app/build/generated/tamaweb/assets on :8106.
const p = require('/private/tmp/b5pp/node_modules/puppeteer-core');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const OUT = process.argv[2] || '.superpowers/sdd/wide-game-phase-2/shots';
const ROOMS = (process.argv[3] || '02,03,07,08,04').split(',');
(async () => {
  const b = await p.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: 'new' });
  for (const [tag, hour] of [['day', 13], ['night', 23]]) for (const room of ROOMS) {
    const pg = await b.newPage();
    await pg.setViewport({ width: 976, height: 596, deviceScaleFactor: 1 });
    pg.on('pageerror', (e) => console.log('pageerror', e.message));
    await pg.evaluateOnNewDocument((hour) => {
      Date.prototype.getHours = function () { return hour; };
      window.AndroidPhone = { geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}', saveBackup() {}, loadBackup: () => '', openCamera() {}, openNotification() {}, dismissNotification() {} };
    }, hour);
    await pg.goto('http://localhost:8118/tamaweb/index.html', { waitUntil: 'networkidle2' });
    await sleep(3500);
    await pg.evaluate(() => { const b = [...document.querySelectorAll('button,.btn,div')].find((e) => e.textContent.trim().toLowerCase() === 'set' && e.children.length === 0); if (b) b.click(); });
    await sleep(2500);
    await pg.evaluate(() => { App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false; document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove())); try { App.toggleGameplayControls(true); } catch (e) {} });
    await pg.evaluate((room) => { PhoneWorld.onState({ wifiLevel: 2, cellLevel: 3, weather: 'clear', tempC: 21.4, unit: 'C', batteryPct: 87 }); App.scene.home.image = 'resources/img/background/house/' + room + '.png'; App.setScene(App.scene.home); }, room);
    await sleep(2500);
    await pg.evaluate(() => PhoneWorld.onState({ wifiLevel: 2, cellLevel: 3, weather: 'clear', tempC: 21.4, unit: 'C', batteryPct: 87, charging: true }));
    await sleep(800);
    await pg.screenshot({ path: `${OUT}/room-${room}-${tag}.png` });
    await pg.close();
  }
  await b.close();
})();
