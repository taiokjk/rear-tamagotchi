# Wide Game, Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Widen Tamaweb's world from 96x96 to 162x96 art px (engine, menus, phone integration), paint the home room wide, and ship an APK the owner can try before the bulk art.

**Architecture:** Tamaweb is vendored into this repo and edited directly. A pure `PlayArea` module (`{x: 51, width: 111}`) is the single source of truth. `'NN%'` x-positions, wander, spawn and NPC literals resolve against it. Scene backgrounds are 162 wide when the PNG is 162 wide. Otherwise the 96 art is drawn at x 51 and `web/phone/backdrop.js` stretches the edges as today (fallback). The phone layer is re-based on a 162-wide canvas at device x 2.

**Tech Stack:** Vanilla JS (Tamaweb + `web/phone`), node test runner, Kotlin/Gradle (buildSrc, app), Python 3 + PIL 12 (`tools/widen/`), Puppeteer (`/tmp/pp`, system Chrome).

**Spec:** `docs/superpowers/specs/2026-12-09-wide-game-design.md` (phase 1 = "Phasing" item 1; read "Settled after the reviewer read this").

## Global Constraints

- Canvas 162x96 art px at integer scale 6 = 972x576 device px, device x 2..974, y 10..586; height and vertical placement unchanged.
- Old 96 art at art x 51..146; scenery strip art x 0..50 (no pet, NPC, item or tap target); play area art x 51..161 (111 px).
- Pet, NPCs, food, poop, toys, menus never go behind the lenses (device x < 300); the bottom 93 device px take no touches.
- Extensions: only the background's own palette and outline style; no flat matched colour, stretch/smear, mirrored or copy-pasted tiles, no visible seam. Original 96x96 stays pixel-exact at x 51.
- Fixed-layout activities/minigames designed for 96 stay 96 wide, centred in the play area (`PlayArea.x + 7`). Square content (puzzle image, social post canvas) is cropped/centred at 96.
- Process: one helper per task; Sonnet or Haiku only; commit only your own files (never `git add -A`; name paths); commit with `git -c commit.gpgsign=false commit`; Tamaweb is our source, edit freely; no upstream-merge concerns.
- Toolchain: `source .superpowers/sdd/2026-12-08-rear-tamagotchi/env.sh`. Web tests `cd web && npm test`. Kotlin `./gradlew :app:testDebugUnitTest :app:assembleDebug && ./gradlew -p buildSrc test`. Tamaweb has no test suite.
- Phase 1 stops at the owner checkpoint: no bulk painting beyond home variants and `furnishable/house` variants.

## Review Focus

- Save with no `furniture`, or furniture already migrated (flag set): migration must not run twice or throw. (Task 6)
- A furniture item dragged past the play area edge or into the strip: clamped back inside. (Task 6)
- Scene whose PNG is 96 wide: shows at x 51 with the edge fallback and nothing mis-sized. (Tasks 2, 7)
- Scrolling/non-square backgrounds (960 island map, 766x764, 288x96, 240x240): unchanged, not stretched to 162. (Task 2)
- Display other than 976x596 (fallback geometry): layout must not throw; scale >= 1. (Task 7)

## File Structure

- `Tamaweb/` vendored folder (Task 1). `Tamaweb/src/PlayArea.js` new, UMD (`module.exports` under node, `window.PlayArea` in browser), loaded in `Tamaweb/index.html` before `src/Drawer.js`.
- `web/test/play-area.test.js`, `web/test/furniture-migrate.test.js`, extended `geometry.test.js`, `world-model.test.js`, `backdrop.test.js`, `camera-tap.test.js`.
- `tools/widen/` (`palette.py`, `paint_home.py`, `README.md`, `originals/` copies), `tools/widen/shots.js` screenshot script.

---

### Task 1: Vendor Tamaweb into the repo

