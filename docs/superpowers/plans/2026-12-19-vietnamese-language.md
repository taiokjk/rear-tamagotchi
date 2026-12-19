# Vietnamese Language Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A language choice (English / Tiếng Việt) on the front screen that turns the Android app, the phone layer and the whole Tamaweb game Vietnamese, in the game's pixel style with full accents.

**Architecture:** Android uses per-app locales (`LocaleManager`) with string resources; the rear page asks `AndroidPhone.language()`. In Vietnamese the page loads a display-layer translator (`web/phone/i18n.js`) that rewrites text as it is shown, from dictionaries keyed by the English source text, so game data keys and saves never change. A generated companion font supplies the Vietnamese letters `PixelColeco` lacks.

**Tech Stack:** Kotlin (Android views, Robolectric), plain browser JS (`node --test`), Python 3 + fontTools (font generation, build-time only), Gradle `buildSrc`.

**Spec:** `docs/superpowers/specs/2026-12-19-vietnamese-language-design.md`

## Global Constraints

- English mode: nothing installed at run time. No observer, no hooks, no dictionary or font loaded.
- Game source strings are never edited for translation. Edits to `Tamaweb/src` only where the spec allows, each recorded in `web/PATCHES.md`.
- Nothing runs per frame. Lookups are cached.
- No new runtime dependencies. No em dashes in docs or commit messages (repo style); conventional commit subjects (`feat(i18n): ...`).
- Player text (pet, friend, animal names, username, posts) and online text are never translated.
- A lookup miss leaves the English text; never blank, never throws.
- `web/phone/*.js`: plain scripts; pure logic exported with the `module.exports` / `window.X` pattern of `web/phone/text-entry.js`.
- Brand names stay: `Tamaweb`, `Rear Tamagotchi`, `HyperOS`, `Magic Rear`, `Hubchi`.
- Vietnamese is NFC-normalised, fully accented, informal "bạn".

## Review Focus

1. A pet named like a dictionary key (`Park`, `Yes`, `Back`): shown unchanged everywhere, alone and inside sentences. (Task 2 tests.)
2. A sentence whose captured value contains regex characters or HTML-looking text (`$100`, `a.b*`, `(x)`): matched literally, no exception. (Task 2 tests.)
3. A rapidly updating element (timer, gold counter): no observer feedback loop; a node the translator wrote is not re-processed. (Task 2 tests with a fake observer cycle.)
4. Switching vi to en to vi: page shows the right language each time and English mode has no leftover font or observer. (Task 3 test of `start()` gating; Task 4 `language()` tests.)
5. A stacked-accent capital at the top of a scrolling list or in a one-line button: not clipped. (Task 8 harness screenshots.)

---

## File structure

| File | Responsibility |
|---|---|
| `web/tools/make-vi-font.py` | Generates the companion font and the covered-characters list from `PixelColeco.otf`. |
| `web/phone/PixelVi.ttf` | Generated companion font (committed). |
| `web/phone/i18n/glyphs.js` | Generated: `{ base: "...", vi: "..." }` strings of covered characters, for tests. |
| `web/phone/i18n.js` | Translator: pure core (`createTranslator`), DOM binding, language gate, loader. |
| `web/phone/i18n/vi-glossary.md` | Term glossary every dictionary follows. |
| `web/phone/i18n/vi-core.js` | Phone layer strings, units, moment locale data, chatter word bank, story corpus. |
| `web/phone/i18n/vi-app.js`, `vi-handlers-a.js`, `vi-handlers-b.js`, `vi-activities.js`, `vi-definitions.js`, `vi-misc.js` | Game dictionaries by source file. |
| `web/tools/i18n-coverage.mjs` | Coverage report: game source display strings with no dictionary entry. |
| `web/tools/i18n-not-display.txt` | Allowlist of extracted strings that are not display text. |
| `web/test/i18n.test.js`, `web/test/i18n-dict.test.js` | Translator and dictionary tests. |
| `app/src/main/res/values/strings.xml`, `values-vi/strings.xml`, `xml/locales_config.xml` | Android strings and the per-app language list. |
| `app/src/main/java/lamginx/reartama/data/AppLanguage.kt` | `enum AppLanguage { EN, VI }`: effective language, apply choice. |

---

### Task 1: Companion pixel font

