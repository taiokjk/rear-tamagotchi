# Rear Tamagotchi: Tamaweb on the Xiaomi 18 Pro Max rear display

Status: draft for approval · 2026-12-08

## Intent

Turn the rear display of a Xiaomi 18 Pro Max into a living Tamagotchi. The pet is Tamaweb
(the HTML/JS virtual-pet game in `Tamaweb/`, v1.16.2) with every one of its features intact,
running permanently on the back. The phone's own information (camera, notifications, Wi-Fi,
cellular, weather, temperature, time, date) lives *inside the pet's world* as objects in the
scene, never as a separate UI layer bolted on top.

The existing project ("Magic Rear", `dev.kb896.aiusage`) already solves the hard, device-specific
part: getting an activity onto the rear display via Shizuku and keeping it there. We keep that
core and throw away everything else.

## Goals

1. Stripped-down host app: only the rear-display override, always-on keep-alive, Shizuku access,
   notification listening, weather, and a minimal setup screen on the front.
2. Tamaweb packaged inside the APK and running on the rear display with full functionality:
   feeding, evolving, playing, minigames, shop, home customisation, saves, everything. Use
   Tamaweb's own code and artwork; do not recreate them.
3. Phone features integrated into the pet's scene (see "Phone world" below).
4. Runs continuously: survives screen off/on, lock, memory-pressure kills, and reboot (once
   Shizuku is running).

## Non-goals

- Anything Magic Rear did beyond the core: AI usage / Claude sign-in, mascot, media & lyrics, live
  activities, Magic Snap / share / crop, App Portal (guest apps on the rear), control centre,
  glass/liquid looks, video/shader backgrounds, CRT, charging animation, mini game, pocket mode,
  table lights, always-on clock faces, update checker, screenshot/record.
- Supporting phones other than the Xiaomi 17/18 Pro / Max.
- Root. Shizuku (adb-level) only.
- Publishing to a store. This is a personal build.

## Anti-goals (it fails even if it "works")

- Phone info shown as a status bar, overlay or widget strip floating above the game. Every item
  must read as an object in the pet's room/sky.
- A forked, heavily rewritten Tamaweb. Upstream Tamaweb must stay mergeable: our changes are
  additive (an extra script + stylesheet + a few small, documented hook points).
- Losing the pet's save (e.g. by changing WebView origin between builds).
- A panel that silently dies in the afternoon (the 6-hour `dataSync` FGS cap; see below).
- Tracking: Tamaweb's Google Analytics, Sentry and RudderStack must not ship.

## Constraints and facts

- **Device:** rear display 976×596 px on the Pro Max (17 Pro: 904×572). Camera/lens column on the
  left; its width comes from the display cutout inset (`RearGeometry.cutoutPx`). Xiaomi's own
  window covers the bottom ~93 px and eats swipes that start there (taps above it are fine).
- **Platform:** HyperOS 3/4, Android 16/17, minSdk 34, targetSdk 36 (unchanged from current).
- **Shizuku** does not survive a reboot without root; the user restarts it once per boot (wireless
  debugging or the adb one-liner already in the README). Everything after that is automatic.
- **Licence:** Tamaweb is CC BY-NC-SA 4.0. Keep its LICENSE and attribution in the APK and README;
  the result stays non-commercial and share-alike.
- **Tamaweb rendering:** a 96×96 `<canvas class="graphics-canvas">` (plus background/post canvases)
  and HTML/jQuery menus styled for a portrait phone. Saves in `localStorage` and IndexedDB
  (`idb-keyval`, `localforage`). Day/night from the system clock; weather (rain/snow) is currently
  random per day (`App.js` ~2397–2490, `App.setWeather`, `App.skyWeather`).

## Part 1: What is ported from Magic Rear, and what isn't