Verified: `.gitmodules` has only Tamaweb; `git ls-files -s Tamaweb` is mode 160000 at `2905d9e`; `Tamaweb/.git` is a directory (no `.git/modules`). Nothing in the build depends on submodule status: `app/build.gradle.kts:77-98` `syncTamaweb` copies `rootProject.file("Tamaweb")` (excludes `.git*`), and `buildSrc/build.gradle.kts:8` reads `Tamaweb/index.html` by path. Upstream `Tamaweb/.gitignore` ignores `*.pdn`, `scripts`, 5 fonts under `resources/font/`, `Tamaweb.zip`, `node_modules`, `.pm/`, `character - Copy/`; the root `.gitignore` does not.

**Files:**
- Delete: `.gitmodules`; the gitlink `Tamaweb`; `Tamaweb/.git`
- Create: tracked files under `Tamaweb/` (about 983 upstream-tracked files)
- Modify: `web/PATCHES.md:3` (say Tamaweb is vendored and edited directly)

**Interfaces:** Produces: `Tamaweb/` as normal tracked files, same paths and contents.

- [ ] **Step 1:** Record `git -C Tamaweb ls-files > /tmp/tw-files.txt`, and `git -C Tamaweb status --short` (must be empty; if not, stop and report).
- [ ] **Step 2:** `git rm --cached Tamaweb && rm -rf Tamaweb/.git && git rm -f .gitmodules`; `git config --remove-section submodule.Tamaweb` if present.
- [ ] **Step 3:** Stage exactly the files in `/tmp/tw-files.txt` (`sed 's|^|Tamaweb/|' /tmp/tw-files.txt | xargs git add --`). Keep `Tamaweb/.gitignore` so the same files stay ignored.
- [ ] **Step 4:** Verify `git ls-files Tamaweb | wc -l` equals the recorded count, `git submodule status` is empty, and `source env.sh && ./gradlew -p buildSrc test :app:assembleDebug` exits 0.
- [ ] **Step 5:** Edit `web/PATCHES.md:3`; commit `chore: vendor Tamaweb as a normal folder` (paths: `.gitmodules`, `Tamaweb`, `web/PATCHES.md`).

### Task 2: PlayArea module and the engine at 162 wide

**Files:**
- Create: `Tamaweb/src/PlayArea.js`, `web/test/play-area.test.js`
- Modify: `Tamaweb/index.html:95,132` (canvas `width="162"`; line 171 post-canvas stays 96), script tag for `src/PlayArea.js` before `src/Drawer.js`; `Tamaweb/src/Drawer.js:21-24,91-114,322-327` (bounds come from the canvas, now 162; `'NN%'` x resolves through `PlayArea`; y and sizes stay on bounds); `Tamaweb/src/App.js:281-282,346-381,2119-2154`

**Interfaces:**
- Produces (`PlayArea`, constants `X=51`, `WIDTH=111`, `ART=162`, `HEIGHT=96`, `OLD_X=51`, `OLD=96`):
  - `resolveX(v: number|string): number` : `'NN%'` becomes `X + NN/100*WIDTH`; numbers pass through unchanged (absolute art px).
  - `clampX(x, w): number` : keeps `[X, X+WIDTH-w]`.
  - `centreX(w: number): number` : `X + (WIDTH - w)/2`.
  - `bgPlacement(imgW: number, imgH: number): {x, width, wide}` : `imgW === 162` gives `{x: 0, width: 162, wide: true}`; otherwise `{x: 51, width: 96, wide: false}`. Images with imgW/imgH not 1:1 or 162:96 are scrolling and keep their own placement code (`{x: null}` is never used; callers skip).