**Files:**
- Create: `web/tools/make-vi-font.py`, `web/phone/PixelVi.ttf`, `web/phone/i18n/glyphs.js`
- Test: `web/test/i18n-dict.test.js` (font coverage part)

**Interfaces:**
- Produces: font family data in `PixelVi.ttf` (upm 2048, advance 1200, 200 units per pixel, same hhea/OS2 metrics as `PixelColeco` except ascent raised by 400). `web/phone/i18n/glyphs.js` exporting `{ base: string, vi: string }` (UMD: `module.exports` and `window.PhoneI18nGlyphs`).

- [ ] **Step 1: Write the failing test** in `web/test/i18n-dict.test.js`: `every Vietnamese letter has a glyph`. Build the 134 letters as: for each base in `a ă â e ê i o ô ơ u ư y`, the base plus its five toned forms (NFC of base + U+0301, U+0300, U+0309, U+0303, U+0323), plus `đ`; lower and upper case. Assert each is in `glyphs.base + glyphs.vi`.
- [ ] **Step 2: Run** `cd web && node --test test/i18n-dict.test.js`. Expected: FAIL, cannot find `../phone/i18n/glyphs.js`.
- [ ] **Step 3: Write `make-vi-font.py`.** Rasterise each needed base glyph of `PixelColeco.otf` to its pixel grid (point-in-contour test at pixel centres, 200-unit cells); compose marks as pixel bitmaps; emit rectangles per pixel run with fontTools `FontBuilder` (TrueType). Mark layout: lower case base is 6 rows, capitals 7; one blank row above the base where height allows; circumflex/breve first, tone mark above or beside it; dot below at rows -2..-1 (one blank row under the baseline); horn in the spacing column at the top right of `o`/`u`. `đ`/`Đ`: copy `ð`-style bar from the base font's `Ð` (U+00D0). Covers every Vietnamese letter missing from the base font. Total ink height must stay within ascent 2400 / descent 400. Writes the font, `glyphs.js`, and a contact-sheet PNG to `/tmp/pixelvi-sheet.png` for eyeballing.
- [ ] **Step 4: Run** `python3 web/tools/make-vi-font.py` then the test. Expected: PASS. Open the contact sheet and check legibility of `ấ ầ ẩ ẫ ậ ắ ằ ẳ ẵ ặ ờ ữ Ấ Ễ Ặ Ợ Đ đ`.
- [ ] **Step 5: Commit** `feat(i18n): companion pixel font for Vietnamese letters`.

### Task 2: Translator core

**Files:**
- Create: `web/phone/i18n.js`
- Test: `web/test/i18n.test.js`

**Interfaces:**
- Produces `createTranslator({ entries, isProtected })` returning:
  - `text(src: string): string | null` : translation of a plain text (exact, then pattern), `null` on miss. Leading/trailing whitespace of `src` is preserved around the result; inner whitespace runs are collapsed for matching.
  - `skeleton(src: string): { out: string, order: number[] } | null` : same for a skeleton holding `{0}`, `{1}`… slots; `order` is the slot order in the translation.
  - `misses(): string[]`, `add(entries: object): void`.
- Entry syntax (keys are English, values Vietnamese): numbered `{0}` child-element slots; `{name}` verbatim capture (any text, non-greedy, never translated); `{t:item}` capture translated through `text()` (kept as is on a miss); `{n}` and `{n2}`…: number capture `[-+]?[\d.,]+%?`. A key with no braces is an exact entry. Matching is case-sensitive first, then exact entries are tried case-insensitively with the result re-cased only when the source is all upper case.
- `isProtected(text)` true means: `text()` returns `null` for that whole text without recording a miss.
- Produces DOM binding `bind(root, translator, { skip })` (browser only): initial pass plus one `MutationObserver` (`childList`, `characterData`, `subtree`, attributes `placeholder`, `title`). For an element with direct non-blank text nodes: build the skeleton from its child nodes (element children become slots; `<br>` becomes the literal token `<br>`), try `skeleton()`, on success rewrite text nodes and move children into the new order; otherwise try `text()` per text node. Nodes inside `skip` selectors, `script`, `style`, `input`, `textarea`, `canvas` are ignored. Each written text node is remembered in a `WeakMap` with the value written; a mutation whose current value equals the remembered one is ignored.

