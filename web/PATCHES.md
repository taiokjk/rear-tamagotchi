# Tamaweb patches

`Tamaweb/` is vendored into this repo as a normal folder and is edited directly (it is our internal source; upstream updates are not tracked). `app/build.gradle.kts` task `syncTamaweb` copies it to
`build/generated/tamaweb/assets/tamaweb/` and rewrites `index.html` with `TamawebIndexPatch`
(`buildSrc/`), then copies `web/phone/` to `assets/phone/`.

## Excluded from the copy
`blog/`, `creator/`, `growth-chart/`, `scripts/`, `.github/`, `.vscode/`, `.git*`, `*.pdn`,
`service-worker.js`, `manifest.webmanifest`, `googlef*.html`, `android-icon-*`, `apple-icon*`,
`ms-icon-*`, `favicon*`, `maskable_icon_*`, `splash-*`, `browserconfig.xml`.
`LICENSE` and `TERMS_OF_USE.md` are kept.

## index.html rewrites
- Removed: Google tag, Sentry and RudderStack blocks; manifest and icon `<link>`s.
- Injected: `../phone/boot.js` (analytics stubs) before the first `resources/` script;
  `../phone/rear.css` after `styles.css`; each of `PHONE_SCRIPTS` (in order, `phone-world.js` last)
  after `src/Main.js`.
- Every anchor must be found, otherwise the build fails (`IllegalStateException`), so a Tamaweb
  update that moves them cannot silently ship trackers.