- [ ] **Step 1: Failing tests** in `play-area.test.js`: `resolveX('0%')===51`, `resolveX('100%')===162`, `resolveX('50%')===106.5`, `resolveX(20)===20`; `clampX(40,16)===51`, `clampX(200,16)===146`; `centreX(96)===58.5`; `bgPlacement(96,96)` is `{x:51,width:96,wide:false}`, `bgPlacement(162,96)` is `{x:0,width:162,wide:true}`.
- [ ] **Step 2:** `cd web && node --test test/play-area.test.js` fails (module missing).
- [ ] **Step 3:** Implement `PlayArea.js`.
- [ ] **Step 4:** Change `index.html` canvases. `App.background` (281-282) width 162, and `setScene`/furnishable background (2119-2154) uses `bgPlacement` to set `x`/`width`. Sky/skyOverlay/skyWeather (346-381): the 96 PNGs are tiled pixel-exact at x 0, 96 and clipped to 162 (rain/snow/overlay patterns); sky colour gradients tile the same way. Note that a 162 tile cannot be made without painting, so tile at natural size and accept seams only in pattern layers, never in the sky body: the sky body is stretched by `drawImage` to the full 162 (it is a smooth gradient, check by screenshot). Drawer `'NN%'` handling uses `PlayArea.resolveX` only for the x axis.
- [ ] **Step 5:** `npm test` passes. Open the page in Puppeteer (Task 11 harness, quick check) and confirm no console errors and the canvas is 162x96.
- [ ] **Step 6:** Commit (`feat(wide): play area module and 162-wide canvas`; named files).

### Task 3: Pet, animals, spawn, mop

**Files:** Modify `Tamaweb/src/Pet.js:1425-1429,1760`, `Tamaweb/src/Animal.js:156-162`, `Tamaweb/src/app/handlers.js:6996-7000` (+ spawn spots where a literal x is set: `:4`, `:6969`, `:7037`, `:7045`), `Tamaweb/src/App.js:2158-2306` (food/poop/toy spawn x), tests in `web/test/play-area.test.js`.

**Interfaces:** Consumes `PlayArea.X/WIDTH/clampX/resolveX`. Produces `Pet.getRandomValidPosition('x')` in `[51, 162-cellSize]`.

- [ ] **Step 1: Failing test:** `PlayArea.clampX(0, 16)===51` and `resolveX('100%') - 16 === 146`, which is the wander bounds the pet code must use (pure arithmetic pinned).
- [ ] **Step 2:** `Pet.js:1427-1428`: wander from `PlayArea.X` to `PlayArea.X + PlayArea.WIDTH - cellSize`. `:1760`: the right target becomes `PlayArea.X + PlayArea.WIDTH - cellSize`, the left target `PlayArea.X` (not 0).
- [ ] **Step 3:** `Animal.js:156-162` bug: Y range uses `drawer.getRelativePositionY(...)` (it uses X today), keeping the same 100/`sceneMinY` percentages.
- [ ] **Step 4:** `handlers.js:6996-6999` mop: width/height 162x96 (covers the wide room), literal `App.pet.x = 0`/`20` at `:4`,`:6969` become `PlayArea.X` / `PlayArea.X + 20`. Mop `x` stays 0 so the strip is wiped too. `'50%'`/`'N%'` strings already resolve through Drawer.
- [ ] **Step 5:** `App.js:2158-2306` and any `random(...)` x literal for food, poop, toys: replace with `PlayArea.X + random(...)` inside the play area.
- [ ] **Step 6:** `npm test` passes; Puppeteer: pet wanders for 60 s, never `x < 51`; commit.

### Task 4: Activities and minigame NPC literals

**Files:** Modify `Tamaweb/src/Activities.js` at the literals found around `3069,3165,3273,3485,3590,3814,3836,4966,5196,5256-5292,5336-5364,5654-5679,5811-5834,7036` (`80 - cellSize`, `120`, `50`, `90 - cellSize`), tiling in `goToActivities` `2552-2725`, `cellSize: bounds.width` at `5397`, `8239`, `Tamaweb/src/app/handlers.js:5925-5968` (post canvas).

**Interfaces:** Consumes `PlayArea`. Rule per literal: a 96-art x position becomes `PlayArea.shift96(x)`; an off-screen entrance/exit becomes the right play-area edge (`PlayArea.X + PlayArea.WIDTH`), so NPCs never appear in the strip.