- [ ] **Step 1: Write failing tests** (`web/test/i18n.test.js`), one `test()` each:
  - exact: `{ 'Back': 'Quay lại' }` → `text('Back') === 'Quay lại'`, `text('  Back\n') === '  Quay lại\n'`, `text('Nope') === null` and `misses()` contains `'Nope'`.
  - case: `text('BACK') === 'QUAY LẠI'`; `text('back') === 'Quay lại'`.
  - verbatim capture: `{ 'Searching for "{q}"...': 'Đang tìm "{q}"...' }` with `q = 'a.b*(x) $100'` round-trips literally.
  - number capture: `{ '{n} of {n2} ready': 'Sẵn sàng {n}/{n2}' }` → `text('3 of 4 ready') === 'Sẵn sàng 3/4'`; `text('three of 4 ready') === null`.
  - translated capture: `{ 'You bought {t:item}!': 'Bạn đã mua {t:item}!', 'bread': 'bánh mì' }` → `'Bạn đã mua bánh mì!'`; unknown item stays English inside the Vietnamese sentence.
  - skeleton reorder: `{ '{0} will work as {1} for {2}': '{0} sẽ làm {1} trong {2}', 'Do you want to see {name}\'s {0} based on different {1}?': 'Bạn có muốn xem {0} của {name} dựa trên các {1} khác nhau không?' }` → `skeleton("Do you want to see Bob's {0} based on different {1}?")` gives `out` with `Bob` verbatim and `order` `[0, 1]`.
  - whitespace: a key matches a source with newlines and indentation between words.
  - protected: `isProtected = (t) => t === 'Park'` with `{ 'Park': 'Công viên' }` → `text('Park') === null`, not in `misses()`; `text('Go to Park')` with entry `'Go to {name}'` keeps `Park`.
  - most specific wins: exact entry beats a pattern that also matches; among patterns, the one with more literal characters wins.
  - never throws on `null`, `''`, numbers-only (`'123'` returns `null` and is not a miss), or a 10,000-character string.
  - cache: second identical lookup does not re-run pattern matching (count calls through an injected `onMatchAttempt` counter option).
  - binding with fake nodes (minimal objects with `nodeType`, `childNodes`, `nodeValue`, `insertBefore`): a text node the binder wrote, reported again by the observer callback, causes zero writes.
- [ ] **Step 2: Run** `cd web && node --test test/i18n.test.js`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `createTranslator` and `bind` in `web/phone/i18n.js`. Patterns compile once to anchored regexes with all literal text escaped; index patterns by their first literal word to keep lookups cheap; cache results in a `Map` capped at 2,000 entries.
- [ ] **Step 4: Run** the test. Expected: PASS.
- [ ] **Step 5: Commit** `feat(i18n): display-layer translator core`.

### Task 3: Page wiring, phone layer strings, generated text

**Files:**
- Modify: `web/phone/i18n.js` (gate, loader, hooks), `web/phone/world-model.js:7-8,61-63`, `web/phone/notice-world.js:435-463`, `web/phone/text-entry.js:6,81`, `buildSrc/src/main/kotlin/TamawebIndexPatch.kt:3`, `web/PATCHES.md`
- Create: `web/phone/i18n/vi-core.js`, `web/phone/i18n/vi-glossary.md`
- Test: `web/test/i18n.test.js`, `web/test/world-model.test.js`, `buildSrc/src/test/kotlin/TamawebIndexPatchTest.kt`

**Interfaces:**
- Consumes: `createTranslator`, `bind` (Task 2); `PixelVi.ttf` (Task 1).
- Produces:
  - `PhoneWorld.lang: 'en' | 'vi'`, set by `i18n.js` from `AndroidPhone.language()`; `?lang=vi` in the URL overrides it (desktop harness). `i18n.js` is the first entry of `PHONE_SCRIPTS` after `no-telemetry.js`.
  - `PhoneWorld.t(src: string): string` : translation or `src`; identity in English. Used by phone-layer files.
  - `PhoneWorld.i18n = { add(entries), misses(), ready: Promise }`; dictionary files call `PhoneWorld.i18n.add({...})`. `vi-core.js` may also set `PhoneWorld.i18n.data = { momentLocale, wordBank, story, storyStartingWords, storyForbiddenEndWords }`.
  - `DICTIONARIES = ['vi-core.js', 'vi-app.js', 'vi-handlers-a.js', 'vi-handlers-b.js', 'vi-activities.js', 'vi-definitions.js', 'vi-misc.js']`, loaded in order from `../phone/i18n/` only when `lang === 'vi'`.
  - `WorldModel.calendarText(date, lang)` : Vietnamese months `TH1`…`TH12`, weekdays `CN, T2, T3, T4, T5, T6, T7`.

