# Rear Tamagotchi

A virtual pet that lives on the rear display of a **Xiaomi 18 Pro / MAX**. It runs
[Tamaweb](https://github.com/autosam/Tamaweb) (feeding, playing, minigames, shop, evolving, the
lot) in a WebView on the back screen, and the phone's own features appear inside the pet's room
instead of as separate UI.

![The pet in its room on the rear display, beside the two camera lenses](docs/images/room.gif)

Package `lamginx.reartama`. Debug builds are `lamginx.reartama.dev` ("Rear Tamagotchi (dev)").

## What the room shows

- **Background**: the game is now 162x96 art px wide (it was 96x96), drawn at integer scale 6 across the
  rear display. The first 51 px beside the cameras are scenery only; the pet, visitors and menus use the
  play area to the right (111 px). There is no side panel any more: the phone items sit in the room itself.
  Only the home room (`02`, plain and furnishable) is painted wide so far. Other scenes show their
  original 96 art in the play area with the edges extended by `backdrop.js` until they are repainted
  (`tools/widen/`).
- **Camera**: an item on the shelf. Tapping it opens the phone's camera app on the **rear** display.
  The tap area has a fingertip-sized margin around the camera.
- **Notifications**: a notification arrives as a closed envelope with the app's icon on it. Several from one app share one envelope (a small count on its seal). Tap it within 8 seconds to read the
  full notification as a letter. If you don't, the pet carries the sending app's icon into the
  carousel around the cameras (8 slots, one per app, with a count badge; the oldest is evicted).
