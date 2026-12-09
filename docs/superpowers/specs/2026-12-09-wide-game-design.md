# Rear Tamagotchi: a widescreen game world

## Intent

The rear display is wide: 976×596 device px. Tamaweb's world is a 96×96 square, scaled 6× and placed right of the camera lenses (device x 304–880). Two attempts to fill the rest of the screen with background were rejected:
- extending the art's edge colours "doesn't look real"
- the owner wants the game itself to be wider, not "background to fake a wide game"

So the world becomes wider: rooms, outdoor scenes, the sky and activities are all drawn across the full width of the display. Tamaweb is now our own source. Edit it freely; future upstream updates do not matter.

## Decisions the owner made

- **The game world spans the full display width.** The room carries on behind and around the camera lenses as real scenery, such as furniture and windows.
- **The pet and anything tappable stay right of the lenses.** The notification carousel around the lenses and the camera shelf item must never clash with the pet, food, poop, toys, NPCs or menus.
- **Backgrounds are redrawn wider in Tamaweb's own pixel style.** Walls, panelling, skirting, windows, shelves, floors, grass, trees and sky continue the real artwork. The extensions are painted pixel by pixel. Start with the home room and the most-seen scenes, then do all the rest.
- **Edit Tamaweb directly.** It is our internal source now.

## Geometry (my call)

- **Canvas:** 162×96 art px at an integer scale of 6×, giving 972×576 device px. It sits at device x 2–974 and y 10–586. The height stays at 96, so the art only needs to grow sideways. The vertical placement is unchanged from today, so the 93 px dead touch band at the bottom maps to the same art rows as now.
- **Where the old art goes:** the old 96 px of art sits at art x 51–146. That is where it shows on screen today, so pixels the owner already knows don't move.
- **Scenery strip:** art x 0–50 (51 px, device x 2–308) is behind and around the lenses. Only background art goes there: no pet, NPCs, items or tap targets.
- **Play area:** art x 51–161 (111 px wide). The pet wanders here, things spawn here, and menus open over it.

  Suggested mechanism, left to the builder: an `App.playArea = {x: 51, width: 111}` that Tamaweb's `'NN%'` x-positions and wander, spawn and NPC targets resolve against. Existing `'50%'` placements then land mid play area without each call being edited. Positions that are deliberately absolute, such as background art at x 0, stay absolute.

## Goals

1. **Engine:** the Tamaweb canvas and `drawer.bounds` become 162×96.
   - Every place that assumes a square of 96 is fixed. The inventory in `docs/superpowers/notes/tamaweb-widen-inventory.md` lists them: `App.js` background size, `Pet.js` playing target, the X/Y mix-up in `Animal.js` valid-Y, the mop in `handlers.js`, and the NPC walk-in literals in `Activities.js`.
   - Mouse and touch mapping already adapt to the canvas size.