- [ ] **Step 1:** Define in `PlayArea.js` `shift96(x) = x + 51` (`OLD_X`). Ruling: fixed-layout 96 content stays aligned with the original 96 art at x 51, so it matches both wide and fallback backgrounds; the extra 15 px sit to its right. Test `shift96(0)===51` and `shift96(95)===146`. Add the test and run it red then green.
- [ ] **Step 2:** In `Activities.js` replace each listed literal that is a 96-art x position with `PlayArea.shift96(...)`; each literal that is an off-screen entrance becomes the right play-area edge (`PlayArea.X + PlayArea.WIDTH`). One commit per ~5 call sites is fine; list each changed line in the commit message.
- [ ] **Step 3:** `goToActivities` tiling: tile `activities_base_01.png` by 96 at x 0,96, clipped to 162 (its right tile is the same pattern; the file is a repeating base). Sprite sheets with `cellSize: bounds.width` (`5397`, `8239`): set `cellSize` to 96 and draw centred (`shift96`), unless the sheet is scenery (office/school background): then draw it at x 0 repeated to 162. Decide per sheet by screenshot.
- [ ] **Step 4:** Post canvas (`handlers.js:5925-5968`) stays 96x96; its source background is cropped to `[51,147)` of the wide background when `wide`, otherwise the plain 96 image (use `bgPlacement`).
- [ ] **Step 5:** Puppeteer smoke over 6 activities and 3 minigames (list in Task 11): no console errors, NPCs enter/exit inside `x >= 51`; commit.

### Task 5: Menus confined to the play area

Verified: `styles.css:430` `max-width: 192px`, `:1426` `height: 192px`; DOM menus use `.absolute-fullscreen` over `.screen-wrapper`.

**Files:** Modify `web/phone/rear.css:43-77` (and new vars), `web/phone/geometry.js`, `Tamaweb/styles.css` only if a rule fights `rear.css`.

**Interfaces:** Produces CSS vars `--rear-play-left` (device px / dpr of `2 + 51*scale`), `--rear-play-width` (`111*scale`), used by `.absolute-fullscreen`/menu containers (`left: var(--rear-play-left); width: var(--rear-play-width)`), so every menu covers the play area only and at its current size.