- **Typing**: when the game asks for text (such as the pet's name), a box opens on the phone's
  **front** screen with the keyboard. Done sends the text to the pet; Cancel or back cancels it.
  Needs "Display over other apps" allowed, or Android blocks the box as a background start.
- **Status**: time and date on the wall calendar and clock, weather as a picture, temperature on a
  thermometer, Wi-Fi as a router and cellular signal as a radio prop, all inside the room.
- **Lock screen privacy**: while the phone is locked by a credential (secure lock), a notification
  that is not marked public shows only its app name and icon, plus any public text the app chose to show on the lock screen. If the
  phone's own lock screen is set to show all notification content, the rear shows it too. Swipe-only locks
  count as unlocked.
- **Language**: English or Vietnamese (Tiếng Việt), chosen on the front screen; with no choice made
  the app follows the phone's language. Vietnamese covers the setup screen, the typing box and the
  whole game on the back, in the game's pixel font with every accent. The pet's save is the same in
  both, so switching back and forth is safe. Names you typed, notification contents and online
  pets are shown as they are.
- **Save backup**: the pet's save is copied to the app's own storage, outside the WebView's, every
  5 minutes and when the rear goes to the background. If WebView data is cleared, the pet is
  restored from that copy, so the last few minutes can be lost. A deliberate reset is respected
  and not undone.

## In pictures

| | |
|---|---|
| ![The room by day](docs/images/room.png)<br>**The room.** Calendar, clock, weather, thermometer, router and radio are the phone's own readings. The camera on the shelf opens the camera app. | ![The room at night](docs/images/night.png)<br>**Night.** The sky in the windows follows the time of day. |
| ![A notification arriving as an envelope and opened as a letter](docs/images/notification.gif)<br>**A notification** arrives as an envelope with the app's icon; tapped, it opens as a letter. | ![The letter](docs/images/letter.png)<br>**The letter:** open it on the phone, dismiss it, or close it. |
| ![The pet carrying an unopened envelope to the carousel](docs/images/carried.gif)<br>**Left unopened,** the pet carries it to the carousel around the lenses. | ![The carousel](docs/images/carousel.png)<br>**The carousel:** one slot per app, with a count. |
| ![The game's menu](docs/images/menu.png)<br>**The game's menu** opens in the play area, clear of the lenses. | ![The room with the light off](docs/images/light-off.png)<br>**The light switch** dims the whole rear display. |

These are rendered from the game exactly as the app draws it for the rear display (976x596), with
the lenses and rounded corners painted on where the phone's has them; they are not photos of a
phone, and the notifications in them are made up. `tools/readme-shots.js` makes them.

### Camera and mirror

**Swipe down from the top edge of the back** to mirror the whole front screen there; swipe up to
get the pet back.

![Swiping down on the back mirrors the front screen; swiping up ends it](docs/images/phone-mirror.gif)

**Tap the camera on the shelf** and the phone's camera app opens on the back; its Back returns to
the pet.

![Tapping the camera item opens the camera app on the back](docs/images/phone-camera.gif)

**The viewfinder button** sits over the camera app on the front screen. Tap it and the back shows
the viewfinder, so whoever is in front of the main cameras can see the shot; tap it again to end
it. Android asks to allow the screen capture the first time.

![The button over the camera app mirrors the viewfinder to the back](docs/images/phone-viewfinder.gif)

These three are illustrations on a 3D model of the phone (`tools/readme-3d.js`), not recordings.
The model follows Xiaomi's product pictures, with the back's display and lenses to the app's own
measurements, and the pet on it is the game's render; the home screen and the camera app are drawn
stand-ins, and the picture in the camera is a
[stock photo from Unsplash](https://images.unsplash.com/photo-1539635278303-d4002c07eae3). The
typing box and the setup list are not pictured yet.

## Requirements

- A **Xiaomi 18 Pro / MAX**. It does nothing useful on another phone.
- **HyperOS 3 / 4 and newer, Android 16 / 17 and newer.** It depends on system internals, so a new
  HyperOS version may need checking again. (The app declares minSdk 34; arm64-v8a only.)
- **No Shizuku, no developer options, no root.** The app puts its own window on the rear display
  as an ordinary app (HyperOS allows an activity started there), so it does not get in the way
  of apps that refuse to run with developer options on.
- Not alongside **Magic Rear**: both drive the same display. The setup screen warns if it is
  installed.

## Setup

1. **Open Rear Tamagotchi** and work down the setup list on the front screen. Each row opens the
   right screen and ticks itself when done:
   - display over other apps (what lets the pet come back by itself from the background);
   - notification access;
   - no battery restrictions;
   - autostart (HyperOS does not report it, so this row never ticks).
2. Optionally set the language, the weather city, temperature unit and rear brightness, then **Show on back**.
3. Lock the app in recents so "clear all" doesn't close it.

The app stays running as a foreground service with a watchdog, and comes back after a reboot.

What an ordinary app cannot do, and what happens instead:

- **While the phone is locked** HyperOS refuses a new window on the rear. A pet already there
  stays through a lock; one lost while locked (or after a reboot) comes back at the next unlock.
- **The rear's timeout** has two stages: bright for 10 seconds after the last touch, dimmed for
  8 more, then off (by HyperOS's own rear timeout, which the pet holds off until then). A
  notification does not start that again: it keeps the rear bright for the envelope's 8 seconds
  and the rear goes off at whichever is later, the idle time's end or the envelope's. One that
  wakes a sleeping rear lights it for those 8 seconds. Where the envelope's time ends past the
  idle time HyperOS takes up to two seconds more to turn the display off, and the pet's window
  is black for them.
- **While the rear sleeps** it shows HyperOS's own rear screen (its always-on display, if that is
  on). The pet comes back when the rear wakes, locked or not.
- **Rear brightness** is the pet window's own brightness, not HyperOS's rear setting.
- **The camera viewfinder / screen mirror on the back** is Android's screen capture, so Android
  asks first: a prompt on the front screen each time a mirror is wanted. The capture ends a few
  seconds after the mirror is turned off, because Android hides what notifications say for as
  long as a capture is running. A locked phone shows no prompt, so no mirror.
- **The viewfinder button** shows only over the camera app once "Usage access" is on (an
  optional row in the setup list). Without it, it goes up over anything using a camera on the
  unlocked phone: which app is in front is not otherwise an ordinary app's to know.

## Permissions

`INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE` (status props), `ACCESS_COARSE_LOCATION`
(weather per city, read in the foreground only),
`FOREGROUND_SERVICE` / `FOREGROUND_SERVICE_SPECIAL_USE` (keep-alive; its required notice is kept
out of the shade by not asking for `POST_NOTIFICATIONS`), `RECEIVE_BOOT_COMPLETED`,
`SYSTEM_ALERT_WINDOW` (starting the pet's window and the typing box from the background),
`WAKE_LOCK` (lighting the rear and holding off its timeout),
`FOREGROUND_SERVICE_MEDIA_PROJECTION` (the screen mirror, while a capture you allowed is held),
plus notification-listener access you grant in Settings. `QUERY_ALL_PACKAGES` is used only to read
the logo and name of the app that sent a notification.

## Network hosts

No analytics, telemetry or crash reporting. Tamaweb's own gtag, Sentry, RudderStack and
Google-Forms analytics, error and feedback calls are blocked. The only hosts reached:

```
https://appassets.androidplatform.net/   the game itself, served from the APK (not a real request)
https://script.google.com/               Tamaweb's online pet features
https://api.open-meteo.com/              weather
https://geocoding-api.open-meteo.com/    the weather city you type, turned into coordinates
```

Any other WebView request gets an empty 403.

## Building

```bash
git submodule update --init
./gradlew :app:testDebugUnitTest :app:assembleDebug
./gradlew -p buildSrc test
(cd web && npm test)
./build-install.sh        # debug build, installed on a connected phone
./build-release.sh        # signed release build (see "Release signing" below)
node tools/device-test.mjs unlocked    # on-device checks; also: locked, afterboot
```

`assembleRelease` produces an unsigned APK unless `KEYSTORE_PATH` is set. Tamaweb is copied into
the APK assets at build time and never edited in place; unavoidable build-time patches are listed
in `web/PATCHES.md`.

### Release signing

Every APK that is shared is signed with one release key, the same one each time: Android refuses
an update signed by a different key, and Play Protect's trust in the app builds up per key.
`./build-release.sh` builds the signed release and fails if it was signed by any key other than the
one pinned in `release-cert.sha256`.

The key (`CN=Rear Tamagotchi`, signing every release since v1.0.0) lives outside the repository in
`~/.reartama-signing/`: `release.jks`, and `env`, which sets `KEYSTORE_PATH`, `KEYSTORE_PASSWORD`,
`KEY_ALIAS` and `KEY_PASSWORD`. Back both files up somewhere safe, such as a password manager. If
either is lost, no later version can update installed copies. Never make a new key for this app.

For each release:

```bash
git tag v1.2.0                 # becomes the version name
./build-release.sh
```

The version code is the commit count, so release from `main`. Variables already in the environment
override `env`; `VERSION_CODE` and `CI_COMMIT_TAG` override the commit count and the tag.

## Tested

**Fully tested on Xiaomi 18 Pro Max** (2611FPNFAG, HyperOS OS4.0.5.0.XEOMIXM, Android 17) on
2026-12-17, with the debug build:

- On the phone, end to end (`tools/device-test.mjs`): 19 checks unlocked, 5 locked and 2 after a
  restart, all passing. They cover the window on the rear and its staying lit, touch, the status
  props, the network allowlist, notifications and lock screen privacy, typing on the front, the
  light switch, the camera on the rear, the viewfinder button and mirror, the save backup and its
  restore, the pet taking the rear back from HyperOS's own rear screen, the sleep and always-on
  hand-over (unlocked and locked), "Show on back" / "Remove from back", the setup list, the idle
  cost, and coming back by itself after a restart.
- By hand, with **Developer options switched off**: the pet works and a banking app opens.
- On the development machine: 211 app unit tests, 7 build tests and 170 web tests.

Not tested: the Xiaomi 18 Pro (non-Max), other HyperOS versions, and a release build.

## Credits and licence

- **[Tamaweb](https://github.com/autosam/Tamaweb)** by autosam, the pet, its artwork and logic,
  under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Its licence ships in
  the APK assets. Tamaweb's name and branding are not covered by that licence; see its
  [TERMS_OF_USE.md](https://github.com/autosam/Tamaweb/blob/main/TERMS_OF_USE.md). Because of the
  NonCommercial and ShareAlike terms, this app is for
  non-commercial use and Tamaweb-derived parts stay under the same licence.
- **Magic Rear** by 896kb (<https://gitlab.com/896kb/ai-usage-companion>, MIT): the first
  rear-display approach (through Shizuku) was ported from it. Thanks also to
  [u/Over_Squash3318](https://www.reddit.com/user/Over_Squash3318/) for first getting the panel
  working on the Xiaomi 17 Pro Max.
- Weather data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
- Not affiliated with Xiaomi. No warranty.

The app's own code is MIT, see [LICENSE](LICENSE); Tamaweb is not covered by it.