2. **Menus and displays** (Tamaweb's DOM UI) cover the play area only, never the lens area. They keep their current size and readability.
3. **Backgrounds:** each scene background is a 162×96 painting with the original 96×96 pixel-exact at x 51. This includes the home rooms, kitchens, bathrooms, other `house/` scenes, `outside/` scenes, and the sky and weather layers. Scene overlays get the same treatment: grime, picture frames, aquarium, online hub front and light rays.
   - The art is made by small generator scripts (Python/PIL, under `tools/widen/`) that paint the extension areas. They may only use the background's own palette and outline style.
   - Each finished image is checked in a 976×596 screenshot.
   - Edit the PNGs in place in `Tamaweb/resources/img/background/`. Keep the originals recoverable through git history or a `tools/widen/originals/` copy, whichever the builder prefers.
4. **Non-square backgrounds:** these are checked individually: the 960×960 island map, the 766×764 image, the 288×96 strip and the 240×240 image. They are widened if they are shown as a fixed full-screen background, and left alone if they already scroll.
5. **Activities and minigames all work in the wide world:**
   - NPC entrances and exits use the play area's edges.
   - Scrolling scenes tile at the new width. `activities_base_01.png` tiles by `bounds.width` today, so it must be 162 wide.
   - Sprite sheets whose `cellSize` is `bounds.width`, such as the office and school ones, get wide frames.
   - Content that is square on purpose is centred in the play area. This covers puzzle images and the social post, which stays a 96×96 canvas and crops the play area.
6. **Home furniture:** saved furniture positions migrate once, shifting by +51 so they stay where they were relative to the room. Furniture editing is clamped to the play area. New placements default there.
7. **Phone integration follows:**
   - The camera shelf item, router (Wi-Fi), radio (signal), calendar, clock, window weather and thermometer are in-room items.
   - Their per-room layouts in `web/phone/world-model.js` shift into the new coordinates. Items now drawn on the side panel (`#phone-side`, right of the old game) move into the room itself, since the room now reaches there.
   - The envelope lands in the play area. The pet's walk to the carousel keeps working: the carousel stays in device px around the lenses.
   - The camera tap area and its exclusion rules keep working.
   - `web/phone/backdrop.js` and the stretched side strips are retired once every scene has wide art. Until then they are the fallback for scenes not yet painted. A scene without wide art must still render correctly, centred at x 51.
   - `web/phone/geometry.js`, `rear.css`, `room.js` and `notice-world.js` drop the `GAME = 96` square assumption.
8. **Night, dim, rain and snow** look right across the full width: the sky layers and overlays are wide.

## Non-goals

- New gameplay, rooms, items or pets.
- Changing the scale or the height of the world.
- Keeping Tamaweb mergeable with upstream.
- Other display sizes beyond keeping the existing fallback geometry working sensibly. The Xiaomi 976×596 panel is the target.

## Anti-goals (a failure even if it technically works)

- Extensions that are flat matched colour, stretched or smeared columns, blurry scaling, or obvious copy-paste tiles of furniture. Any visible seam where the original art meets the extension.
- The pet, an NPC, food, poop or a toy going behind the lenses. A tap target under the lenses, or a menu partly hidden by them.
- Any Tamaweb feature that worked before and is now broken, clipped, off-centre or unreachable: feeding, evolving, playing, minigames, activities, visits, the social post, furniture or shop.
- A camera tap or notification envelope that stops working.

## Constraints

- Android WebView on the Xiaomi rear display, launched and kept alive through Shizuku as today.
- The bottom 93 device px take no touches.
- The camera lenses physically cover roughly device x 0–290. The lens circles are in `LENSES_976` in `web/phone/notice-machine.js`.
- Tamaweb's licence is CC BY-NC-SA 4.0, with separate terms for its name and assets. This is a personal, non-commercial build, and the widened art is a derivative under the same licence.
- The project's process rules still apply:
  - one helper per task, using Sonnet or Haiku
  - commit only your own files
  - Tamaweb edits are committed in the submodule (or the submodule is converted to a vendored folder, the builder's call) with the parent repo pointing at them

## Phasing (my call)

1. **Engine, menus, integration, and the home room painted wide** (all `02`–`10` home variants if quick, otherwise `02`). Build an APK so the owner can feel it on the phone before the bulk of the art.
2. **Remaining backgrounds by how often they're seen:** kitchens and bathrooms, the outside and activities base, park and walkway, then the rest.
3. **A full activity and minigame sweep,** with a screenshot each, fixing anything clipped or misplaced.

## Already done in this round (for context)

Commit `0176a3d`: the notification is a closed envelope again, with a sharp round app-icon seal on it. It opens only when tapped. The full letter's text is about 30% smaller.

## Settled after the reviewer read this

- **New props in the extensions (from the owner's words):** they're allowed. "The room continues as real game scenery (furniture, windows)", and walls, floors, windows, trees and sky "carry on". Examples are a second window, a shelf, a door, more trees or clouds. They must be drawn in the scene's own palette and outline style. Nothing is mirrored or copy-pasted.
- **Art quality (my call):** the bar is the anti-goals above. The owner reviews phase 1's home-room screenshots and APK before the bulk art starts. Their reaction sets the bar for phase 2, so don't paint 70 backgrounds before that checkpoint.
- **Scenes with a centred subject (my call):** these include the aquarium, online hub, fortune teller and battle. Extend the surroundings, such as walls, floor, crowd, water and sky, around the existing centre, and don't move or duplicate the subject.
- **Using the extra 15 px (my call):** the pet's wander range, poop, food and spawn positions use the full 111 px play area. Fixed-layout activities and minigames that were designed for 96 stay 96 wide, centred in the play area, with the wide background behind them. Rework one only if centring looks wrong.
- **Square or asset-limited content (my call):** this covers the puzzle image, the social post, and sprite sheets whose `cellSize` was `bounds.width`.
  - Crop or centre it at 96 by default.
  - Widen a sheet only if its frames are scenery that would otherwise leave a gap. The office and school background sheets are likely in this group.
- **Phase-1 mismatch (my call):** the first APK has wide art for the home room (and as many home variants as are quick). Other scenes temporarily show the original 96 art at x 51, with the old edge-stretch fallback on either side. The owner is told this up front.

## Left to the builder

- How the play area is plumbed: a `%` remap or explicit edits.
- Generator structure and how the palette is extracted.
- Whether the side panel `#phone-side` survives.
- How the furniture migration is flagged in the save.
- Which overlays need repainting and which can be tiled pixel-exact (e.g. rain and snow patterns).
- Test layout: pure logic gets unit tests in `web/test/`, and the art and scenes are checked by screenshot.
