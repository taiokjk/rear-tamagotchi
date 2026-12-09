# Rear Tamagotchi device fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the four problems from the first device install: the camera tap, missing app logos, no keyboard for names, and black around the game.

**Architecture:** Page-side fixes are new or changed scripts in `web/phone/` injected by `buildSrc`'s `TamawebIndexPatch` (Tamaweb stays unmodified). App-side fixes are in `lamginx.reartama` (`service/` main process, `rear/` `:rear` process, Shizuku user service for privileged starts).

**Tech Stack:** Kotlin (Android, minSdk 34), JavaScript in a WebView, Node's built-in test runner for `web/test`, JUnit for `app` and `buildSrc`.

**Spec:** `docs/superpowers/specs/2026-12-09-rear-tamagotchi-device-fixes-design.md`

## Global Constraints

- Tamaweb submodule unmodified; page code only in `web/phone/`, listed in `TamawebIndexPatch.PHONE_SCRIPTS` (and its test).
- Rear 976x596 device px, game at x 304, scale 6, 96 native px; bottom 93 px no touches.
- Shizuku user service starts only named actions with fixed components; no game-supplied strings in shell commands.
- Toolchain: `source .superpowers/sdd/2026-12-08-rear-tamagotchi/env.sh`.
- Full check: `./gradlew :app:testDebugUnitTest :app:assembleDebug && ./gradlew -p buildSrc test && (cd web && npm test)`.
- Commits: `git -c commit.gpgsign=false commit`.

## Review Focus

1. A tap on the camera while a Tamaweb menu/dialog is open must go to the menu, not the camera (Task 1 test `cameraHit returns null when a menu is open`).
2. Two prompts in quick succession: only the latest gets a result; a late result for an old field is ignored (Task 3 test `stale result is ignored`).
3. A notification from an app whose logo cannot be read still shows the letter fallback, including when the image 404s (Task 2 web test `fallback on load error`).
4. Night or dark scenes: the extended background must not be brighter than the room (Task 4 test `backdrop brightness follows the frame`).
5. Text from the front box with control characters or over-length is cleaned before the page sees it (Task 3 test `TextEntry.clean`).

---

### Task 1: Camera claims the tap first

**Files:**
- Create: `web/phone/camera-tap.js` (pure: `cameraHit`), and use it from `web/phone/room.js:206-262`
- Modify: `buildSrc/src/main/kotlin/TamawebIndexPatch.kt` (add `camera-tap.js` before `room.js`), `buildSrc/src/test/kotlin/TamawebIndexPatchTest.kt`
- Test: `web/test/camera-tap.test.js`

**Interfaces:**
- Produces: `CameraTap.tapArea(camBox, otherBoxes, gameBox) -> {x,y,width,height}` (game px) and `CameraTap.cameraHit(point, area, menuOpen) -> boolean`.

- [ ] **Step 1: Failing tests** in `web/test/camera-tap.test.js`:
  - `tapArea grows an 18x13 camera to at least 28x28, centred`: camBox `{x:70,y:4,width:18,height:13}`, no others, gameBox `{0,0,96,96}` → width ≥ 28, height ≥ 28, centre within 0.5 of (79, 10.5) unless clipped.
  - `tapArea is clipped to the game`: result inside `{0,0,96,96}`.
  - `tapArea never overlaps another wall item`: with clock box `{x:50,y:2,width:13,height:13}`, the area doesn't intersect it.
  - `cameraHit true inside, false outside`, `cameraHit returns null when a menu is open` (returns false when `menuOpen` true).
- [ ] **Step 2:** `cd web && npm test` → new tests FAIL.
- [ ] **Step 3: Implement.** In `room.js`, replace the bubbling `mousedown/touchstart` camera detection with capture-phase listeners on `window` for `pointerdown`, `touchstart`, `mousedown`. Convert client coords to game px using `PhoneWorld.geometry`/`PhoneWorld.scale` and the game canvas's `getBoundingClientRect()`. On a hit (home scene, camera shown, no Tamaweb menu open — detect via `.screen-wrapper` having a visible child other than the canvases/`.full-device-overlay`/`.save-indicator`), `stopImmediatePropagation()` + `preventDefault()` on that down and on the matching `move/up/click` of the same gesture (track with a flag; clear on up/cancel). On up within 24 device px of the down point: pet jump, then `AndroidPhone.openCamera()` after `CAMERA_DELAY_MS`. Remove the old `cam.onClick` path.
- [ ] **Step 4:** `npm test` passes; full check passes.
- [ ] **Step 5:** Browser check (Puppeteer in /tmp, as in `task-11-report.md`): at 976x596, 10 taps spread over the tap area each call `openCamera` and none opens the menu; a tap on the clock does not call it. Screenshot with the tap area outlined to `.superpowers/sdd/2026-12-08-rear-tamagotchi/fixes-shots/`.
- [ ] **Step 6:** Commit `fix: camera on the shelf claims its tap before the game`.