- [ ] **Step 1: Write failing tests.** `world-model.test.js`: `calendarText(new Date(2026, 11, 19), 'vi')` deep-equals `{ day: '19', month: 'TH12', weekday: 'T7' }`; a Sunday gives `CN`; without `lang` the English result is unchanged. `i18n.test.js`: `detectLanguage({ bridge: { language: () => 'vi' }, search: '' }) === 'vi'`; bridge throwing or absent gives `'en'`; `search: '?lang=vi'` gives `'vi'`; any other value gives `'en'`. `start({ lang: 'en', ... })` calls none of the injected `loadScript`, `observe`, `addFont` functions. `TamawebIndexPatchTest`: `PHONE_SCRIPTS[1] == "i18n.js"`.
- [ ] **Step 2: Run** `cd web && npm test` and `./gradlew -p buildSrc test`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** In `i18n.js` `start()` for `vi`: set `document.documentElement.lang = 'vi'`; add a `<style>` with `@font-face { font-family: 'Pixel'; src: url('../phone/PixelVi.ttf'); unicode-range: <ranges of glyphs.vi> }` and an ascent override so the taller accents fit; load dictionaries; then `bind(document.body, translator, { skip: ['.dialog_text', '.post-text', '.notice-letter', '[data-i18n-skip]'] })` (confirm the selectors against the live DOM). `isProtected` reads, at call time and guarded with `try`, `App.petDefinition.name`, its `friends` and family names, `App.animals` names and `App.userName`. Hooks, vi only: wrap `App.displayMessageBubble(content, ...)` and `Activities.enterDialog(def, text)` to translate their text argument first; wrap `CanvasRenderingContext2D.prototype.fillText` for string arguments; wrap `window.confirm/alert/prompt` messages; when a translated element's source text is exactly `back` (any case) add class `back-btn`-equivalent from `backSoundClassNames` in `App.js`; replace the contents of `wordBank` arrays in place; set `STORIES.a0` from the Vietnamese corpus via `new StoryGenerator().loadRaw(text)` + `serialize()` and patch `StoryGenerator.prototype.deserialize` to set Vietnamese `startingWords`/`forbiddenEndWords`; `moment.defineLocale('vi', data)` + `moment.locale('vi')`. Phone layer: `notice-world.js` buttons and aria labels, `text-entry.js` hint go through `PhoneWorld.t`; `room.js` passes `PhoneWorld.lang` to `calendarText`.
- [ ] **Step 4: Write `vi-glossary.md`** (term table: stats, currencies, life stages, places, common verbs and buttons) and `vi-core.js` (phone layer strings, duration units `{n}d {n2}h` patterns, moment locale, word bank of comparable size to the English one, a story corpus of at least 1,500 Vietnamese words in the first person like the original).
- [ ] **Step 5: Run** both test suites. Expected: PASS. Add the PATCHES.md section "Vietnamese (display-layer translation)".
- [ ] **Step 6: Commit** `feat(i18n): load the translator and Vietnamese core on the rear page`.

### Task 4: Android language setting and strings

**Files:**
- Create: `app/src/main/res/values/strings.xml`, `app/src/main/res/values-vi/strings.xml`, `app/src/main/res/xml/locales_config.xml`, `app/src/main/java/lamginx/reartama/data/AppLanguage.kt`
- Modify: `app/src/main/AndroidManifest.xml` (label, `android:localeConfig`, rear activity `configChanges` + `locale|layoutDirection`), `app/build.gradle.kts` (label placeholder to resource; debug `resValue`/overlay for "(dev)"), `ui/MainActivity.kt`, `ui/Setup.kt`, `ui/TextEntryActivity.kt:115-136`, `ui/Previews.kt:161`, `service/PetService.kt:560-569`, `service/ViewfinderButton.kt:93`, `rear/PhoneBridge.kt`, `rear/RearActivity.kt:567` (reload the page when the language changed)
- Test: `app/src/test/java/lamginx/reartama/data/AppLanguageTest.kt`, `app/src/test/java/lamginx/reartama/ui/StringsTest.kt`, `app/src/test/java/lamginx/reartama/ui/SetupTest.kt`

