# Rear Tamagotchi

A virtual pet that lives on the rear display of a **Xiaomi 18 Pro / MAX**. It runs
[Tamaweb](https://github.com/autosam/Tamaweb) (feeding, playing, minigames, shop, evolving, the
lot) in a WebView on the back screen, and the phone's own features appear inside the pet's room
instead of as separate UI.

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
  Needs Shizuku running; otherwise it falls back to a plain start, which Android may block.
- **Status**: time and date on the wall calendar and clock, weather as a picture, temperature on a
  thermometer, Wi-Fi as a router and cellular signal as a radio prop, all inside the room.
- **Lock screen privacy**: while the phone is locked by a credential (secure lock), a notification
  that is not marked public shows only its app name and icon, plus any public text the app chose to show on the lock screen. Swipe-only locks
  count as unlocked.
- **Save backup**: the pet's save is copied to the app's own storage, outside the WebView's, every
  5 minutes and when the rear goes to the background. If WebView data is cleared, the pet is
  restored from that copy, so the last few minutes can be lost. A deliberate reset is respected
  and not undone.

## Requirements

- A **Xiaomi 18 Pro / MAX**. It does nothing useful on another phone.
- **HyperOS 3 / 4 and newer, Android 16 / 17 and newer.** It depends on system internals, so a new
  HyperOS version may need checking again. (The app declares minSdk 34; arm64-v8a only.)
- **[Shizuku](https://shizuku.rikka.app/)**, running. Putting a window on the rear display needs
  shell-level calls an ordinary app can't make.
- Not alongside **Magic Rear**: both drive the same display. The setup screen warns if it is
  installed.

## Setup

1. **Start Shizuku**: Developer options, Wireless debugging on, then **Start via Wireless
   debugging** in Shizuku. With a computer (Shizuku 13.6 dropped the old `start.sh`):
   `adb shell 'P=$(pm path moe.shizuku.privileged.api | head -n1 | cut -d: -f2); $(dirname $P)/lib/arm64/libshizuku.so'`.
   Magic Rear's Shizuku guide, with screenshots and the Xiaomi / HyperOS switches:
   <https://rear.896.ro/en/guides/shizuku/>.
2. **Open Rear Tamagotchi** and work down the setup list on the front screen. Each row opens the
   right screen and ticks itself when done:
   - Shizuku running and allowed;
   - Xiaomi's own rear-screen app out of the way (removed for your user with
     `pm uninstall -k --user 0`, or suspended where HyperOS refuses; it stays on the phone and one
     tap restores it);
   - notification access;
   - no battery restrictions;
   - autostart (HyperOS does not report it, so this row never ticks).
3. Optionally set the weather city, temperature unit and rear brightness, then **Show on back**.
4. Lock the app in recents so "clear all" doesn't close it.

**Shizuku does not survive a reboot without root.** After each reboot, start Shizuku again
(step 1) and the pet comes back on its own, with its save. The app stays running in between as a
foreground service with a watchdog.

## Permissions

`INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE` (status props), `ACCESS_COARSE_LOCATION`
(weather per city, read in the foreground only),
`FOREGROUND_SERVICE` / `FOREGROUND_SERVICE_SPECIAL_USE` (keep-alive; its required notice is kept
out of the shade by not asking for `POST_NOTIFICATIONS`), `RECEIVE_BOOT_COMPLETED`,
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
```

`assembleRelease` produces an unsigned APK unless `KEYSTORE_PATH` is set. Tamaweb is copied into
the APK assets at build time and never edited in place; unavoidable build-time patches are listed
in `web/PATCHES.md`.

## Tested

Unit and build checks run on the development machine. **Testing on a real device is pending**:
this has not yet been confirmed working on a Xiaomi 18 Pro / MAX.

## Credits and licence

- **[Tamaweb](https://github.com/autosam/Tamaweb)** by autosam, the pet, its artwork and logic,
  under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Its licence ships in
  the APK assets. Tamaweb's name and branding are not covered by that licence; see its
  [TERMS_OF_USE.md](https://github.com/autosam/Tamaweb/blob/main/TERMS_OF_USE.md). Because of the
  NonCommercial and ShareAlike terms, this app is for
  non-commercial use and Tamaweb-derived parts stay under the same licence.
- **Magic Rear** by 896kb (<https://gitlab.com/896kb/ai-usage-companion>, MIT): the Shizuku bridge
  and rear-display approach were ported from it. Thanks also to
  [u/Over_Squash3318](https://www.reddit.com/user/Over_Squash3318/) for first getting the panel
  working on the Xiaomi 17 Pro Max.
- Weather data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
- Not affiliated with Xiaomi. No warranty.

The app's own code is MIT, see [LICENSE](LICENSE); Tamaweb is not covered by it.
