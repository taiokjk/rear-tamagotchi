// Walks the game in Vietnamese in headless Chrome and reports what stayed English.
// Usage: ./gradlew :app:syncTamaweb, serve app/build/generated/tamaweb/assets on :8099, then
//   NODE_PATH=/tmp/pp/node_modules node tools/i18n-shots.js [outDir] [--deep]
// It opens every menu handler (App.handlers.open_*), and with --deep presses each button of each
// menu once, taking a screenshot of each and collecting PhoneWorld.i18n.misses(). Last, it loads
// the page in English and checks that nothing of the translator is there.
const p = require('puppeteer-core');
const fs = require('fs');
const path = require('path');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const args = process.argv.slice(2);
const DEEP = args.includes('--deep');
const OUT = args.find((a) => !a.startsWith('--')) || '/tmp/i18n-shots';
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const URL = 'http://localhost:8099/tamaweb/index.html';
// Buttons the walk must not press: they wipe the save, leave the page or start long scenes.
const UNSAFE = /reset|delete|xóa|đặt lại|wipe|clear|logout|export|import|tải|download|screenshot|chụp/i;

async function boot(b, lang) {
  const pg = await b.newPage();
  await pg.setViewport({ width: 976, height: 596, deviceScaleFactor: 1 });
  pg.errs = [];
  pg.fonts = [];
  pg.on('pageerror', (e) => pg.errs.push(e.message));
  pg.on('request', (r) => { if (/PixelVi|i18n\/vi-/.test(r.url())) pg.fonts.push(r.url().split('/').pop()); });
  await pg.evaluateOnNewDocument((lang) => {
    window.AndroidPhone = {
      geometry: () => '{"widthPx":976,"heightPx":596,"cutoutPx":300,"cornerPx":0,"bottomBlockedPx":93}',
      saveBackup() {}, loadBackup: () => '', openCamera() {}, openNotification() {}, dismissNotification() {},
      language: () => lang, requestText() {}, cancelText() {},
    };
  }, lang);
  await pg.goto(URL, { waitUntil: 'networkidle2' });
  await sleep(3500);
  // First run: the egg's name prompt.
  await pg.evaluate(() => { const b = [...document.querySelectorAll('.screen-wrapper button')].find((e) => !e.classList.contains('back-btn') && e.closest('.prompt')); if (b) b.click(); });
  await sleep(2500);
  await pg.evaluate(() => {
    App.pet.stats.is_egg = false; App.pet.stats.is_sleeping = false; App.pet.stats.gold = 99999;
    document.querySelectorAll('.screen-wrapper .display').forEach((d) => (d.close ? d.close() : d.remove()));
    try { App.toggleGameplayControls(true); } catch (e) {}
  });
  await sleep(800);
  return pg;
}

const closeAll = (pg) => pg.evaluate(() => { try { App.closeAllDisplays(); } catch (e) {} document.querySelectorAll('.screen-wrapper .display').forEach((d) => { try { d.close ? d.close() : d.remove(); } catch (e) {} }); });

// English left on screen: text nodes with a run of ASCII letters and no Vietnamese letter.
const leftovers = (pg) => pg.evaluate(() => {
  const out = [];
  const walker = document.createTreeWalker(document.querySelector('.screen-wrapper'), NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const s = n.nodeValue.replace(/\s+/g, ' ').trim();
    const el = n.parentElement;
    if (!s || !el || el.closest('.cloneables, script, style, .dialog_text') || !el.offsetParent) continue;
    if (/[A-Za-z]{3}/.test(s) && !/[ăâđêôơưĂÂĐÊÔƠƯ\u1ea0-\u1ef9áàãéèíìóòõúùý]/i.test(s)) out.push(s.slice(0, 80));
  }
  return [...new Set(out)];
});

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await p.launch({ executablePath: CHROME, headless: 'new' });
  let pg = await boot(b, 'vi');
  const ready = await pg.evaluate(() => PhoneWorld.i18n.ready.then(() => ({ active: PhoneWorld.i18n.active, lang: PhoneWorld.lang, htmlLang: document.documentElement.lang })));
  console.log('vi boot', JSON.stringify(ready), 'requests', pg.fonts.length);

  const handlers = await pg.evaluate(() => Object.keys(App.handlers).filter((k) => /^open_/.test(k) && App.handlers[k].length === 0));
  const report = {};
  let n = 0;
  const note = async (name) => {
    await sleep(450);
    const left = await leftovers(pg);
    if (left.length) report[name] = left;
    await pg.screenshot({ path: path.join(OUT, String(++n).padStart(3, '0') + '-' + name.replace(/[^\w-]+/g, '_').slice(0, 60) + '.png') });
  };
  await note('home');
  for (const h of handlers) {
    await closeAll(pg);
    const ok = await pg.evaluate((h) => { try { App.handlers[h](); return true; } catch (e) { return String(e); } }, h);
    if (ok !== true) { console.log('  handler threw', h, ok); continue; }
    await note(h);
    if (!DEEP) continue;
    const count = await pg.evaluate(() => { const d = App.getCurrentDisplay(); return d ? d.querySelectorAll('button').length : 0; });
    for (let i = 0; i < Math.min(count, 30); i++) {
      await closeAll(pg);
      const label = await pg.evaluate((h, i) => {
        try { App.handlers[h](); } catch (e) { return null; }
        const d = App.getCurrentDisplay();
        const btn = d && d.querySelectorAll('button')[i];
        if (!btn || btn.disabled || btn.classList.contains('back-btn')) return null;
        return (btn.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40) || '#' + i;
      }, h, i);
      if (!label || UNSAFE.test(label)) continue;
      await pg.evaluate((i) => { const d = App.getCurrentDisplay(); const btn = d && d.querySelectorAll('button')[i]; if (btn) btn.click(); }, i);
      await note(h + '--' + label);
      if (pg.errs.length > 40 || !(await pg.evaluate(() => typeof App !== 'undefined' && !!App.pet).catch(() => false))) {
        await pg.close();
        pg = await boot(b, 'vi');
      }
    }
  }
  const misses = await pg.evaluate(() => PhoneWorld.i18n.misses());
  fs.writeFileSync(path.join(OUT, 'report.json'), JSON.stringify({ leftovers: report, misses, errors: pg.errs.slice(0, 30) }, null, 1));
  console.log('screens', n, 'with English left', Object.keys(report).length, 'misses', misses.length, 'page errors', pg.errs.length);

  const en = await boot(b, 'en');
  const state = await en.evaluate(() => ({
    active: PhoneWorld.i18n.active, lang: PhoneWorld.lang, htmlLang: document.documentElement.lang,
    bubbleWrapped: !/function \(content, icon/.test(String(App.displayMessageBubble)),
    back: PhoneWorld.t('Back'),
  }));
  console.log('en boot', JSON.stringify(state), 'vi requests', en.fonts.length, state.active || en.fonts.length || state.bubbleWrapped ? 'BAD' : 'ok');
  await en.screenshot({ path: path.join(OUT, 'en-home.png') });
  await b.close();
})();