### Task 2: App logos on notifications

**Files:**
- Modify: `app/src/main/java/lamginx/reartama/service/NotificationRelay.kt:198,226-246`, `service/Notice.kt:46` (`ICON_PX` 32 → 96), `app/src/main/AndroidManifest.xml` (`QUERY_ALL_PACKAGES`, `tools:ignore="QueryAllPackagesPermission"`)
- Create: `app/src/main/java/lamginx/reartama/service/IconSource.kt` (pure order of sources)
- Modify: `web/phone/notice-world.js:34,144,222,309-315,366`
- Test: `app/src/test/java/lamginx/reartama/service/IconSourceTest.kt`, `web/test/notices.test.js` (or a new `notice-icon.test.js`)

**Interfaces:**
- Produces: `IconSource.firstUsable(candidates: List<() -> Drawable?>): Drawable?` and the notice `icon` path only set once the file exists.

- [ ] **Step 1: Confirm the cause.** Read the relay and manifest; record in the report whether `getApplicationIcon`/`getApplicationInfo` fail under package visibility (they do without `<queries>`/`QUERY_ALL_PACKAGES`). Do not change code on a guess if it's something else; report instead.
- [ ] **Step 2: Failing tests.** `IconSourceTest`: first non-null wins; a throwing candidate is skipped; all null → null. Web: `fallback on load error` — the icon-apply helper given a notice with an `icon` whose image errors sets the letter + hue fallback (extract a pure `applyIcon(el, notice, loaded:boolean)` or equivalent to test).
- [ ] **Step 3: Implement.** Order: `sbn.notification.extras.getParcelable(Notification.EXTRA_BUILDER_APPLICATION_INFO, ApplicationInfo::class.java)?.loadIcon(pm)`, then `pm.getApplicationIcon(pkg)`, then `sbn.notification.getLargeIcon()?.loadDrawable(this)`, then `smallIcon.loadDrawable(createPackageContext(pkg,0))`. Same for the label: builder app info's `loadLabel`, then `pm.getApplicationLabel`, then package. Write at 96 px. Set `icon` in the notice only if the file exists after writing (else `""`). Page: on `<img>`/background load error, show the letter fallback everywhere a logo is shown (envelope, fly, slot, letter head).
- [ ] **Step 4:** Full check passes.
- [ ] **Step 5:** Commit `fix: notifications carry the sending app's logo`.

### Task 3: Front-screen text entry