## Telemetry and network
- `boot.js` wraps `window.fetch`: only same-origin and `REAR_FETCH_ALLOWLIST`
  (`https://script.google.com`, Tamaweb's `App.apiService` online pet features) pass; anything else
  is a rejected promise. Task 5's WebView mirrors this list.
- `boot.js` sets `navigator.serviceWorker` to `undefined`, so `handleServiceWorker` returns early.
- `no-telemetry.js` (first of `PHONE_SCRIPTS`) no-ops `App.sendAnalytics`, `App.sendErrorLog`,
  `App.sendFeedback`.
- A buildSrc test fails if the patched `index.html` has any http(s) URL in `src`/`href`.

## Save backup (Task 7)
- `boot.js` restores the pet from `AndroidPhone.loadBackup()` whenever `localStorage.pet` is missing (every page load, not only the first), then reloads once. A `reset` marker is never restored.
- `backup.js` (after `geometry.js`) saves every 5 min and when hidden; it wraps `Storage.removeItem('pet')`/`clear()` to leave a reset marker so a deliberate reset sticks.

## Notifications (Task 11)
- `notice-machine.js` (pure state machine) and `notice-world.js` (envelope, walk, ring, letter) are injected after `notices.js`, before `phone-world.js`. Notice text is rendered only via textContent.

## Rear sleep
- `App.handlers.rear_sleep` is Settings > sleep (`AndroidPhone.sleep()`: dimmed, taps off until a double tap). It also runs when the pet is put to sleep (`App.handlers.sleep`, only if the pet actually falls asleep) and when the player starts a wait-or-end activity (job/outing, vacation, parents' house), not when a reload resumes one.
- Those screens mark their tap handler with `App.handlers.inactivity_controls`; `is_inactivity_screen()` reads the mark. On them only, `sleep-tap.js` (before `phone-world.js`) turns a double tap into `rear_sleep`, swallowing the second tap.

## Frame rate
- `App.targetFps` is 30 (upstream 60). `App.onFrameUpdate` asks `App.frameInterval()` for the gap between frames; `idle-fps.js` sets it to 30 fps while a pointer is down and for 5 s after the last input, 12 fps otherwise (12, not 10, so a frame's deltaTime stays under the game's 100 ms clamp).
- Mini games are exempt: `idle-fps.js` wraps every `Activities` method named `*Game` (`*GameX`, `*GameX2`) plus `goFishing`, and holds 30 fps from that call until the controls are handed back (`App.toggleGameplayControls(true)`) or the place browser opens (`Activities.goToActivities`, where fishing ends). A game nobody touches for 2 min drops to 12 fps until the next touch, so one left open does not keep the phone warm. A new upstream mini game with another name needs adding to `isGameEntry`.
- `App.onFrameUpdate` no longer requests an animation frame on every vsync: it sleeps on a timer until the next frame is due, then requests one. In the WebView every request ran the frame pipeline in the page and the app, 120 times a second.
- `AudioChannel` (`Main.js`) suspends its `AudioContext` 2 s after the last sound ends and resumes it in `play()`; a running context cost about 10% of a core even with sound off.
- The `gamepadconnected` listener is not registered when `window.AndroidPhone` exists (it started a polling thread).
- Taps: the games read `App.mouse.isDown` once per drawn frame, and upstream cleared it on release, so at these frame gaps (33 ms, 83-100 ms idle) a quick tap was often never seen. `Tamaweb/src/TapLatch.js` keeps a press down until `App.onFrameUpdate` has finished one drawn frame (`App.tapLatch.endFrame()`); a press also calls `App.wakeFrame()`, which ends the idle sleep so the next frame comes at the active rate. The synthetic mouse events that follow a touch are ignored for 1 s, or the latch would count them as a second tap.
- Measured on the phone 2026-12-16, pet window + web renderer, % of one core: 60 fps upstream loop about 157; 30 fps 114; now 47 idle, 95 while touched.

## Widened engine (wide game, phase 1)
- Canvas is 162x96 art px (972x576 device px at scale 6, device x 2..974, y 10..586). Art x 0..50 is the scenery strip by the lenses (no pet, NPC, item or tap target); the play area is art x 51..161.
- `Tamaweb/src/PlayArea.js` (`{X: 51, width: 111}`, UMD) is the single source of truth. `'NN%'` x-positions, pet/animal wander, spawn, NPC move-in/out, egg and grime resolve against it (`Drawer` flag `usePlayArea`).
- Scene backgrounds that are 162 wide draw at x 0. 96-wide art draws at x 51 and `web/phone/backdrop.js` extends the edges (fallback). Scrolling and non-square backgrounds are unchanged. Fixed-layout activities and minigames stay 96 wide, centred in the play area (`PlayArea.x + 7`); post canvas stays 96.
- Menus, lists, sliders, prompts and the notice letter are confined to the play area by `rear.css` (`--rear-play-left`, `--rear-play-width`).
- Furniture saved before the widening is shifted +51 once (own storage flag `furnitureWide`); edit mode clamps x to the play area.
- The phone layer (calendar, clock, weather, thermometer, camera, router, radio, envelope) is placed in room art coordinates by `world-model.js`; `#phone-side` is gone.
- The light switch (`switch` in `world-model.js`, tapped like the camera) toggles `#room-dark`, a multiply layer over the whole rear display; the choice is kept in `localStorage.rearLightOff`.
- Settings > gameplay settings > "Need decay" is a 0..1 slider (`App.settings.depletionRate`, read through `App.getDepletionScale()`). `Pet.statsManager` multiplies every positive gauge loss by it, online and offline; refills (sleeping, daycare, vacation) are untouched.
- Removed upstream promotion: the "New update is available" banner, the Itch rating dialog and the Discord notice in `App.handleInGameEvents`, and the settings entries "send feedback", "rate us!", "see changelog" and "join discord" (with `show_rating_dialog`).
- Home `02` and `furnishable/02` are painted wide with `tools/widen/`; `tools/widen/shots.js` is the Puppeteer screenshot and layout audit.
- Phone room objects (`web/phone/world-model.js`): every home has its own layout (wall items on free wall, router/radio on the room's shelves or furniture, extra themed wall shelves where needed; furnishable rooms get a shelf under each) and a colour skin (`skinFor`) that recolours the sprites to that home's palette (line-art room `10` goes black and white).
- The Hospital interior (`house/clinic_01.png`) is drawn wide by hand with `tools/remake/clinic_01/`. Its wall clock shows the phone's time: `room.js` lays an 8x8 face with hour and minute hands (`WorldModel.wallClockHands`) over the painted one at art x 95, y 15 while the scene is `hospitalInterior`.
- `Activities.task_winMoney` returns to the scene it started in when it does not reopen the arcade's game list (upstream went home, so the mall's lucky ticket ended on the home background under the mall menu).

## Vietnamese (display-layer translation)
- No Tamaweb source string is changed: the English texts are also the game's data keys and are in every save. `web/phone/i18n.js` translates text as it is displayed, and only when the app's language is Vietnamese (`AndroidPhone.language()`, or `?lang=vi` in the desktop harness). In English it sets `PhoneWorld.lang`/`PhoneWorld.t` and stops: no observer, hook, dictionary or font is loaded.
- Dictionaries are `web/phone/i18n/vi-*.js`, keyed by the English as the page shows it; `vi-glossary.md` has the vocabulary and the rules for writing keys (sentences end at `<br>` and block elements, inline elements are `{0}` slots, `{name}` is kept, `{t:word}` is looked up, `{n}` is a number). A text with no entry stays English.
- What is hooked at run time, Vietnamese only: one `MutationObserver` on `document.body` (text, `placeholder`, `title`); `App.displayMessageBubble` and `Activities.enterDialog` (their text is translated before the game splits or types it letter by letter; `.dialog_text` is skipped by the observer); `CanvasRenderingContext2D.prototype.fillText`; `alert`/`confirm`/`prompt`; `moment` gets a `vi` locale; `wordBank` (the pet's chatter) and `STORIES.a0` with `StoryGenerator`'s starting and forbidden end words (the letter writer) are replaced with Vietnamese ones from `vi-core.js`.
- Not translated: what the player typed (the pet's, friends' and animals' names and the username are never looked up), online pets and posts, notification contents, random pet names, lettering inside images.
- `App.js` picks the back click sound by a button's text being `back`; it now also accepts `data-i18n-source="back"`, which `i18n.js` sets on a button whose English text was `back` (the one edit to Tamaweb's source for this).
- Font: `web/phone/PixelVi.ttf` holds the 102 Vietnamese letters `PixelColeco` lacks, drawn on its pixel grid from its own base letters by `web/tools/make-vi-font.py`. In Vietnamese it joins the `Pixel` family through a `unicode-range` face, and both faces get an ascent of 12 px rows (117.2%) so a tone over a circumflex fits; English keeps the stock face and metrics.
- The wall calendar reads `TH1`..`TH9`, `T10`..`T12` and `CN`, `T2`..`T7` in Vietnamese (`WorldModel.calendarText(date, lang)`).
- Tools: `node web/tools/i18n-coverage.js` lists game text with no dictionary entry (allowlists of non-display strings: `web/tools/i18n-not-display*.txt`); `tools/i18n-shots.js` walks the menus in Vietnamese in headless Chrome and reports English left on screen.
