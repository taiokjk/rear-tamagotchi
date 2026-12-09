# Rear Tamagotchi: first-device fixes (design)

Date: 2026-12-09. Follows `2026-12-08-rear-tamagotchi-design.md`; everything there still holds
unless this document changes it.

## Why

The owner installed the first build on the Xiaomi 18 Pro Max and found four problems. Each one
breaks the "pet lives on the back of my phone" feeling: a name can't be typed, the game looks like
a small square floating in black, notifications arrive without the app's logo, and the camera on
the shelf usually opens the game menu instead.

## Goals

1. **Typing works.** Whenever Tamaweb asks for text (naming the pet, an animal, a username, a
   code), the phone's **front** screen shows a text box with the normal keyboard. Done puts the
   text into the game on the back and confirms it; cancel cancels it there.
2. **The game fills the display.** The room's background continues to every edge of the 976x596
   rear display: under and around the cameras on the left, behind the Wi-Fi/signal strip on the
   right, and the thin strips above and below the game square. No black.
3. **Notifications show the sending app's logo**, on the envelope, the flying icon, the carousel
   slot and the full letter.
4. **The camera on the shelf opens the camera reliably**, and a tap meant for it never opens the
   game menu.

## Non-goals

- The pet's play area does not grow. It stays right of the cameras, as now. Only the background
  grows. The pet enters the camera area only to carry an untapped notification to the carousel
  (already built).
- Tamaweb's menus, dialogs and the notification letter keep their current place and size.
- No on-screen keyboard on the back display.
- Tamaweb's source stays unmodified (the `Tamaweb/` submodule). All changes are in `web/phone/`,
  `buildSrc/` and the Android app.

## Anti-goals (would be a failure even if it "works")

- The background extension looks like a smear or stretched photo: visible stripes of furniture,
  of the pet, or of a pillar dragged across the camera area.
- The extension stays bright when the room goes dark at night, or shows a hard seam at the game's
  edge in the normal home room.
- A text box pops up on the front screen without the game asking for one, or two boxes stack up.
- The front text box can send anything into the game other than the text typed (no shell
  strings or extras built from game text).
- The camera tap area is so big that taps meant for the clock, calendar or window misfire.

## Constraints

- Rear display 976x596 device px, lens column x < 300. Game is 96 native px drawn at x 304, scale 6
  (576 px), vertically centred (10 px strips above and below). Bottom 93 px takes no touches.
- Lens circles (photo estimate) live in `web/phone/geometry.js` FALLBACK `lenses`.
- The rear window is in process `:rear`; `NotificationRelay` and `PetService` in the main process.
  They talk by package-scoped broadcasts.
- Privileged starts go through the Shizuku user service as **named actions with fixed
  components** (as `openCamera` does), never arbitrary components or game-supplied strings.
- Tests: Kotlin unit tests (`:app:testDebugUnitTest`), `buildSrc` tests, web `npm test` in `web/`.

## Design

### 1. Front-screen text entry

- **Trigger (page).** A new script in `web/phone/` watches for any text field in the game getting
  focus (a `focusin` on `input` of a text-like type, or `textarea`); in practice this is
  `App.displayPrompt`'s input, which Tamaweb focuses on creation. File, colour, checkbox and
  similar inputs are ignored. It sends one request per field to the app with: a request id, the
  prompt's visible text (plain text, tags stripped, max 120 chars), the current value, the
  placeholder, the input type (text or number) and `maxlength` if set. While waiting, the field
  shows a short hint on the back: "Type on the front screen".
- **App side.** `PhoneBridge` (rear) broadcasts the request to `PetService` (main process), which
  keeps it as the one pending request (a newer request replaces an older one) and asks the Shizuku
  user service to start a new `TextEntryActivity` on display 0 by a named action, the same way the
  camera is opened. No request data travels in the `am start` command; the activity reads the
  pending request from the main process.
- **The front box.** `TextEntryActivity`: a small dialog-style screen showing the prompt text, an
  edit field prefilled with the current value, keyboard open, Done and Cancel. It shows over the
  lock screen and turns the screen on. Number inputs get the number keyboard. Text is limited to
  the field's `maxlength`, else 64 chars, with control characters removed.
