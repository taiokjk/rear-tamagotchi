# Vietnamese language (design)

Date: 2026-12-19. Builds on the earlier designs in this folder; everything there still holds.

## Why

The owner wants the app usable by Vietnamese people. Today every word is English and is written
straight into the code: about 45 strings in the Android app, a handful in `web/phone/`, and roughly
2,000 in the Tamaweb game. The game's pixel font (`PixelColeco`) has no glyphs for 102 Vietnamese
letters, so Vietnamese text cannot even be drawn in the game's style yet.

## Goals

1. **A language choice on the front screen.** The setup app (`MainActivity`) gets a "Language" card
   with two choices: `English` and `Tiếng Việt`.
2. **First launch follows the phone.** With no choice made, the app is Vietnamese when the phone's
   language is Vietnamese and English otherwise. (Owner's decision.)
3. **Vietnamese everywhere.** With Vietnamese chosen, all text the app itself produces is
   Vietnamese:
   - the Android side: setup screen, the typing box, toasts, the launcher label, the viewfinder
     button's description, the keep-alive notice's channel name;
   - the phone layer on the back: the notification letter's buttons, the typing hint, the wall
     calendar's month and weekday;
   - the Tamaweb game: menus, dialogs, popups, speech bubbles, item, food, furniture, room, job,
     skill, mission and achievement names and descriptions, minigame text, canvas text, durations
     and relative times, and the generated chatter and stories.
4. **Pixel-styled, fully accented.** Vietnamese game text uses the same pixel look as English, with
   every accent drawn. Never unaccented "Tieng Viet". (Owner's decision.)
5. **Switching is safe and quick.** Changing the language reloads the game on the back in the new
   language. The pet's save is untouched and works in either language, in either direction.
6. **English is unchanged.** With English chosen the game looks and behaves exactly as today, and
   the translation layer costs nothing at run time.

## Non-goals

- Languages other than English and Vietnamese. (The mechanism should not make a third one hard.)
- Translating what the player typed: the pet's name, animal names, usernames, post text.
- Translating what arrives from outside: notification contents, and names or text from Tamaweb's
  online service (other players' pets and posts).
- Translating randomly generated pet names (`getRandomName`); they are names.
- Translating the README, docs or code comments.
- The pixel-art images that contain lettering (the logo, signs painted into backgrounds).

## Anti-goals (a failure even if it "works")

- A save that breaks, loses items, or behaves differently after switching language. The game keys
  items, foods, rooms and missions by their English names; those keys must never change.
- A player's own text being "translated": a pet named `Park` must stay `Park`.
- Half-drawn Vietnamese: letters replaced by boxes, by a system font in the middle of pixel text,
  or with accents cut off by the line above.
- English mode getting slower, or changing appearance, because of this work.
- Mixed-language screens caused by a sentence being translated in fragments with the wrong word
  order.

## Constraints

- Xiaomi 18 Pro / MAX, minSdk 34, the rear page is a WebView in the `:rear` process.
- No new runtime dependencies in the app or the page. Build-time Python (`fontTools`, already used
  on this machine) is fine for generating the font, and the generated font is committed.
- The rear page is CPU-sensitive (see `web/PATCHES.md`, "frame pipeline"): nothing may run per
  frame, and nothing at all in English mode.
- `web/phone/*.js` files follow the existing pattern: plain scripts, pure logic exported for
  `node --test` (see `web/phone/text-entry.js` and its test), injected through
  `TamawebIndexPatch.PHONE_SCRIPTS`.
- `PixelColeco` is "© Neale Davidson, all rights reserved" freeware. It is not modified; the new
  letters ship as a separate font file (builder's call, below).

## How it works (decided)

### Language setting (Android)

- The choice is Android's per-app language (`LocaleManager.setApplicationLocales`, available from
  API 33). No choice set means "follow the phone", which gives goal 2 for free. A
  `locales_config.xml` (`en`, `vi`) is declared so the system's own per-app language screen lists
  the same two.
- All user-visible Android strings move to `res/values/strings.xml` with Vietnamese in
  `res/values-vi/strings.xml`. The launcher label becomes a string resource; the debug build keeps
  its "(dev)" suffix.
- The card shows the language in effect as selected. Picking one sets the app locale; Android
  recreates the activities, including the rear one, which reloads the page.
- The page learns its language from a new bridge call `AndroidPhone.language()` returning `"vi"` or
  `"en"`: `"vi"` exactly when the rear activity's current locale language is `vi`.

### The game: a display-layer translator, not edited source

The game's English strings are also its data keys and are baked into saves, and they are built by
string interpolation all over 25,000 lines. So the game's source strings are **not** changed.
Instead a translator in `web/phone/` rewrites text **as it is displayed**:

- **Dictionary keyed by the English source text.** Entries are either exact strings or patterns
  with placeholders, e.g. `"Do you want to add {0} {name} to your friends list?"`.
- **Whole sentences, not fragments.** For an element that directly contains text, the translator
  builds a *skeleton*: its text with each child element replaced by a numbered slot (`{0}`, `{1}`,
  …) and whitespace collapsed. The skeleton is looked up; on a match the element's children are
  re-ordered to the translated order (moved, not cloned, so handlers survive). This is what lets
  `<b>NAME</b> will work as <b>JOB</b> for <b>5m</b>` come out in natural Vietnamese order. If the
  skeleton has no entry, each text node is tried on its own; if that has no entry either, the
  English stays (never a blank).
- **Placeholders.** Numbered slots are child elements. Named placeholders capture text: `{name}`
  style captures are kept verbatim (player text); captures marked for translation (builder picks
  the syntax, e.g. `{t:item}`) are looked up in the dictionary themselves (an item name inside a
  sentence); `{n}`-style captures match numbers.
- **Player text is protected.** A text that equals the pet's name, a family or friend pet's name,
  an animal's name or the username is never looked up on its own.
- **Where it hooks.** A `MutationObserver` on the game's DOM (new nodes and changed text), the
  `placeholder`/`title` attributes, the canvas `fillText` call in `Drawer.js`, and
  `App.displayMessageBubble` (which splits its text into one element per letter, so it must be
  translated before the split). Text the translator wrote is remembered so it is not processed
  again.
- **Generated English.** `generateRandomSentence` (pet chatter) gets a Vietnamese word bank, and
  the Markov `StoryGenerator` gets a Vietnamese corpus, both selected at load when the language is
  Vietnamese. `moment` relative times ("3 days ago", "in 2 hours") and month names get a
  Vietnamese locale definition; `humanizeExactDuration`'s `5d 3h 2m` units are translated by
  pattern (`ngày`, `giờ`, `phút`, `giây` abbreviated as the builder sees fit).
- **English mode.** When `AndroidPhone.language()` is not `"vi"` (or there is no bridge), nothing
  is installed: no observer, no hooks, no dictionary lookups, no font change.
- **Misses are visible to developers.** Untranslated texts seen while in Vietnamese are collected
  in a debug list (`PhoneWorld.i18n.misses()`), so coverage can be checked in the browser harness.

### Places the game reads its own text back (builder's calls, from the builder check)

The translator changes displayed text, and a few places in the game read displayed text:

- `Activities.enterDialog` types a line out letter by letter and compares the element's
  `innerHTML` with what it last wrote. The line is translated **before** it is typed (a hook on
  `enterDialog`'s `text` argument), and `.dialog_text` is a no-translate zone for the observer.
- The translator supports no-translate zones in general (inputs, `.dialog_text`, post text and
  other places that show player or online text).
- `App.js` picks the "back" click sound by `textContent === "back"`. The translator keeps that
  working (for example by marking such a button with one of the existing back-sound classes).
- `UI.genericListContainer` titles a Back button from the last clicked button's text; that text
  is already Vietnamese by then and is left alone (a lookup miss on Vietnamese text is silent).
- `App.isSameMenu` compares two live menus, both translated; no change needed.
- Native `confirm()` (one use) and any `alert()`/`prompt()` are wrapped to translate their message.
- Where a small edit to `Tamaweb/src` is the only clean way, it is allowed and is recorded in
  `web/PATCHES.md`, as the existing patches are.

### What "everything" means (definition of done)

Every display string the coverage tool finds in the game source is either covered by a dictionary
entry or listed in the tool's explicit "not display text" allowlist (CSS classes, ids, sound and
image paths, save keys). The target is zero uncovered display strings, including minigames and
rarely seen screens; there is no percentage threshold. `toLocaleString`/`Intl` output, if the game
uses any, is in scope too.

### Switching while the game is running

Android recreates the rear activity, so the page reloads as it does on any restart: the game's own
autosave and the existing save backup apply. A minigame or dialog in progress at that moment is
abandoned, as on any reload. No extra save step is added.

### The font

- A companion font holding only the Vietnamese letters `PixelColeco` lacks, on the same 5-pixel
  grid (200 font units per pixel, 1200 advance), with base shapes taken from `PixelColeco`'s own
  glyphs and accents drawn in the style of its existing `á à â ã`. Generated by a script kept in
  `web/tools/`; the output font is committed under `web/phone/`.
- It joins the game's `Pixel` family through an extra `@font-face` with a `unicode-range`, added
  only in Vietnamese mode, so English rendering cannot change.
- Stacked accents (`ấ ề ẫ ặ`, and their capitals, which the game's uppercase menus use
  constantly) are taller than the font's current ascent. In Vietnamese mode the line spacing of
  pixel text may grow by up to two font pixels to make room; accents must not be clipped or
  collide with the line above. The growth is one global rule on the font faces (an ascent
  override), not per-screen CSS; single-line fixed-height controls are checked in the Chrome
  harness and fixed only where an accent is visibly cut.
- The notification letter and the Android screens use system fonts, which already cover Vietnamese.

### Translation content

- Natural, friendly Vietnamese as used in casual mobile games; informal second person ("bạn").
  Consistent vocabulary: one glossary for recurring terms (hunger, fun, sleep, discipline, gold,
  care rating, life stages, places) used by every dictionary file.
- Brand and proper names stay: `Tamaweb`, `Rear Tamagotchi`, `HyperOS`, `Magic Rear`, `Hubchi`.
- Currency symbols, numbers and icons stay as they are.
- Dictionaries are split into several files by area of the game so they stay reviewable.

## Tests

- Node tests for the translator's pure logic: exact match, patterns, named/number/translated
  captures, slot re-ordering, whitespace collapsing, protected names, fallbacks, miss recording.
- A dictionary check: every pattern compiles; every placeholder used in a translation exists in
  its source; no duplicate keys with different translations; every character used in a translation
  has a glyph (base font or companion font).
- A font check (build-time script or test): every Vietnamese letter, lower and upper case, is
  covered by one of the two fonts.
- Android unit tests: language choice maps to the right locale tags; `language()` reports `vi`
  only for Vietnamese; every string in `values` has a counterpart in `values-vi` with the same
  format arguments.
- A coverage report tool (not a pass/fail test): lists English text found in the game source that
  no dictionary entry covers, to drive the translation work to completion.
- `buildSrc` test updated for the new injected scripts.

## Left to the builder

- File and function names, the placeholder syntax, how dictionaries are split.
- The exact pixel shapes of the accents, within "matches the existing accents and is legible".
- Whether the companion font covers only the missing letters or all accented Vietnamese letters.
- The Vietnamese wording itself, within the tone above.
- How the language card looks, within the existing `Pastel` style (its `segments` control fits).

## Known limits (accepted)

- Text that arrives already composed from Tamaweb's online service stays as it arrives.
- If a future Tamaweb update adds or rewords a string, that string shows in English until a
  dictionary entry is added; nothing breaks.
- On-device behaviour (per-app locale on HyperOS, the rear activity being recreated) can only be
  confirmed on the phone; `tools/device-test.mjs` is not extended in this work unless a phone is
  connected.