- [ ] **Step 1:** Add the two CSS vars in `geometry.js` `layout` (Task 7 owns the other vars; do this in Task 7 if run together: this task's CSS can land with it). Style the overlay classes to the play area; the lens strip stays free.
- [ ] **Step 2:** Verify in Puppeteer with main menu, feed, shop, settings, inventory, text prompt open: each one's bounding rect has `left >= 308` and `right <= 974`; commit.

### Task 6: Furniture migration and edit clamp

**Files:** Create `Tamaweb/src/FurnitureMigrate.js` (UMD) and `web/test/furniture-migrate.test.js`; modify `Tamaweb/src/App.js:245-246` (load), `:2158-2306` (spawn/edit), `:4342` (save), `Tamaweb/index.html` script tag.

**Interfaces:** Produces `migrateFurniture(data: {furniture?: Array<{x?:number,...}>, furnitureWide?: boolean}): {furniture, furnitureWide:true}`: if `furnitureWide` is true, returns input unchanged (same object contents); otherwise every item's numeric `x` gets `+51` (missing `x` stays missing) and the flag is set. Flag name `furnitureWide` lives in the same save record as `furniture`; `App.js:4342` also writes `furnitureWide: true`.

- [ ] **Step 1: Failing tests:** `[{id:'a',x:10},{id:'b'}]` becomes `x:61` and `b` untouched, flag true; a second call is a no-op (x stays 61); `furniture` undefined returns without throwing and the flag true; `x:'50%'`-style non-number is left as is.
- [ ] **Step 2:** Run red, implement, run green.
- [ ] **Step 3:** Call it in `App.js` load (`:245`) before assigning `ownedFurniture`. The furniture edit mode (`:2158-2306`) clamps dragged `x` with `PlayArea.clampX(x, width)`; new placements default to `PlayArea.centreX(width)`.
- [ ] **Step 4:** `npm test`; commit.

### Task 7: Phone layer re-based (geometry, CSS, backdrop fallback)

**Files:** Modify `web/phone/geometry.js:7-12,57-60` (`GAME` becomes `ART_W=162, ART_H=96`; `scaleFor(g) = max(1, floor(min(g.heightPx/96, g.widthPx/162)))`; layout vars `--rear-game` becomes width `162*scale` plus `--rear-game-h` `96*scale`; `--rear-left` becomes `floor((widthPx - 162*scale)/2)` = 2 at 976; drop `--rear-side-left`), `web/phone/rear.css:43-77` (canvas and wrappers use width `--rear-game`, height `--rear-game-h`; `#phone-side` hidden/removed), `web/phone/backdrop.js` (GAME strips only for scenes where `PlayArea.bgPlacement(...).wide` is false), `web/test/geometry.test.js`, `web/test/backdrop.test.js`.

**Interfaces:** Produces `PhoneWorld.layout` vars: `--rear-left` (2), `--rear-game` (972), `--rear-game-h` (576), `--rear-play-left` (308), `--rear-play-width` (666). Backdrop `plan(g, scale, gameTop, wide)`: when `wide` is true plans only top and bottom bands.

- [ ] **Step 1: Failing tests:** `scaleFor(976x596)===6`; `layout` yields left 2, game 972; at a 800x480 geometry scale is 4 and left `floor((800-648)/2)=76` (no throw, scale>=1); backdrop plan for non-wide at old art x 51 has `left.dstW === 308`, `right.dstX === 308+576`; `wide:true` gives no left/right strips.
- [ ] **Step 2:** Run red; implement; run green.
- [ ] **Step 3:** The old art (non-wide) at art x 51 lands at device `2+306=308` (4 device px right of today's 304). Ruling reason: canvas starts at device x 2, not -2, because a negative start would clip the art's 1st pixel columns and a 4 px shift (< 1 art px) is invisible; the sub-pixel move cannot be perceived and all 96-art coordinates stay integer.
- [ ] **Step 4:** Commit.

### Task 8: Room items, envelope, camera tap in the wide world

**Files:** Modify `web/phone/world-model.js:62-70` (layouts), `web/phone/room.js:190-196,334-348,364`, `web/phone/notice-world.js:12,172-220,300-303`, `web/phone/camera-tap.js`, `web/phone/phone-world.js` if it wires `#phone-side`, tests `world-model.test.js`, `camera-tap.test.js`.

**Interfaces:** `DEFAULT_LAYOUT` coordinates are shifted `+51` for the old items (calendar `[53,2]`, clock `[72,2]`, weather `[72,17]`, thermometer `[89,2]`, camera `[121,4]`); the side-panel items move into the room at `router [129,50]`, `radio [129,66]` (old 78+51), i.e. inside the play area (x 51..161: 129+16 = 145 <= 161). Per-room `LAYOUTS` for `03/07/08` also `+51`. `sideWidthNative()` is deleted, `drawSide` and `#phone-side` removed. Strip art x 0..50 carries no items.

- [ ] **Step 1: Failing tests:** `layoutFor('02.png').camera` equals `[121,4]`; for every room layout every item satisfies `x >= 51 && x + SIZES[k][0] <= 162`; `layoutFor('03.png').camera` equals `[127,2]`.
- [ ] **Step 2:** `camera-tap.js` reads canvas size from `App.drawer`; rework its art-to-device mapping with `--rear-left`, `scale`, `162` (replace `/96`) and re-run `camera-tap.test.js` (update expected device boxes: camera `[121,4]` at scale 6, left 2 gives x `728..836`).
- [ ] **Step 3:** `notice-world.js`: `ENVELOPE.x` 37 becomes `PlayArea.centreX(22)` rounded = `95`; `k = r.width / 162`; the walk target for the carousel stays in device px (lens positions unchanged); pet start/stop use art x converted with `--rear-left`. `room.js:364` flash is 162x96.
- [ ] **Step 4:** `npm test`; Puppeteer check envelope appears at x 95, camera tap hit-test succeeds at device (780, 40); commit.

### Task 9: Widen tooling and the home room (02.png)

**Files:** Create `tools/widen/README.md`, `tools/widen/palette.py` (`extract_palette(img) -> list[(r,g,b)]`, outline colour = darkest frequent), `tools/widen/paint_home.py`, `tools/widen/originals/02.png`; modify `Tamaweb/resources/img/background/house/02.png` (becomes 162x96, old 96x96 at x 51 exactly).

**Interfaces:** `paint_home.py <name>` reads `tools/widen/originals/<name>.png` (96x96 RGBA), writes `Tamaweb/resources/img/background/house/<name>` 162x96: paste original at (51,0); paint columns 0..50 (continue wall/skirting/floor lines at the same rows, add a second window and a shelf in the room's own palette, outline colour only, no mirroring) and 147..161 (continue wall/floor, a door or plant). Palette is extracted from the original and every painted pixel must be in it (script asserts). `PIL` 12.0.0 is available (verified).

- [ ] **Step 1: Check script:** `python3 tools/widen/check.py 02.png`: asserts size 162x96, columns 51..146 equal the original byte for byte, all new pixels in palette, column 50 and 51 / 146 and 147 edge rows continuous (wall line rows equal). Run on current file: fails.
- [ ] **Step 2:** Write `paint_home.py` and generate; check passes.
- [ ] **Step 3:** Screenshot at 976x596 (Task 11 `shots.js home-day`, `home-night`); view it; note anything that fails the anti-goals. Re-iterate the painting up to 3 times.
- [ ] **Step 4:** Commit originals, tools and the PNG. The home object layout (Task 8) must not collide with the new window/shelf art: adjust the strip props if needed.

### Task 10: Home variants 03-10 and house/furnishable (skippable, one commit each)

**Files:** `tools/widen/paint_home.py` per-variant parameters; PNGs `house/03.png ... 10.png`, then `house/furnishable/{02..08,10,c_01,cc_01}.png`; the same checks as Task 9.

- [ ] **Step 1 (per variant, independent):** originals to `tools/widen/originals/`, run the generator with a variant entry, run `check.py`, screenshot, commit `art(wide): home 03` etc.
- [ ] **Step 2:** Any variant not done keeps its 96 art at x 51 with the edge fallback (Task 7); this is the planned phase 1 mismatch. Skipping a variant is allowed; record which were done in `tools/widen/README.md`.

### Task 11: Build, screenshots, APK

**Files:** Create `tools/widen/shots.js` (Puppeteer; bootstrap as in `/tmp/pp/oe-close.js`, fake `window.AndroidPhone`, viewport 976x596 DPR 1, page from `http://localhost:8099/tamaweb/index.html`); update `web/PATCHES.md`.

- [ ] **Step 1:** `source env.sh && ./gradlew :app:testDebugUnitTest :app:assembleDebug && ./gradlew -p buildSrc test`; `cd web && npm test`; all exit 0.
- [ ] **Step 2:** Serve `app/build/generated/tamaweb/assets` on port 8099 and run `shots.js`: home day and night, three activities (park, kitchen, a school/office one), two minigames, menus open (main, feed, shop, text prompt), an envelope plus carousel walk, a camera tap; save to `.superpowers/sdd/2026-12-08-rear-tamagotchi/wide-shots/`. Check each: nothing behind device x < 300 except strip art; no console errors.
- [ ] **Step 3:** `cp app/build/outputs/apk/debug/app-debug.apk ~/Downloads/rear-tamagotchi-debug.apk`; update `web/PATCHES.md` with the widened-engine notes; commit docs only. Tell the owner up front that only the home room is wide; other scenes show the original art at x 51 with edge fallback.