- **Result.** Done or Cancel (back counts as Cancel) sends a package-scoped broadcast with the
  request id and the text or "cancelled" to `RearActivity`, which pushes it to the page. The page
  ignores results for a request that is no longer current or a field no longer in the page. On
  Done it sets the field's value, fires `input`/`change`, and if the field is inside a Tamaweb
  prompt presses that prompt's first button that is not a back button (Tamaweb's confirm). On
  Cancel inside a prompt it presses the prompt's back button; outside a prompt it just blurs.
- If the field closes on the back first (the game moved on), the front box closes too.

### 2. Background fills the display

- A full-display backdrop canvas sits behind the game canvas (below everything else: carousel,
  side strip, weather effects, letter), with no pointer events.
- It is painted from the **room's background art** (Tamaweb's `App.background` image), not from
  the finished game frame, so the pet, furniture and our wall items are never smeared. Each side
  is filled by extending a source column of that art outward (left source near x 0, right source
  near x 95), and the top/bottom strips by extending the edge rows, all at the game's scale so
  pixels stay crisp. The builder picks the source columns: the edge column by default, with a
  small per-background override table (like the wall-item layout table in `world-model.js`) for
  backgrounds whose edge column is a pillar or furniture. **Builder's call:** which backgrounds
  need overrides, judged from screenshots.
- It matches the room's brightness: whatever darkening or tint Tamaweb applies to the room at
  night or in dim scenes applies to the extension too (builder finds how Tamaweb does it and
  mirrors it, e.g. by sampling a known wall pixel of the finished frame against the art).
- It repaints when the background image or scene changes and when the room's brightness changes,
  not every frame unless that is cheapest and measured cheap.
- Scenes whose background is not a plain image (or none) fall back to a solid colour sampled from
  the game frame's edge.
- The carousel, router/radio strip and weather effects draw on top of it, as now.

### 3. App logos on notifications

- **Likely cause (to confirm, not assume):** `NotificationRelay` looks the logo up with
  `packageManager.getApplicationIcon(pkg)`. Since Android 11 an app cannot see other installed
  apps without declaring it, so the lookup fails and is only logged. The app label lookup has the
  same problem and falls back to the package name. Confirm from the code and the log line
  `icon for <pkg> not written`.
- **Fix:** look the logo and label up in this order, first that works: the `ApplicationInfo` the
  notification carries (`Notification.EXTRA_BUILDER_APPLICATION_INFO`), then the package manager
  with package visibility granted (add `QUERY_ALL_PACKAGES`; this app is sideloaded, not on Play),
  then the notification's own large or small icon. Raise the stored logo size from 32 to 96 px so
  it is sharp in a 48 px slot.
- A notice only carries an `icon` path once the file exists. The page shows the coloured-letter
  fallback whenever there is no path **or** the image fails to load (envelope, flying icon, slot,
  letter).

### 4. Camera tap

- **Cause (from the code):** the camera checks a press only after Tamaweb's own listeners have
  handled it, and checks only the 18x13 px drawing. Tamaweb opens its menu on its own handling of
  the tap, so the camera loses whenever the two disagree.
- **Fix:** the camera claims the touch **first**. A capture-phase listener on `window` for
  `pointerdown`/`touchstart`/`mousedown` tests the touch against the camera's tap area. On a hit,
  the whole gesture (down, moves, up, click) is stopped before Tamaweb sees it. On release within
  24 device px of the press point the camera opens (with the pet's little jump, as now). A drag
  away cancels it without opening the game menu.
- **Tap area:** the camera's box grown to at least 28x28 game px (about 168 device px, about
  9.5 mm at the rear's ~450 dpi), centred on the camera, clipped to the game area and never
  overlapping another wall item's own box (the clock, calendar, weather, thermometer).
- Only in the home room, only when the camera is shown and no Tamaweb menu or dialog is open.

## Left to the builder

- Names and placement of the new web script(s), as long as `buildSrc`'s script list and its test
  are updated.
- The front box's exact look (it should feel like a normal Android dialog, dark or light theme
  following the system).
- Background source-column overrides (Design 2).

## Verification

- Unit tests for the pure parts: text-field detection and result application, camera tap-area
  sizing and clipping, backdrop source selection, notice icon/label lookup order and sanitising of
  returned text.
- A browser screenshot at 976x596 of the home room by day and by night, with the backdrop, the
  camera tap area outlined, and a carousel with icons and one with a broken icon (letter shown).
- Device checks the owner does (listed in the hand-over): typing a name, the logo of a real
  notification, ten taps on the camera, the look of the extension around the lenses.
