# Rear Tamagotchi Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a clean app that ports only Magic Rear's rear-display core and runs Tamaweb on the Xiaomi 18 Pro Max's rear display, always on, with the phone's camera, notifications and status living inside the pet's world.

**Architecture:** A fresh project (Magic Rear's source sits read-only in the git-ignored `reference/magic-rear/`; tasks port named pieces from it). The Kotlin core (Shizuku bridge, shell-uid `RearUserService`, `RearActivity` in its own `:rear` process, a `specialUse` foreground service with watchdog) places a full-screen WebView on the rear display. The WebView loads an unmodified Tamaweb copied into the APK at build time, plus our additive web layer (`web/phone/`), which hooks Tamaweb's `Object2d`/scene code to draw phone objects and drives a JS↔Kotlin bridge.

**Tech Stack:** Kotlin, Android SDK 34–36, AIDL, Shizuku API 13.1.5, AndroidX WebKit (`WebViewAssetLoader`), OkHttp (Open-Meteo), Gradle Kotlin DSL + `buildSrc`, plain browser JS (Tamaweb's style, no bundler), `node --test` for JS logic, JUnit/Robolectric for Kotlin.

**Spec:** `docs/superpowers/specs/2026-12-08-rear-tamagotchi-design.md`

## Global Constraints

- applicationId `lamginx.reartama` (debug suffix `.dev`), label "Rear Tamagotchi" / "Rear Tamagotchi (dev)".
- Kotlin package and namespace `lamginx.reartama` everywhere (user's decision). Ported code is translated from `dev.kb896.aiusage`.
- `reference/` is read-only and git-ignored: never edit, build or commit it.
- minSdk 34, targetSdk 36, compileSdk 36, arm64-v8a only.
- Foreground service type `specialUse`, never `dataSync`.
- WebView origin is fixed forever: `https://appassets.androidplatform.net/assets/tamaweb/index.html`.
- Tamaweb (`Tamaweb/` submodule) is never edited in place. Unavoidable patches are applied at build time and listed in `web/PATCHES.md`.
- No request leaves the WebView except to `appassets.androidplatform.net` and `script.google.com` (Tamaweb's online pet features, Ruling 7); Tamaweb's gtag, Sentry, RudderStack and its Google-Forms analytics/error/feedback calls are blocked.
- The only network hosts the app uses: `api.open-meteo.com`, `geocoding-api.open-meteo.com`.
- Nothing interactive in the rear's bottom 93 px.
- Notification tap window 8 s; carousel 8 slots, one per app, count badge, oldest evicted.
- The shelf camera opens the phone's camera app **on the rear display** (`com.android.camera/.Camera` via `openCamera(rearDisplayId)`), never on the front.
- Tamaweb's CC BY-NC-SA 4.0 LICENSE ships in the APK assets and is credited in the README.

## Review Focus

1. A notification arrives while a Tamaweb menu, minigame or scripted activity is running → the pet is not hijacked; the envelope skips the walk and goes straight to the carousel when the tap window ends (Task 11 test `arrival during busy pet goes to carousel without walk`).
2. A burst of notifications, repeats from one app, and a removal mid-animation → one envelope at a time, queue > 3 overflows to the carousel, a removed notification never lands (Task 11 tests).
3. No network, location denied, or a stale reading → Tamaweb's own sky behaviour stays, thermometer shows `--` (Task 9 test `stale or missing weather falls back`).
4. The WebView renderer dies (`onRenderProcessGone`) → the activity rebuilds the WebView instead of crashing, and the save is intact (Task 5 device step).
5. The rear dozes while notifications arrive → the tap window is measured in wall-clock time from `postedAt`, not by JS timers that `pauseTimers()` froze (Task 11 test `timeout uses postedAt not elapsed timers`).

---

### Task 1: Clean project skeleton and the front-screen setup app

A new, empty Gradle project under package `lamginx.reartama`. Nothing is copied wholesale from Magic Rear: each later task ports only the pieces it names from `reference/magic-rear/` (read-only, git-ignored), translating the package `dev.kb896.aiusage` → `lamginx.reartama` and dropping code paths for features we don't have.

**Files:**
- Create: `settings.gradle.kts` (rootProject.name `rear-tamagotchi`, include `:app`), `build.gradle.kts` (AGP 8.7.3, Kotlin 2.2.10 android + serialization; no Compose), `gradle.properties` (`org.gradle.jvmargs=-Xmx4g`, `android.useAndroidX=true`, `kotlin.code.style=official`), Gradle wrapper 8.11.1 (copy `gradlew`, `gradle/wrapper/*` from the reference)
- Create: `app/build.gradle.kts`: `namespace`/`applicationId` `lamginx.reartama`, debug `applicationIdSuffix = ".dev"`, `manifestPlaceholders["appLabel"]` "Rear Tamagotchi" / "Rear Tamagotchi (dev)", versionName `0.1.0-dev`, `buildFeatures { aidl = true; buildConfig = true }`, Java 17, release minified with env-var signing as in the reference. Dependencies: `org.lsposed.hiddenapibypass:hiddenapibypass:6.1`, `androidx.core:core-ktx:1.15.0`, `androidx.activity:activity-ktx:1.9.3`, `androidx.lifecycle:lifecycle-runtime-ktx:2.8.7`, `kotlinx-coroutines-android:1.9.0`, `kotlinx-serialization-json:1.7.3`, `okhttp:4.12.0`, `dev.rikka.shizuku:api:13.1.5`, `dev.rikka.shizuku:provider:13.1.5`, `androidx.webkit:webkit:1.12.1`; tests `junit:4.13.2`, `mockwebserver:4.12.0`, `robolectric:4.13`, `androidx.test:core:1.5.0`
- Create: `app/proguard-rules.pro` (port the Shizuku/AIDL keep rules from the reference)
- Create: `app/src/main/AndroidManifest.xml`: permissions `INTERNET`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_SPECIAL_USE`, `POST_NOTIFICATIONS`, `ACCESS_COARSE_LOCATION`, `RECEIVE_BOOT_COMPLETED`, `WAKE_LOCK`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`; the `<queries>` block the reference needs for Shizuku and the Xiaomi rear app; `MainActivity` (launcher); `rikka.shizuku.ShizukuProvider` (authorities `${applicationId}.shizuku`)
- Create: `app/src/main/java/lamginx/reartama/ui/MainActivity.kt` (plain Views, no Compose), `ui/Setup.kt` (port of reference `ui/Setup.kt`, trimmed to the rows below), `data/ConfigStore.kt`, `data/PetConfig.kt`, `data/TemperatureUnit.kt` (ports)
- Create: launcher icon (adaptive, Tamaweb's `android-icon-192x192.png` as foreground at mdpi…xxxhdpi)
- Create: `build-install.sh` (port; package `lamginx.reartama.dev`, launches `MainActivity`)
- Test: `app/src/test/java/lamginx/reartama/ui/SetupTest.kt`, `data/PetConfigTest.kt`

**Interfaces:**
- Produces: `@Serializable data class PetConfig(val weatherCity: String? = null, val temperatureUnit: TemperatureUnit = TemperatureUnit.C, val rearBrightness: Int? = null)` with `ConfigStore.load(context): PetConfig` / `save(context, PetConfig)`.
- Produces: `object Setup { enum class Row { SHIZUKU, XIAOMI_REAR, NOTIFICATION_ACCESS, POST_NOTIFICATIONS, BATTERY, AUTOSTART } ; fun magicRearInstalled(pm: PackageManager): Boolean }` (checks `dev.kb896.aiusage` and `dev.kb896.aiusage.dev`). Rows whose action needs Shizuku (`SHIZUKU`, `XIAOMI_REAR`) are shown but disabled until Task 2 wires them.
- `MainActivity` layout, top to bottom: the setup rows (tick when done, tap opens the right settings screen, as in the reference), a Magic Rear warning row when installed, weather city field (empty = use location), °C/°F toggle, rear-brightness slider (disabled until Task 2), "Show on back" button (disabled until Task 3).

- [ ] **Step 1: Write the failing tests**: `PetConfigTest.round trips through json` and `defaults are C and no city`; `SetupTest.magic rear detected` (Robolectric `ShadowPackageManager` installs `dev.kb896.aiusage` → true; nothing installed → false).
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest`. Expected: FAIL (classes missing).
- [ ] **Step 3:** Create the project and the files above.
- [ ] **Step 4:** `./gradlew :app:testDebugUnitTest :app:assembleDebug`. Expected: tests PASS, BUILD SUCCESSFUL.
- [ ] **Step 5:** Commit `feat: clean project skeleton with setup screen`.

### Task 2: Shizuku bridge and the shell-uid rear service

Port the placement core from `reference/magic-rear/app/src/main/java/dev/kb896/aiusage/rear/` and its AIDL, keeping only what the interface below needs. `RearUserService.kt` in the reference is 5,750 lines; the port should be a small fraction. Read the reference's comments: they record device findings (e.g. `am stack list` vs `dumpsys` lying about displays, the lock hoisting the activity onto the main display, MIUI's rear doze service) that the kept logic must preserve.

**Files:**
- Create: `app/src/main/aidl/lamginx/reartama/IRearService.aidl`, `IRearEvents.aidl`
- Create: `app/src/main/java/lamginx/reartama/rear/RearUserService.kt`, `ShizukuBridge.kt`, `RearGeometry.kt`, and the helpers the kept paths need (from the reference: `FocusDump`, `TaskRead`, `PlaceLight`, `OwnPanel`, `RearTouches`, `RearDensity` — port each only if a kept path calls it)
- Create: `app/src/main/java/lamginx/reartama/rear/RearActivity.kt`: a **placeholder** — black `FrameLayout`, `android:process=":rear"`, exported (HyperOS denies shell `START_ANY_ACTIVITY` on non-exported targets), `miui.rear.policy` meta-data, `configChanges` as in the reference, window flags `FLAG_KEEP_SCREEN_ON | FLAG_SHOW_WHEN_LOCKED`, cutout mode `ALWAYS`, the MIUI subscreen double-tap takeover (`DoubleTapSleep`, hidden-API bypass) and `DisplayWakeLock`/`KeepAwakeHold`/`LockCheck` ports. Task 5 replaces its content with the WebView.
- Modify: `ui/MainActivity.kt` (enable the `SHIZUKU` and `XIAOMI_REAR` rows and the brightness slider)
- Modify: `AndroidManifest.xml` (RearActivity)
- Test: `app/src/test/java/lamginx/reartama/rear/RearGeometryTest.kt` (port the reference's geometry tests if present; otherwise: `PRO17` fit is 1.0; a 976×596 reading resolves `widthPx 976`, `heightPx 596`; `known(null, null) == false`)

**Interfaces:**
- Produces `IRearService` (ids from 1, `destroy()=16777114`): `place(String payload, int displayId, boolean light)`, `update(String payload)` oneway, `wakeOwn(int displayId): boolean`, `hide()`, `isAlive(): boolean`, `ensureOnRear(int displayId): boolean`, `setDozing(boolean)`, `openCamera(int displayId): boolean`, `removeXiaomiRearApp(): boolean`, `restoreXiaomiRearApp(): boolean`, `rearReport(): String`, `rearBrightness(): int`, `setRearBrightness(int)`, `msSinceRearTouch(): long`, `setEvents(IRearEvents)` oneway.
- Produces `IRearEvents` (oneway): `onCameraClosed()`, `onPanelCovered(boolean covered)`.
- `openCamera` launches `com.android.camera/.Camera` with the reference's flags (`0x30a08000`) via `am start --display <id>` and keeps the reference's camera-close watch (edge swipe / bottom pull read from the rear touchscreen, `closeCamera`, `forgetUnseenCamera`), firing `onCameraClosed` when the panel is back on top.
- `class ShizukuBridge(context)`: `data class Status(running, granted, rearDisplayId)`, `status()`, `rearDisplayId()`, `requestPermission(activity)`, `bind()`, and one Kotlin method per AIDL call above (no-ops returning safe defaults when unbound).
- `RearActivity` constants: `ACTION_FINISH`, `ACTION_STRANDED`, `EXTRA_PAYLOAD`. Payload is an opaque string; for now `"{}"`.

- [ ] **Step 1: Write the failing test** `RearGeometryTest` as above.
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest --tests '*RearGeometryTest'`. Expected: FAIL.
- [ ] **Step 3:** Port as described. In the debug build, add a "Place now" button to `MainActivity` that calls `bridge.place("{}", bridge.rearDisplayId(), true)`.
- [ ] **Step 4:** `./gradlew :app:testDebugUnitTest :app:assembleDebug`. Expected: PASS, BUILD SUCCESSFUL.
- [ ] **Step 5:** Device check (if a phone is attached via adb; otherwise record "not run" in the report): grant Shizuku, hide Xiaomi's rear app, tap "Place now" → the rear goes black and stays; `adb shell dumpsys activity activities | grep RearActivity` shows it on the rear display.
- [ ] **Step 6:** Commit `feat: Shizuku bridge places the pet's window on the rear`.

### Task 3: PetService keeps the rear alive

**Files:**
- Create: `app/src/main/java/lamginx/reartama/service/PetService.kt` (port of the keep-alive parts of reference `service/UsagePollService.kt`), `service/Watchdog.kt`, `service/BootReceiver.kt`, `service/PanelPower.kt`, `service/PanelAwake.kt`, `service/LockRelight.kt` (ports, only what `PetService` uses)
- Create: `service/WeatherPoll.kt`, `data/WeatherApi.kt`, `data/WeatherReading.kt` (ports)
- Modify: `AndroidManifest.xml` (`PetService` with `foregroundServiceType="specialUse"` and `PROPERTY_SPECIAL_USE_FGS_SUBTYPE` = "Continuously drives an always-on virtual pet on the secondary rear display"; `BootReceiver`), `ui/MainActivity.kt` ("Show on back" starts `PetService`)
- Test: `app/src/test/java/lamginx/reartama/service/WatchdogTest.kt`, `WeatherPollTest.kt`, `PanelPowerTest.kt`, `LockRelightTest.kt` (port from the reference and adapt; drop cases for removed features)

**Interfaces:**
- Consumes: `ShizukuBridge` from Task 2.
- Produces: `PetService.start(context: Context)`. `Watchdog.decide(previous: State?, alive: Boolean?, dozing: Boolean): Decision` with `State { ALIVE, DEAD, DOZING, UNKNOWN }` (no `CALIBRATING`). `PetService` owns `WeatherPoll` and broadcasts `RearActivity.ACTION_WEATHER` (package-scoped, extra `"json"`: `{"tempC":Float,"condition":String,"isDay":Boolean,"fetchedAt":Long}`, `condition` = `Condition.name`) on every reading.
- `PetService` behaviour: foreground notification ("Your pet is on the back"), Shizuku binder-received listener → bind → `place(payload, rearDisplayId, light = true)`; watchdog loop every 10 s plus on `SCREEN_ON`/`SCREEN_OFF`/`USER_PRESENT`, calling `isAlive()`, re-placing with `light = false` when dead, `ensureOnRear` after unlock, standing down while dozing.

- [ ] **Step 1: Write the failing tests** (ported): `WatchdogTest` including `dozing never re-places` (`decide(ALIVE, alive=false, dozing=true).state == DOZING`, no place) and `unbound is unknown not dead` (`alive=null → UNKNOWN`); `WeatherPollTest` against `MockWebServer`.
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest`. Expected: FAIL.
- [ ] **Step 3:** Port and implement.
- [ ] **Step 4:** `./gradlew :app:testDebugUnitTest :app:assembleDebug`. Expected: PASS, BUILD SUCCESSFUL.
- [ ] **Step 5:** Device check (if attached; else "not run"): the black placeholder holds the rear; back within 15 s after `adb shell am kill lamginx.reartama.dev:rear`, after lock/unlock, and after 30 min with the screen off.
- [ ] **Step 6:** Commit `feat: PetService keeps the rear placed`.

### Task 4: Package Tamaweb into the APK

**Files:**
- Create: `buildSrc/build.gradle.kts`, `buildSrc/src/main/kotlin/TamawebIndexPatch.kt`, `buildSrc/src/test/kotlin/TamawebIndexPatchTest.kt`
- Modify: `app/build.gradle.kts` (task `syncTamaweb`: `Sync` from `Tamaweb/` into `build/generated/tamaweb/assets/tamaweb/`, then rewrite `index.html` with `TamawebIndexPatch.patch`; copy `web/phone/` to `.../assets/phone/`; register the dir as an assets `srcDir`; `preBuild` depends on it)
- Create: `web/phone/boot.js` (empty-safe stubs: `window.gtag = () => {}`, `window.rudderanalytics = {track(){},page(){},identify(){},load(){}}`), `web/phone/rear.css` (empty for now), `web/phone/phone-world.js` (empty `PhoneWorld` namespace), `web/PATCHES.md`

**Interfaces:**
- Produces: `object TamawebIndexPatch { fun patch(html: String): String }`. Excluded from the copy: `blog/**`, `creator/**`, `growth-chart/**`, `scripts/**`, `.github/**`, `.vscode/**`, `.git*`, `*.pdn`, `service-worker.js`, `manifest.webmanifest`, `googlef*.html`, `android-icon-*`, `apple-icon*`, `ms-icon-*`, `favicon*`, `maskable_icon_*`, `splash-*`, `browserconfig.xml`. `LICENSE` and `TERMS_OF_USE.md` are kept.

- [ ] **Step 1: Write the failing test** `TamawebIndexPatchTest`, against the real `Tamaweb/index.html` read from disk:
  - `strips trackers`: output contains none of `googletagmanager`, `sentry-cdn`, `Sentry.init`, `rudderanalytics.load`, `manifest.webmanifest`.
  - `injects our layer in order`: `<script src="../phone/boot.js">` appears before the first `<script src="resources/`; `<link rel="stylesheet" href="../phone/rear.css">` after `styles.css`; `<script src="../phone/phone-world.js">` after `src/Main.js`.
  - `fails loudly on drift`: `patch("<html></html>")` throws `IllegalStateException` (every anchor it relies on must be found, so a Tamaweb update that moves them breaks the build instead of shipping trackers).
  - `keeps the game`: every `<script src="src/…">` from the input is still present.
- [ ] **Step 2:** `./gradlew -p buildSrc test`. Expected: FAIL (no `TamawebIndexPatch`).
- [ ] **Step 3:** Implement `TamawebIndexPatch.patch` (remove the three `<!-- Google tag -->`/`<!-- Sentry -->`/`<!-- RudderStack -->` blocks and the manifest/icon `<link>`s by anchored regex, then insert the three tags).
- [ ] **Step 4:** `./gradlew -p buildSrc test`. Expected: PASS.
- [ ] **Step 5:** `./gradlew :app:assembleDebug && unzip -l app/build/outputs/apk/debug/*.apk | grep -c 'assets/tamaweb/'`. Expected: a few hundred entries, none under `blog/`, `creator/`, `growth-chart/`.
- [ ] **Step 6:** Commit `build: package Tamaweb and the phone layer as assets`.

### Task 5: The WebView host on the rear

**Files:**
- Create: `rear/PetWebView.kt`, `rear/PhoneBridge.kt`
- Modify: `rear/RearActivity.kt`
- Create: `web/phone/rear.css` (layout only), `web/phone/geometry.js`

**Interfaces:**
- Produces Kotlin: `class PetWebView(context: Context, geometry: RearGeometry, bridge: PhoneBridge) : WebView`; `fun push(call: String)` (posts `evaluateJavascript("PhoneWorld.$call", null)`, buffered until `onPageFinished`).
- Produces JS interface `AndroidPhone` (`@JavascriptInterface` on `PhoneBridge`): `geometry(): String` → `{"widthPx","heightPx","cutoutPx","cornerPx","bottomBlockedPx":93}`; `openCamera()`; `openNotification(key: String)`; `dismissNotification(key: String)`; `saveBackup(json: String)`; `loadBackup(): String`; `ringerSilent(): Boolean`.
- Produces JS: `PhoneWorld.layout(geometry)` in `geometry.js`, called from `phone-world.js` at load.

- [ ] **Step 1:** `PetWebView`: `WebViewAssetLoader` with `/assets/` → `AssetsPathHandler` and `/notice-icons/` → `InternalStoragePathHandler(cacheDir/notice-icons)`; `shouldInterceptRequest` returns the loader's response or an empty 403 for any other host; JS, DOM storage on; `mediaPlaybackRequiresUserGesture = false`; zoom off; `onRenderProcessGone` → remove the view, build a new `PetWebView`, return true.
- [ ] **Step 2:** `RearActivity`: replace the placeholder with `PetWebView`; on dozing/cover/lock-sleep call `onPause()`+`pauseTimers()`, on wake `resumeTimers()`+`onResume()`; Back key consumed.
- [ ] **Step 3:** `rear.css` + `geometry.js`: body black, `.root` positioned at `left = cutoutPx + 4`, game canvases sized `96 × scale` where `scale = floor(min(heightPx, widthPx - cutoutPx) / 96)` (6 on the Pro Max), `image-rendering: pixelated`, vertically centred; a `#phone-carousel` element filling `[0, cutoutPx)`; a `#phone-side` canvas filling the width right of the game.
- [ ] **Step 4:** Browser check: `python3 -m http.server -d app/build/generated/tamaweb/assets 8099`, open `http://localhost:8099/tamaweb/index.html` at 976×596 with `AndroidPhone` absent (`geometry.js` falls back to `{976,596,300,40}`). Expected: the game starts, the pet is crisp at ×6, no console errors, no requests to other hosts in the network log.
- [ ] **Step 5:** Device check: the pet runs on the rear; feed it, play one minigame, lock/unlock, then `adb shell kill` the WebView renderer (`dumpsys activity processes | grep sandboxed_process`) and see the game come back with the same pet.
- [ ] **Step 6:** Commit `feat: Tamaweb runs on the rear display`.

### Task 6: Tamaweb's menus fit 976×596

**Files:**
- Modify: `web/phone/rear.css`

- [ ] **Step 1:** Restyle Tamaweb's overlays (`.overlay-container`, dialogs, lists, menus, `.webcam-container`) for a 596 px-tall landscape area right of the camera column: max-height `heightPx - 93`, vertical scroll, tap targets ≥ 48 px, fonts readable at arm's length, nothing tappable in the bottom 93 px.
- [ ] **Step 2:** Browser check at 976×596 (as Task 5): open main menu, feeding, inventory, shop, a minigame, settings, a long list. Screenshot each. Expected: no clipped buttons, nothing below `y = 503`.
- [ ] **Step 3:** Device check: the same flows by touch on the rear.
- [ ] **Step 4:** Commit `style: Tamaweb menus for the rear's landscape panel`.

### Task 7: Save backup

**Files:**
- Create: `rear/SaveBackup.kt`, `web/phone/backup.js`
- Test: `app/src/test/java/lamginx/reartama/rear/SaveBackupTest.kt`

**Interfaces:**
- Produces: `class SaveBackup(dir: File) { fun write(json: String): Boolean; fun read(): String? }` (file `pet-save.json`, previous kept as `pet-save.json.bak`).
- JS: every 5 min and on `visibilitychange` hidden, `backup.js` gathers the Tamaweb `localStorage` keys (the list in `App.save`) plus `await App.getDBItems()` into `{"v":1,"local":{…},"idb":{…},"at":ms}` and calls `AndroidPhone.saveBackup`. In `boot.js`, before Tamaweb loads: if `localStorage.getItem("pet") == null` and `AndroidPhone.loadBackup()` is non-empty, write `local` keys, `idbKeyval.setMany(idb)` (load `src/libs/idb-keyval.js` first), then `location.reload()`.

- [ ] **Step 1: Write the failing test** `SaveBackupTest`: `round trips`; `rejects empty and non-JSON` (`write("")`, `write("not json")` return false and leave the old file); `write is atomic` (temp file + rename: after a write the `.bak` holds the previous content); `read returns null when missing`.
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest --tests '*SaveBackupTest'`. Expected: FAIL.
- [ ] **Step 3:** Implement `SaveBackup`, wire into `PhoneBridge`, write `backup.js` and the restore in `boot.js`.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5:** Device check: play, wait 5 min, `adb shell pm clear` is too much (it deletes the backup too), so instead clear WebView storage via a debug-only `AndroidPhone.debugWipeStorage()`; relaunch. Expected: the same pet returns.
- [ ] **Step 6:** Commit `feat: back up the pet's save outside WebView storage`.

### Task 8: Phone state feed

**Files:**
- Create: `rear/PhoneState.kt`, `rear/PhoneStateSource.kt`
- Modify: `rear/RearActivity.kt` (own a `PhoneStateSource`, receive `ACTION_WEATHER`, push to the WebView)
- Test: `app/src/test/java/lamginx/reartama/rear/PhoneStateTest.kt`

**Interfaces:**
- Produces: `data class PhoneState(val wifiLevel: Int, val cellLevel: Int, val airplane: Boolean, val weather: String?, val tempC: Float?, val unit: String)` — `wifiLevel` 0–3 or −1 for off/disconnected; `cellLevel` 0–4 or −1 for no service; `weather` one of `clear`, `cloudy`, `fog`, `rain`, `snow`, `storm` or null when unknown/stale; `unit` `"C"`/`"F"`. `fun toJson(): String`. `fun weatherWord(c: Condition): String`.
- `PhoneStateSource(context, onChange: (PhoneState) -> Unit)` with `start()`/`stop()`: Wi-Fi from `ConnectivityManager.NetworkCallback` + `WifiManager.calculateSignalLevel(rssi, 4)`; cell from `TelephonyCallback.SignalStrengthsListener` (`SignalStrength.level`, mapped 0–4) and `ServiceState` if permitted, else level only; airplane from `Settings.Global.AIRPLANE_MODE_ON` + `ACTION_AIRPLANE_MODE_CHANGED`. Weather older than `WeatherReading.MAX_AGE_MS` → `weather = null, tempC = null`.
- Pushes `PhoneWorld.onState(<json>)`.

- [ ] **Step 1: Write the failing test** `PhoneStateTest`: `weatherWord` maps `CLEAR_DAY,CLEAR_NIGHT→clear`, `PARTLY,OVERCAST→cloudy`, `FOG→fog`, `DRIZZLE,RAIN,SHOWERS→rain`, `SNOW→snow`, `THUNDER→storm`; `toJson` of `PhoneState(2, -1, true, null, null, "C")` equals `{"wifiLevel":2,"cellLevel":-1,"airplane":true,"weather":null,"tempC":null,"unit":"C"}`; `stale weather is dropped` (a reading with `fetchedAt = now - MAX_AGE_MS - 1` yields `weather == null`).
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest --tests '*PhoneStateTest'`. Expected: FAIL.
- [ ] **Step 3:** Implement. Push on every change, debounced 500 ms, and once after `onPageFinished`.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5:** Commit `feat: feed Wi-Fi, cellular and weather to the pet's world`.

### Task 9: The pet's room: clock, calendar, weather, thermometer, router, radio, camera

**Files:**
- Create: `web/phone/world-model.js` (pure logic), `web/phone/room.js` (Tamaweb hooks + drawing), `web/phone/img/` (sprites: `camera.png`, `clock.png`, `calendar.png`, `thermometer.png`, `router.png`, `radio.png`, `flash.png`, digit/hand sheets as needed; Tamaweb palette, native pixel size)
- Create: `web/test/world-model.test.js`, `web/package.json` (`{"private":true,"scripts":{"test":"node --test test/"}}`)
- Modify: `web/phone/phone-world.js` (`PhoneWorld.onState`), `TamawebIndexPatch` (inject `world-model.js`, `room.js` after `Main.js`, before `phone-world.js`) and its test

**Interfaces:**
- `world-model.js` exports (CommonJS in node, `window.WorldModel` in the browser): `wifiLeds(level) → 0..3` (−1 → 0), `wifiOff(level) → bool`; `cellBars(level) → 0..4`; `cellGlyph(state) → "bars"|"x"|"plane"`; `clockHands(date) → {hourDeg, minuteDeg}`; `calendarText(date) → {day:"8", month:"DEC", weekday:"TUE"}`; `thermoFill(tempC) → 0..1` (−10 °C → 0, 40 °C → 1, clamped); `tempLabel(tempC, unit) → "7°"|"45°"|"--"`; `skyFor(weather) → null | {effect:"rain"|"snow"|null, hidden:bool, flash:bool, clouds:bool}` (null = leave Tamaweb's own choice).
- `room.js`: wraps `App.setScene` (call original, then if `App.currentScene === App.scene.home` create the objects as `Object2d` children of `App.currentSceneObject`, z below the pet; positions chosen per home background so they sit on wall/shelf, not on furniture); wraps `App.applySky` (call original, then apply `skyFor(state.weather)` via `App.setWeather` and `App.skyWeather.hidden`); clock/calendar update in their `onDraw` once per minute. Router and radio go on `#phone-side` when it is ≥ 14 native px wide, otherwise in-room.
- Camera object `onClick`: `App.pet.jump()`, then after 400 ms `AndroidPhone.openCamera()`. `RearActivity` sends `ACTION_OPEN_CAMERA` to the main process, which calls `bridge.openCamera(rearDisplayId)`.

- [ ] **Step 1: Write the failing tests** in `world-model.test.js`, one `test()` per export with the spec's values, including: `wifiLeds(-1) === 0 && wifiOff(-1)`; `cellGlyph({airplane:true}) === "plane"`; `cellGlyph({airplane:false, cellLevel:-1}) === "x"`; `clockHands(new Date(2026,11,8,3,30))` → `{hourDeg:105, minuteDeg:180}`; `calendarText(new Date(2026,11,8))` deep-equals `{day:"8",month:"DEC",weekday:"TUE"}`; `thermoFill(-20)===0 && thermoFill(15)===0.5 && thermoFill(99)===1`; `tempLabel(7.4,"C")==="7°"`, `tempLabel(7.4,"F")==="45°"`; `stale or missing weather falls back`: `skyFor(null) === null`; `skyFor("storm")` → `{effect:"rain",hidden:false,flash:true,clouds:true}`; `skyFor("clear")` → `{effect:null,hidden:true,flash:false,clouds:false}`.
- [ ] **Step 2:** `cd web && npm test`. Expected: FAIL.
- [ ] **Step 3:** Implement `world-model.js`; draw the sprites; implement `room.js` and `PhoneWorld.onState` (stores state, re-applies sky, refreshes objects).
- [ ] **Step 4:** `cd web && npm test`. Expected: PASS. `./gradlew -p buildSrc test`. Expected: PASS.
- [ ] **Step 5:** Browser check with a fake `PhoneWorld.onState({...})` from the console for each weather word and Wi-Fi/cell value; screenshot the home room. Expected: objects read as part of the room, the pet walks in front of them, they vanish outside the home scene, Tamaweb's day/night still applies.
- [ ] **Step 6:** Device check: tap the shelf camera → the camera app opens on the rear; close it with the existing edge swipe → the pet is back. Toggle Wi-Fi and airplane mode → the router and radio change within 2 s.
- [ ] **Step 7:** Commit `feat: phone status and camera as objects in the pet's room`.

### Task 10: Notifications from the phone

**Files:**
- Create: `service/NotificationRelay.kt`, `service/NotificationAlert.kt` (port from the reference, keeping only posting/removal/sync, icon writing, and "should this wake the rear"; manifest entry with `BIND_NOTIFICATION_LISTENER_SERVICE`)
- Create: `service/Notice.kt`
- Test: `app/src/test/java/lamginx/reartama/service/NoticeTest.kt`

**Interfaces:**
- Produces: `data class Notice(val key: String, val pkg: String, val app: String, val title: String, val text: String, val lines: List<String>, val postedAt: Long, val icon: String)` where `icon` is `/notice-icons/<pkg>.png` (32×32, app icon, written once per package to `cacheDir/notice-icons/`); `fun toJson(): String`.
- `object NoticeFilter { fun show(ongoing: Boolean, groupSummary: Boolean, pkg: String, ownPkg: String, title: String, text: String): Boolean }`.
- Broadcasts to `:rear`: `ACTION_NOTIFICATION` (`"json"` = `Notice.toJson()`), `ACTION_NOTIFICATION_REMOVED` (`"key"`), `ACTION_NOTIFICATIONS_ACTIVE` (`"json"` = array, on sync). From `:rear`: `ACTION_OPEN_NOTIFICATION` (`"key"`: relay sends its `contentIntent` with `ActivityOptions.setLaunchDisplayId(Display.DEFAULT_DISPLAY)`), `ACTION_DISMISS_NOTIFICATION` (`"key"`: `cancelNotification`), `ACTION_NOTIFICATIONS_SYNC`.
- On a new notice, the relay asks `PetService` to `wakeOwn(rearDisplayId)` unless Do Not Disturb filters it (`NotificationAlert`).
- `RearActivity` pushes `PhoneWorld.onNotice(<json>)`, `PhoneWorld.onNoticeRemoved("<key>")`, `PhoneWorld.onNoticesActive(<json array>)`.

- [ ] **Step 1: Write the failing test** `NoticeTest`: `NoticeFilter.show` is false for ongoing, for group summaries, for `ownPkg`, and for blank title+text, true otherwise; `Notice.toJson` round-trips `lines` and escapes quotes/newlines.
- [ ] **Step 2:** `./gradlew :app:testDebugUnitTest --tests '*NoticeTest'`. Expected: FAIL.
- [ ] **Step 3:** Implement. Do not port media, live-activity, call or Uber code.
- [ ] **Step 4:** Run the test. Expected: PASS. Run all unit tests. Expected: PASS.
- [ ] **Step 5:** Commit `feat: relay notifications to the rear`.

### Task 11: Envelope, letter and carousel in the pet's world

**Files:**
- Create: `web/phone/notice-machine.js` (pure state machine), `web/phone/notices.js` (rendering + pet choreography), `web/phone/img/envelope.png`, `web/phone/img/slot.png`
- Create: `web/test/notice-machine.test.js`
- Modify: `web/phone/phone-world.js`, `web/phone/rear.css` (letter view, carousel), `TamawebIndexPatch` (+test) to inject the two scripts

**Interfaces:**
- `notice-machine.js` exports `createNotices({windowMs: 8000, slots: 8, maxQueue: 3})` returning an object with pure transitions, each taking `now` (ms, wall clock) and returning the effects to perform:
  - `arrive(notice, now, petBusy) → effects[]`
  - `tick(now, petBusy) → effects[]`
  - `tapEnvelope(now) → effects[]`
  - `tapSlot(pkg) → effects[]`
  - `removed(key) → effects[]`
  - `syncActive(keys) → effects[]`
  - `walkDone(key) → effects[]`
  - `state() → {active: Notice|null, queue: Notice[], carousel: [{pkg, icon, keys: string[]}]}`
  
  Effect types: `{type:"showEnvelope", notice}`, `{type:"openLetter", notices, index}`, `{type:"walkToCarousel", notice}`, `{type:"placeInCarousel", pkg}`, `{type:"removeFromCarousel", pkg}`, `{type:"hideEnvelope"}`.
- `notices.js` performs effects: the envelope is an `Object2d` with the app icon composited, the pet shows `App.pet.showThought` / a "!" and turns to it; `walkToCarousel` sets `App.pet.targetX` to the left edge, the envelope follows the pet's hand, then a DOM icon flies into the next `#phone-carousel` slot, then `walkDone`; the letter view is a DOM dialog in Tamaweb's dialog style with icon, app, title, lines/text, relative time, and buttons "Open on phone" (`AndroidPhone.openNotification`), "Dismiss" (`AndroidPhone.dismissNotification`), "Close", plus ‹ › across that app's notices. `petBusy` is true when Tamaweb is in a scripted state, a menu/overlay is open, the scene isn't home, or the pet is asleep, an egg or dead. Carousel slots are laid out in a ring around the lens cluster inside `[0, cutoutPx)`; exact centre measured on device.

- [ ] **Step 1: Write the failing tests** in `notice-machine.test.js`:
  - `tap within window opens letter`: `arrive(n, 0, false)` → `showEnvelope`; `tapEnvelope(5000)` → `openLetter` with `[n]`, then `hideEnvelope`.
  - `no tap walks to carousel`: `tick(8000, false)` → `walkToCarousel`; `walkDone(n.key)` → `placeInCarousel(n.pkg)`.
  - `arrival during busy pet goes to carousel without walk`: `arrive(n, 0, true)`, `tick(8000, true)` → `hideEnvelope` + `placeInCarousel`, no `walkToCarousel`.
  - `timeout uses postedAt not elapsed timers`: `arrive({...n, postedAt: 0}, 0)`, then a single `tick(60000)` → envelope resolved immediately.
  - `one envelope at a time, overflow goes to carousel`: five arrivals at t=0 → one `showEnvelope`, queue holds 3, the fifth `placeInCarousel` straight away.
  - `same app shares one slot`: two notices from `pkg A` → `carousel` has one entry with 2 keys.
  - `ninth app evicts the oldest slot`: nine apps → length 8, the first app's slot gone (`removeFromCarousel`).
  - `removed before it lands never lands`: `arrive(n)`, `removed(n.key)` → `hideEnvelope`; a later `walkDone(n.key)` → no effects.
  - `removing the last key empties the slot`: → `removeFromCarousel(pkg)`.
  - `syncActive drops keys the phone no longer has`.
  - `tapSlot opens newest first`: `openLetter` with that app's notices newest first, `index 0`.
- [ ] **Step 2:** `cd web && npm test`. Expected: FAIL.
- [ ] **Step 3:** Implement `notice-machine.js`; then `notices.js` driving it from `PhoneWorld.onNotice/onNoticeRemoved/onNoticesActive` and a 250 ms `setInterval` calling `tick(Date.now(), petBusy())`.
- [ ] **Step 4:** `cd web && npm test` and `./gradlew -p buildSrc test`. Expected: PASS.
- [ ] **Step 5:** Browser check: feed fake notices from the console (single, burst of 5, same app twice, removal mid-walk, during a menu). Screenshot the envelope, the letter and a filled carousel.
- [ ] **Step 6:** Device check: `adb shell cmd notification post -t "Hi" tag "Body text"` and real messages: tap → full letter, "Open on phone" opens it on the front; no tap → the pet carries the icon to the ring; clearing it on the phone removes it from the ring; dismissing on the rear clears it on the phone; with the rear asleep, a notification wakes it (not in DND).
- [ ] **Step 7:** Commit `feat: notifications arrive as envelopes the pet files by the cameras`.

### Task 12: README, licence and the whole-device soak

**Files:**
- Create: `README.md` ( what it is, requirements, Shizuku setup kept from the old README, build, Tamaweb credit + CC BY-NC-SA 4.0 + link to upstream, Magic Rear credit, network hosts)
- Create: `LICENSE` (MIT, copyright 2026 lamginx, keeping Magic Rear's MIT notice for the ported code ("Portions copyright (c) 2026 896kb"); add a note that `Tamaweb/` and `assets/tamaweb/` are CC BY-NC-SA 4.0)

- [ ] **Step 1:** Write the README and licence note.
- [ ] **Step 2:** Run `./gradlew :app:testDebugUnitTest :app:assembleRelease && ./gradlew -p buildSrc test && (cd web && npm test)`. Expected: all PASS / BUILD SUCCESSFUL (release unsigned without `KEYSTORE_PATH`, as before).
- [ ] **Step 3:** Device soak, from the spec's Verification list: reboot → start Shizuku → the pet returns with its save; feed, play, minigame, shop on the rear; lock for 1 h; `am kill` both processes; camera open and return; one tapped and one untapped notification; Wi-Fi off/on; airplane mode; no request to hosts other than Open-Meteo (`adb shell dumpsys netstats` or a proxy).
- [ ] **Step 4:** Commit `docs: README for Rear Tamagotchi`.