**Interfaces:**
- Produces:
  - `enum class AppLanguage(val tag: String) { EN("en"), VI("vi") }` with `companion fun of(locale: java.util.Locale): AppLanguage` (`VI` iff `locale.language == "vi"`), `fun effective(context: Context): AppLanguage` (from `context.resources.configuration.locales[0]`), `fun apply(context: Context, language: AppLanguage)` (`LocaleManager.applicationLocales = LocaleList.forLanguageTags(tag)`).
  - `@JavascriptInterface fun language(): String` on `PhoneBridge` returning `AppLanguage.effective(context).tag`.
  - `Setup.steps(context)` reads titles and reasons from resources.
  - String names: `app_name`, `setup_*`, `status_*`, `weather_*`, `back_*`, `viewfinder_*`, `language_title`, `language_english` (`English`), `language_vietnamese` (`Tiếng Việt`, same in both files), `text_entry_*`, `toast_*`. `ready_count` uses `%1$d`/`%2$d`.

- [ ] **Step 1: Write failing tests.** `AppLanguageTest`: `of(Locale("vi", "VN")) == VI`, `of(Locale.ENGLISH) == EN`, `of(Locale.FRENCH) == EN`; with Robolectric `@Config(qualifiers = "vi")`, `effective(context) == VI` and `PhoneBridge(...).language() == "vi"`; default qualifiers give `"en"`. `StringsTest` (Robolectric): every string name in `R.string` resolves under `vi` to a value different from the `en` one, except an allowlist (`app_name`, `language_english`, `language_vietnamese`, unit-only strings); for every string, the multiset of format specifiers (`%1$d`, `%1$s`…) is equal in both languages. `SetupTest`: under `@Config(qualifiers = "vi")`, `Setup.steps(context).first().title == "Hiển thị trên các ứng dụng khác"`.
- [ ] **Step 2: Run** `./gradlew :app:testDebugUnitTest --tests '*AppLanguageTest' --tests '*StringsTest' --tests '*SetupTest'`. Expected: FAIL (unresolved references).
- [ ] **Step 3: Implement.** Move every user-visible literal to resources (both files). Add the Language card to `MainActivity.render()` directly under the header: `ui.card(ui.surface, getString(R.string.language_title))` holding `ui.segments(listOf(EN to "English", VI to "Tiếng Việt"), AppLanguage.effective(this)) { AppLanguage.apply(this, it) }`. `RearActivity.onConfigurationChanged`: remember the last `AppLanguage`; when it changes, reload the web view. Keep `Log` messages English.
- [ ] **Step 4: Run** `./gradlew :app:testDebugUnitTest :app:assembleDebug`. Expected: all tests pass (211 existing plus new), build succeeds.
- [ ] **Step 5: Commit** `feat(app): language choice and Vietnamese strings on the front screen`.

### Task 5: Coverage tool

**Files:**
- Create: `web/tools/i18n-coverage.mjs`, `web/tools/i18n-not-display.txt`
- Test: `web/test/i18n-dict.test.js` (extractor unit tests)

**Interfaces:**
- Consumes: dictionary files (each must be loadable in node with a stub `PhoneWorld.i18n.add`).
- Produces: `node web/tools/i18n-coverage.mjs [--file Activities.js] [--json]` printing, per game source file, each extracted display fragment with no covering entry, with its line number, and a total. Exit code 0 always. Exports `extractLiterals(source)` and `fragmentsOf(literal)`.
  - `extractLiterals`: a tokenizer for `'…'`, `"…"` and template literals (nested `${}` handled, comments and regex literals skipped), returning `{ text, line }` with `${…}` replaced by `\u0001`.
  - `fragmentsOf`: strips tags, splits on tags and `\u0001`, trims, keeps fragments with at least one letter run of 2+ and either a space or a capital first letter; drops paths, CSS-like tokens, and allowlisted strings.
  - Covered means: the fragment, whitespace-collapsed, is a substring of some dictionary key with placeholders removed, case-insensitively.