**Files:**
- Create: `web/phone/text-entry.js` (page), `app/src/main/java/lamginx/reartama/ui/TextEntryActivity.kt`, `app/src/main/java/lamginx/reartama/service/TextEntry.kt` (pure: request model, `clean`)
- Modify: `rear/PhoneBridge.kt` (`@JavascriptInterface fun requestText(json: String)`, `fun cancelText(id: String)`), `rear/RearActivity.kt` (actions + push `onTextResult`), `service/PetService.kt` (hold pending request, open activity, answer `TextEntryActivity`), `app/src/main/aidl/lamginx/reartama/IRearService.aidl` (`boolean openTextEntry() = 16;`), `rear/RearUserService.kt` (`am start --display 0 -n <applicationId>/lamginx.reartama.ui.TextEntryActivity`, component fixed from the service's own package), `rear/ShizukuBridge.kt`, `AndroidManifest.xml` (activity: exported true as RearActivity explains, `showWhenLocked`, `turnScreenOn`, `excludeFromRecents`, `taskAffinity` own, dialog theme, `windowSoftInputMode="stateAlwaysVisible|adjustResize"`), `buildSrc` script list + test.
- Test: `app/src/test/java/lamginx/reartama/service/TextEntryTest.kt`, `web/test/text-entry.test.js`

**Interfaces:**
- Page → app: `AndroidPhone.requestText(JSON {id, prompt, value, placeholder, kind:"text"|"number", maxLength})`, `AndroidPhone.cancelText(id)`.
- App → page: `PhoneWorld.onTextResult({id, ok:boolean, text})`.
- Broadcast actions (package-scoped): `lamginx.reartama.TEXT_REQUEST`, `TEXT_CANCEL`, `TEXT_RESULT` with `EXTRA_JSON`.
- `TextEntry.clean(text: String, maxLength: Int?): String` (drop control chars incl. newlines, trim to `maxLength ?: 64`); `TextEntry.Request.parse(json): Request?` (rejects missing id, caps prompt 120, value 256).

- [ ] **Step 1: Failing tests.** Kotlin: `clean` strips `\u0000`, `\n`, `\u202E`-type bidi controls and caps length; `parse` rejects bad JSON / missing id. Web (`text-entry.test.js`, pure helpers taking a fake DOM): `isTextField` true for `input` text/number/no-type and `textarea`, false for file/color/checkbox; `promptText` strips tags and caps 120; `applyResult` on ok sets value, fires input/change, clicks first non-`.back-btn` button in the closest `.prompt`; on cancel clicks `.back-btn`; `stale result is ignored` (id not current or field detached → no-op).
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3: Implement page** (`focusin` capture on document; one request per field; hint text via the field's placeholder or a small label; send `cancelText` when the field leaves the DOM — `MutationObserver` on `.screen-wrapper`; `blur()` the field so WebView doesn't try to raise a keyboard on the back).
- [ ] **Step 4: Implement app.** `PetService` keeps one pending request (newer replaces), calls `bridge.openTextEntry()`; `TextEntryActivity` binds to nothing — it gets the request by broadcast `TEXT_REQUEST` re-sent from `PetService` on its `onCreate` ask (`TEXT_PENDING_ASK`), and finishes on `TEXT_CANCEL` for its id. Done/Cancel/back → `TEXT_RESULT` (cleaned) → `RearActivity` → `web.push("onTextResult(...)")` with JSON-escaped payload (`JSONObject.quote`/kotlinx, never string concatenation of raw text).
- [ ] **Step 5:** Full check passes. Browser check: in the page with a fake `AndroidPhone`, `App.displayPrompt('Name?', [{name:'set',onclick:...},{name:'cancel',class:'back-btn',onclick:()=>{}}])` sends one request; feeding `onTextResult({ok:true,text:'Momo'})` calls `set` with `Momo`.
- [ ] **Step 6:** Commit `feat: type on the front screen when the game asks for text`.

### Task 4: Background fills the display

**Files:**
- Create: `web/phone/backdrop.js` (+ pure `BackdropModel` in the same file, exported for tests), `#phone-backdrop` canvas
- Modify: `web/phone/geometry.js` (ensure `#phone-backdrop`), `web/phone/rear.css` (`#phone-backdrop`: absolute 0,0, full `--rear-width`x`--rear-height`, `z-index` below `.root`, `pointer-events:none`, pixelated; `html, body` keep black only as last resort), `buildSrc` list + test
- Test: `web/test/backdrop.test.js`

**Interfaces:**
- Produces: `BackdropModel.plan(g, scale, gameTop) -> {left:{srcX, dstX, dstW}, right:{...}, top:{srcY,...}, bottom:{...}}` in device px; `BackdropModel.sourceColumns(imageSrc) -> {left:int, right:int}` (defaults 0 and 95, per-file overrides table); `BackdropModel.tintFrom(artPixel, framePixel) -> {mul:number}` clamped [0,1].

- [ ] **Step 1: Failing tests:** `plan` for 976x596/scale 6/gameTop 10 covers x 0–304 left, 880–976 right, y 0–10 top, 586–596 bottom; `sourceColumns` default and override; `backdrop brightness follows the frame`: art (200,200,200) vs frame (100,100,100) → mul 0.5; frame brighter than art → 1.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3: Implement.** Draw `App.background`'s image columns/rows stretched outward at scale (nearest-neighbour) into `#phone-backdrop`; corners from the corner pixels. Apply brightness by sampling one fixed wall pixel of the game canvas against the art each second (cheap) and drawing a black overlay of `1 - mul`. Repaint on `App.setScene`, on background `imageSrc` change (poll in a 1 s tick), and on brightness change > 0.03. Fallback when no image: solid colour sampled from the game canvas edge.
- [ ] **Step 4:** Full check passes. Browser screenshots at 976x596: home by day, by night (force Tamaweb's night), one other room/background, each with the carousel; inspect for smears/seams; add overrides to `sourceColumns` where an edge column is furniture.
- [ ] **Step 5:** Commit `feat: the room's background fills the rear display`.

### Task 5: Docs and APK

**Files:** `README.md` (front-screen typing, `QUERY_ALL_PACKAGES` in Permissions, the camera tap area, background fill), copy APK to `~/Downloads/rear-tamagotchi-debug.apk`.

- [ ] **Step 1:** Update README.
- [ ] **Step 2:** Full check; record raw summary.
- [ ] **Step 3:** Commit `docs: device fixes`; copy APK.