**Clean source (user's decision).** The repository starts empty. Magic Rear's whole source and
both earlier git histories sit in `reference/` (git-ignored, read-only). The new project ports only
the pieces below from `reference/magic-rear/`, translated to the package `lamginx.reartama`, and
leaves every other code path behind:

| Port from the reference | Why / trim |
|---|---|
| `rear/ShizukuBridge.kt` | Binding the user service, permission request, rear display id. Drop portal/snap/notices plumbing. |
| `rear/RearUserService.kt` + `IRearService.aidl` + `IRearEvents.aidl` | Shell-uid side. Keep: `show`/`place`/`update`/`wake`/`wakeOwn`/`hide`, `isAlive`, `ensureOnRear`, `setDozing`, `openCamera`, `removeXiaomiRearApp`/`restoreXiaomiRearApp`, `rearBrightness`/`setRearBrightness`, `rearReport`, rear-touch reading needed for the bottom band. Drop all guest/portal/sheet/capture/front-swipe/control-centre/pocket transactions. Renumbering transaction ids is fine (no compatibility to preserve). |
| `rear/RearActivity.kt` | Rewritten: hosts the WebView instead of `RearDialView`. Keeps the window flags (`FLAG_KEEP_SCREEN_ON`, `FLAG_SHOW_WHEN_LOCKED`, cutout mode `ALWAYS`), `miui.rear.policy` meta-data, display-change and sleep/doze handling, disabling MIUI's subscreen double-tap. |
| `rear/RearGeometry.kt`, `RearDensity.kt`, `DisplayWakeLock.kt`, `KeepAwakeHold.kt`, `LockCheck.kt`, `DoubleTapSleep.kt`, `RearTouches.kt` | Geometry, wake, lock and touch helpers the above depend on. Builder trims anything that turns out unused. |
| `service/UsagePollService.kt` → `PetService` | The `specialUse` foreground service + watchdog loop. Strip usage polling. |
| `service/Watchdog.kt`, `BootReceiver.kt`, `PanelPower.kt`/`PanelAwake.kt` (as needed) | Keep-alive decisions. |
| `service/NotificationRelay.kt` | Cut down to: post/remove events with package, app label, app icon, title, text, big text, time, key, contentIntent; forwarded to the rear. Drop media, live activities, call handling. |
| `service/WeatherPoll.kt`, `data/WeatherApi.kt`, `WeatherReading.kt`, `TemperatureUnit.kt` | Open-Meteo, coarse location or typed city. |
| `ui/Setup.kt` + a minimal `MainActivity` | Front-screen setup checklist only (below). |

Nothing else is ported: `auth/`, usage/profile/lyrics/agent/mascot data, all panel painters and
glass/liquid/video UI, portal, snap, live activities, control centre, media, charge, CRT, the
Compose settings screens, the update checker, `PortalTileService`, `ShareActivity`, `CropActivity`,
and their tests. Only the dependencies the ported pieces need are declared. The tests for the ported
pieces (Watchdog, PanelPower, LockRelight, WeatherPoll, etc.) are ported with them where they still apply.

**App identity:** applicationId, namespace and Kotlin package `lamginx.reartama` (user's decision; debug `.dev`), label "Rear Tamagotchi",
so it installs beside Magic Rear for testing. Only one can own the rear at a time; the setup screen
warns if Magic Rear is installed. *(My call.)*

**Front-screen app:** a single screen with the setup checklist (Shizuku running/granted, Xiaomi rear
app hidden with restore, notification access, POST_NOTIFICATIONS, battery unrestricted, autostart,
"lock in recents" hint), plus: weather location (auto/typed city), °C/°F, rear brightness, a
"Show on back" button, and a diagnostics/report button in debug builds. No preview, no theming.

## Part 2: Packaging Tamaweb

- **Source of truth:** `Tamaweb/` stays a separate checkout (git submodule, or vendored with its
  `.git` removed; *builder's choice, prefer submodule*). A Gradle task copies the needed files into
  `app/src/main/assets/tamaweb/` at build time, excluding: `blog/`, `creator/`, `growth-chart/`,
  `scripts/`, `.github/`, `.vscode/`, the dozens of favicon/apple/ms icons, `service-worker.js`,
  `manifest.webmanifest`, `googlef*.html`.
- **Patching index.html at copy time** (a scripted transform, not a hand-edited fork):
  remove the gtag, Sentry and RudderStack `<script>` blocks; remove service-worker registration;
  inject `<link rel="stylesheet" href="../phone/rear.css">` and
  `<script src="../phone/phone-world.js">` after `Main.js`.
- **Our web layer** lives in `app/src/main/assets/phone/` (`phone-world.js`, `rear.css`, new
  sprite PNGs). It is the only place phone integration is written in JS.
- **WebView host:** `RearActivity` shows a full-screen `WebView`, loaded through
  `WebViewAssetLoader` at `https://appassets.androidplatform.net/assets/tamaweb/index.html`. This
  origin must never change (saves are keyed by origin). Enable JavaScript, DOM storage, IndexedDB
  (default), media playback without gesture (sounds), disable zoom, transparent background off,
  hardware acceleration on. Back key / navigation are ignored (no URL bar, no other origins).
- **Save durability:** WebView storage lives in app data; additionally, `phone-world.js` exports the
  Tamaweb save via a JS bridge to a file in app storage every few minutes and on pause, and the
  host can restore it if WebView storage ever comes back empty. *(My call: cheap insurance.)*
- **Layout (976×596, landscape):**
  - Left: camera column (cutoutPx wide) plus a margin forms the **carousel ring** (Part 4).
  - Centre/right: the 96×96 game canvas scaled by the largest integer that fits the height
    (×6 = 576 px), `image-rendering: pixelated`, vertically centred.
  - Remaining width to the right of the canvas: an extension of the room's backdrop (the
    background canvas stretched/tiled) so phone objects can sit "in the room" beside the pet
    without covering the play area. Objects may also sit in the canvas scene itself where it
    looks natural (sky, wall).
  - Tamaweb's HTML menus (`overlay-container`, dialogs, lists) are restyled by `rear.css` for a
    596 px-tall landscape screen: overlays take the area right of the camera column, scroll
    vertically, large tap targets, nothing interactive in the bottom 93 px.
- **Touch:** WebView receives normal touches. Bottom ~93 px is decoration only. If taps prove
  unreliable there, `RearTouches` feeds them in (as Magic Rear does) — builder verifies on device.
- **Usage pattern:** designed for both glancing and real play sessions. The idle scene must read
  at a glance (pet, clock, notifications); all Tamaweb menus remain fully usable on the rear.
  *(My call; the user didn't specify.)*
- **Lifecycle:** when the rear sleeps (doze, lock), the activity calls `webView.onPause()` /
  `pauseTimers()`; on wake, `onResume()`. Tamaweb already reconciles elapsed time on resume, so
  the pet ages/gets hungry correctly. Sounds follow Tamaweb's own sound setting; default off when
  the phone is on silent (ringer mode passed via bridge). *(My call.)*

## Part 3: Always running via Shizuku

Same proven mechanism as Magic Rear, unchanged in principle:

1. `PetService` is a foreground service of type **`specialUse`** (not `dataSync`, which Android 15+
   caps at 6 h/24 h) with the `PROPERTY_SPECIAL_USE_FGS_SUBTYPE` declaration.
2. On start it binds the Shizuku user service and calls `place(payload, rearDisplayId, light=true)`.
3. A watchdog loop (existing `Watchdog.decide`) checks `isAlive()` every few seconds and on
   screen-on/off/user-present broadcasts; re-places the activity if dead, calls `ensureOnRear`
   when the lock hoists it onto the main display, and respects `setDozing` so a deliberately
   sleeping rear isn't woken.
4. `BootReceiver` starts `PetService` after boot; Shizuku's binder-received listener re-binds and
   places as soon as the user restarts Shizuku.
5. Setup asks for unrestricted battery + HyperOS autostart + lock in recents.
6. Xiaomi's own rear app is hidden via `removeXiaomiRearApp` (restorable).

## Part 4: Phone world

All new art matches Tamaweb's pixel style and palette and is drawn at Tamaweb's native pixel scale
(so it's scaled ×6 with the game). The new sprites are few and small; drawing them is in scope.

Integration mechanism: `phone-world.js` adds Tamaweb `Object2d` instances (or draws onto the
existing canvases in Tamaweb's draw loop via a small hook) for in-canvas objects, and positioned,
pixel-scaled DOM/canvas elements for objects in the side area and the carousel. Data arrives from
Kotlin via `webView.evaluateJavascript("PhoneWorld.onX(...)")`; actions go back via a
`@JavascriptInterface` object (`AndroidPhone.openCamera()`, `.openNotification(key)`,
`.dismiss(key)`, `.saveBackup(json)`).

Objects are placed where they fit the current Tamaweb scene. In the home room they sit on a
shelf/wall; in other Tamaweb locations (outside, shop, etc.) the in-room objects are hidden and
only the sky/weather, the carousel and notification arrivals remain. *(My call.)*

| Feature | In-world object | Behaviour |
|---|---|---|
| **Camera** | A small pixel camera on the shelf | Tap → pet glances/hops at it → `openCamera(rearDisplayId)` launches the phone's camera app (HyperOS camera) on the rear display itself, never the front (user's decision). Closing the camera (existing edge swipe / back handling in `RearUserService`) returns to the pet. |
| **Time** | Wall clock with hands (or pixel digits) | Real time, updates each minute. Tamaweb's day/night continues to follow the phone clock. |
| **Date** | Tear-off wall calendar: day number + short month/weekday | Updates at midnight. |
| **Weather** | Tamaweb's own sky/window | Replace Tamaweb's random daily weather with real conditions: clear, cloudy, rain, snow, storm (storm = rain + occasional flash). Done by overriding the weather selection in a hook, using Tamaweb's existing rain/snow assets; new cloud/sun sprites only if Tamaweb lacks them. |
| **Temperature** | Thermometer by the window, mercury height + small pixel number | °C/°F from settings. |
| **Wi-Fi** | Router on the shelf, 0–3 green LEDs; all dark + small red LED when off/disconnected | From `ConnectivityManager` / `WifiManager` RSSI. |
| **Cellular** | Little radio/antenna with 0–4 bars; an "x" when no service, plane when airplane mode | From `TelephonyManager` `SignalStrength.level` via `TelephonyCallback` (no `READ_PHONE_STATE` needed for the level); service state may need it — builder checks, and falls back to a Shizuku `dumpsys telephony.registry` read if a permission is refused. |

### Notifications

Source: `NotificationRelay` (requires notification access). Ignore ongoing/foreground-service,
group-summary, and this app's own notifications.

1. **Arrival:** a pixel envelope stamped with the sending app's icon (icon downscaled to fit
   Tamaweb's style, e.g. 12–16 native px, nearest-neighbour) drops/flies into the scene; the pet
   turns to look and shows a "!" emote. The rear is woken if it was dark (`wakeOwn`), respecting
   Do Not Disturb.
2. **Tap within the window (~8 s, my call):** a full-notification view opens over the scene, styled
   as an unfolded letter in Tamaweb's dialog look: app icon + name, title, full text (big text /
   messaging style lines), time. Buttons: "Open on phone" (fires `contentIntent` on the main
   display), "Dismiss" (cancels the notification), "Close".
3. **No tap:** the pet walks to the left edge, picks up the envelope, and places the app icon into
   the **carousel**: a ring of slots drawn around the camera column on the rear (outside the game
   canvas). 8 slots *(my call)*; one slot per app (repeat notifications from the same app add a
   small count badge); oldest drops off when full.
4. **Carousel taps:** tapping a slot opens the full-notification view for that app's latest
   notification (with ‹ › to step through that app's others).
5. **Sync:** when a notification is removed on the phone, it leaves the carousel (icon fades out);
   dismissing on the rear removes it on the phone.
6. Multiple arrivals queue: one envelope at a time, the rest go straight to the carousel if the
   queue backs up (> 3).
7. If the pet is asleep or dead/egg, the envelope still lands and, untapped, slides into the
   carousel by itself (the pet doesn't wake). *(My call.)*

## What's left to the builder

- Exact sprite designs and positions within Tamaweb's palette.
- Submodule vs vendoring for `Tamaweb/`.
- Which Tamaweb hook points to use (prefer monkey-patching from `phone-world.js`; if an in-place
  edit to Tamaweb is unavoidable, keep it tiny and list it in a `PATCHES.md`).
- Exact set of helpers ported beyond the table in Part 1, guided by "does the ported core compile and work
  without it".
- Exact watchdog intervals.
- Measuring the Pro Max's actual cutout width/corner radius on device (currently unmeasured;
  read via `RearGeometry` at runtime).

## Verification

- Unit tests retained for Watchdog/PanelPower/WeatherPoll; new unit tests for the notification
  state machine (arrival → tap/timeout → carousel → removal) in Kotlin or JS, as fits.
- On device: install, run setup, confirm the pet appears on the rear, plays through feed / play /
  a minigame / shop, survives lock, screen off for an hour, `am kill`, and a reboot + Shizuku
  restart with the save intact; camera opens and returns; a test notification exercises both the
  tap and the timeout paths; Wi-Fi off/on and airplane mode change the objects.