- [ ] **Step 1: Write failing tests**: `extractLiterals` on a snippet with a nested template, an escaped quote, a `//` comment containing a quote, and a regex literal returns exactly the expected texts and lines; `fragmentsOf('<b>${x}</b> has attended all of their classes today!<br><br>Come back tomorrow')` returns the two sentences.
- [ ] **Step 2: Run** the test. Expected: FAIL.
- [ ] **Step 3: Implement**, then run the tool once and seed `i18n-not-display.txt` with the non-display strings it reports (classes, ids, event names, save keys).
- [ ] **Step 4: Run** tests. Expected: PASS.
- [ ] **Step 5: Commit** `chore(i18n): coverage report for game text`.

### Task 6: Game dictionaries

**Files:**
- Create: `web/phone/i18n/vi-app.js` (`App.js`, `UiHelper.js`, `Main.js`, `index.html`), `vi-handlers-a.js` (`app/handlers.js` lines 1-3600), `vi-handlers-b.js` (`app/handlers.js` 3601-end, `app/scene.js`), `vi-activities.js` (`Activities.js`), `vi-definitions.js` (`Definitions.js`), `vi-misc.js` (`Missions.js`, `Pet.js`, `PetDefinition.js`, `Object2d.js`, `Drawer.js`, `Animal.js`, `Plant.js`, `Prefab.js`)
- Test: `web/test/i18n-dict.test.js`

**Interfaces:**
- Consumes: entry syntax (Task 2), glossary (Task 3), coverage tool (Task 5).
- Produces: each file is `PhoneWorld.i18n.add({ 'English': 'Tiếng Việt', … });` and nothing else.

- [ ] **Step 1: Write the dictionary tests** (run over every `web/phone/i18n/vi-*.js`): every key compiles through `createTranslator`; every placeholder in a value appears in its key and every numbered slot of the key appears in the value; no key equals its value unless it is in a small `SAME_OK` list (brand names, `OK`); the same key in two files has the same value; every character of every value is in `glyphs.base + glyphs.vi` or is whitespace; values are NFC.
- [ ] **Step 2: Translate**, one file per worker in parallel, each following the glossary. Rules: write keys as the runtime skeleton sees them (child elements as `{0}`…, interpolated player text as `{name}`, interpolated game terms as `{t:x}`, numbers as `{n}`); item, food, furniture and room names that the game shows from definition keys get exact lower-case entries; each worker runs `node web/tools/i18n-coverage.mjs --file <its source>` until it reports zero uncovered fragments or only allowlisted ones, and runs the dictionary tests.
- [ ] **Step 3: Run** `cd web && npm test` and the full coverage report. Expected: tests PASS; coverage total 0.
- [ ] **Step 4: Commit** `feat(i18n): Vietnamese dictionaries for the game`.

### Task 7: Chrome harness check and fixes

**Files:**
- Create: `tools/i18n-shots.js` (Puppeteer walk in Vietnamese, modelled on `tools/widen/shots.js`)
- Modify: dictionaries, `web/phone/i18n.js`, `web/phone/rear.css` as findings require

- [ ] **Step 1:** `./gradlew :app:syncTamaweb`, serve `app/build/generated/tamaweb/assets` on `:8099`, open `tamaweb/index.html?lang=vi` with the stub `AndroidPhone`.
- [ ] **Step 2:** Walk: main menu and every first-level menu, stats, food, shop, settings (all sub-pages), activity list, each outside place, a job confirm, a minigame start and end screen, mission list, the letter writer, a speech bubble, a dialog. After each, record `PhoneWorld.i18n.misses()` and take a screenshot.
- [ ] **Step 3:** Fix every miss (add or correct entries; fix skeleton shapes). Check screenshots for clipped accents, overflowing buttons and mixed-language sentences; fix with CSS scoped to `html[lang="vi"]` in `rear.css`.
- [ ] **Step 4:** Reload with `?lang=en` (and with no bridge): assert no `PixelVi` font request, no observer (`PhoneWorld.i18n.active === false`), screenshots identical to before this work for the home scene and main menu.
- [ ] **Step 5: Commit** `fix(i18n): harness findings`.

### Task 8: Docs and final verification

**Files:**
- Modify: `README.md` (a "Language" line under "What the room shows" and in Setup; test counts), `web/PATCHES.md`

- [ ] **Step 1:** Update docs.
- [ ] **Step 2: Run everything:** `./gradlew :app:testDebugUnitTest :app:assembleDebug`, `./gradlew -p buildSrc test`, `(cd web && npm test)`, `node web/tools/i18n-coverage.mjs`. Expected: all pass; coverage 0.
- [ ] **Step 3: Commit** `docs: Vietnamese language`.
