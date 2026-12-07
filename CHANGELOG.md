# Changelog

## 0.7.2 (December 2026)

- **A crash with 1-pixel pictures**: `pygame.transform.smoothscale` can read past the end of a picture 1 pixel
  high (Tape Deck crashed on the Brick with a 1 x 1 cover). New `brick_ui.smooth.smoothscale(surface, size,
  dest=None)` stretches a picture under 2 px either way to at least 2 x 2 with plain scale first, then
  smoothscales. All 22 calls in brick-ui (and the gallery tool's 2) use it, and a test fails on any direct call.

## 0.7.1 (December 2026)

- `parts.picture_grid`: a name too wide for its tile goes on two lines, broken at spaces, instead of being cut
  with "..." (Tape Deck's tape picker: at 5 x 4 a dot-matrix tile holds about 8 letters a line). When any name
  needs two lines, every tile keeps room for two, so the pictures stay one size (smaller: the second line comes
  off the picture). "..." is left only for a single word too wide for the tile.

## 0.7.0 (December 2026)

- **A grid of pictures to pick from** (Tape Deck's tape picker): `parts.Pic(label, image=None, picture="",
  colour=AMBER, data=None)` and `parts.picture_grid(p, pics, sel, cols=6, rows=3, top=TOP, bottom=BOTTOM, t=0.0)`.
  Each tile is a picture (true colours) or a line picture, its name small under it; the chosen tile is edged in
  its colour; "1 of 3" bottom right when there is more than one page. `parts.grid_move(sel, n, cols, button)`
  moves the choice with the D-pad. New gallery shot: `grid`.

## 0.6.2 (December 2026)

- **A bigger, clearer VFD mesh, and a MESH setting** (Chris on the Brick: the 3 px hex mesh was hard to see).
  Two meshes, both with a darker wire (15% of the light through it, was 30%): **Bold**, 6 px between holes (twice
  the old size, the default: "it stands out the most"), and **Fine**, 4.5 px. Chosen from mock-ups at 3, 4.5 and
  6 px on the Brick.
- The MESH is a shared setting like LOOK: saved in the shared file (`"mesh"`) and kept per app with "This app
  only". New `settings.shown(display)` gives the shared rows with a MESH row (only while the look is VFD, after
  DIMMER), and `settings.press_row(display, name, button)` changes one by name. `settings.rows()`, `ROWS` and
  `settings.press(display, index, button)` still give and press the four fixed rows, so apps that press rows by
  index (FM-1) keep working unchanged; move to `shown()` and `press_row()` to offer MESH
  (`examples/settings_screen.py` and the cookbook do).
- `looks.make(..., mesh=)`, `Vfd(..., mesh=)`, `looks.vfd.MESHES`, `MESH`, `MESH_TITLES`, `mesh_name()`; the mesh
  helpers take the mesh by name. A new MESH is a new look object (`Settings.apply()`), as a new LOOK is.
- The native core's self-check runs at both meshes; the C finish costs the same at any mesh size.
- `MESH_PITCH` and `MESH_WIRE` are gone (each mesh has its own, in `MESHES`).

## 0.6.1 (December 2026)

- `parts.settings(..., bottom=)`: where the rows must end, for an app that draws something under them (Tape
  Deck's mini bar). The rows close up to fit (no closer than `SETTING_STEP_MIN`); on a dot grid, rows that do not
  all fit above it with their help show only the chosen row's. The default, `BOTTOM`, changes nothing.

## 0.6.0 (December 2026)

- **Native core** (`brick_ui.native`, [docs/native.md](docs/native.md)): the looks' pixel work in C, one small
  library a machine (`brick_ui/native/_bui_native-<machine>.so`), loaded with ctypes. First: the VFD finish on the
  software path, in two passes over the frame instead of about eight (Brick: 34 ms to 20 ms a whole frame on one
  core; at the 30 cap a VFD screen now holds 30 frames a second). Partial finishes on the C path come out exactly as
  whole ones. The C glow is the reference: within 8 of 255 of the pygame one, about 1 on average.
- Pure-Python fallback wherever there is no library, or a look's one-time self-check fails;
  `native.status()` says which path is in use and it is logged once. `BRICK_UI_NATIVE` picks a file or `none`.
- Libraries shipped for aarch64 (the Brick), armv7hf and x86_64 (Linux and Windows), built by
  `tools/build_native.sh` with zig 0.17.0; a one-line build for other hardware in the README.
- One thread by default; the Pacer tells the native core when a moving frame was late, and only then does it use
  two (the Brick's cores share one clock, so more threads cost battery).
- `tools/sync.py` copies the native core's source and libraries into an app's pinned copy.

## 0.5.2 (December 2026)

- The shared settings help lines fit in dot-matrix (they ran off the right edge at 5 px dots): shorter LOOK and
  "This app only" help, and `parts.settings` fits any help line to the width. A test checks no text on any gallery
  screen goes past the screen's edge, in every look (the readouts screen's size 8 line did too).
- Filled chips on a dot grid draw their word with its dots fully off, as the inverse bar does (they were unlit
  dots on a lit chip, and looked muddy on a chosen item row). `Painter.text(..., shown=)` draws a colour past the
  look.
- `Painter.chosen()` says how its marks end: `p.fill()`, `p.box()` or `p.finish()`. Clearing the surface
  yourself leaves them, and the next frame's text near them is drawn as on the bar (Tape Deck).

## 0.5.1 (December 2026)

- Dot-matrix item cards: name, maker, chips, what it does, count and link are each a dot clear of the next. The
  card used plain steps (14 and 21 px letters), and the dot letters (35 and 25 px) ran into each other (FM-1's
  Discover screen).
- The now-playing screen is gone from the gallery, the docs and `llms.txt`, with `examples/playing_screen.py`
  and its cookbook recipe: no app used it. `tools/bench.py` still draws it as the `playing` load, so old numbers
  still compare.

## 0.5.0 (December 2026)

- **Dot-matrix reads as dots on the Brick**: one dot every 5 px (204 x 153, was 4 px and 256 x 192), each a hard
  4 px square with a 1 px dark gap (half-lit corners), and no glow. On the Brick's 400 ppi screen the old soft,
  glowing 4 px dots ran together into flat blue. Chosen from mock-ups at 4, 5 and 6 px; `DotMatrix(pitch=4)`
  still takes 4 px. 6 px is not offered (`ValueError`, as for 3): the layouts assume letters no taller than 5 px
  dots, and at 6 px text ran into text on five gallery screens. Every whole dot is used (256 x 192 at
  4 px, 204 x 153 at 5); the few px past the last whole dot (right and bottom) are gap.
- **Everything on whole dots**: on a dot grid the Painter draws lines, `lines`, box edges, outlined polygons and
  rings as whole dots (Bresenham and midpoint circles on the grid, at least one dot thick), boxes from dot edge to
  dot edge, and `dots.dot` as the display's own dot. The look takes one pixel from the middle of each dot (no
  averaging), so nothing is half lit.
- **Letters on the grid**: sizes 2 and 3 use the 3 x 5 alphabet (20 px a letter, 25 px tall at 5 px); sizes 4 and
  up the 5 x 7 one with each pixel `max(1, round(size / grid))` dots square (`pixelfont.dots_a_pixel`). Text is
  bigger than in plain, so long lines are cut sooner. Button hints keep whole-dot gaps.
- **Cheaper**: the finish no longer halves the frame, smooths it or adds a glow. On a PC the dot-matrix finish of
  a whole frame went from 1.0 to 0.6 ms (median). On the Brick (CPU path, `tools/bench.py --headless`, median of
  two rounds) the finish of a whole frame went from about 31 to 18.5 ms and a whole frame from 36 to 39 ms down to
  26 to 30 ms (list, home, playing); all moving with `"auto"` from 41.4 to 33.8 ms. `"auto"` frames that change
  little cost about the same as before (still 7.8 to 10.2, scrolling 22.0 to 25.6, progress bar 15.6 to 19.3 ms:
  the check, not the finish, and noisy). The GPU path was not timed on the Brick.
- Partial frames work with a screen that is not whole dots: `Look.partial_ok(w, h)`.
- GPU: the dot-matrix finish takes the dots by nearest pixels, as the CPU does.
- **The chosen thing without an edge** (Chris on the Brick: the edge round FM-1's chosen menu item covered letters).
  `Painter.chosen()` marks the chosen row, item or key; `parts` (home, list rows, settings, menu, item rows and
  cards) and the keyboard use it. Plain and VFD draw the edge as before. Dot-matrix draws none: the chosen thing
  is a fully lit bar with its letters' dots fully off and a dot of bar round every line of text (mark
  `"inverse"`, the default, Chris's pick; the bar grows to keep that dot). Off is new: as dark as the gaps, below
  unlit, so the letters read; screens draw unlit a little above 0 (`DotMatrix.unlit_drawn()`). Or
  `DotMatrix(mark="bright")`: three steps of text (chosen and the accent fully lit, white text 80%, dim text 60%)
  and the chosen text lights fully. No edge or rule
  comes within a dot of text on any gallery screen (a test checks): chips on a dot grid lose their edge (outlined)
  or grow a dot round the word (filled, whose letters were cut before), notes move a dot clear of the hints' rule,
  and a card's foot a dot clear of its edge. Lines of small text in cards, open item rows and the keyboard's
  results are a dot apart on a dot grid (`parts.line_step`); they touched before.
- **Settings on a dot grid**: rows are laid out from the dot letters' real heights, a dot between name and help;
  the chosen bar holds the help line too (inverse, a dot round both) and never reaches the next row (with eight
  settings it turned the next one inverse too). When every help line cannot fit (more than eight rows), only the
  chosen row shows its help.
- `parts.cell_map` on a dot grid: cells and gaps of whole dots (they came out uneven), and the legend wraps
  instead of running off the screen.
- Item rows on a dot grid take their layout from the dot letters' heights (`parts.row_heights`: 125 and 215 px
  at 5 px dots): the chips no longer cover the maker line's last dots, and the count, its word and the trend on
  the right stay a dot apart.
- The step trail's underline sits a dot under the dot letters (it covered their last row).
- A chosen card or item row in dot-matrix has its edge lit in its colour (a dot clear of its text), so it shows
  even when its name is already fully lit.
- `Painter.box()` ends the chosen mark of a row it covers, so a toast's lines over the chosen row are not drawn
  as the inverse bar's (off) letters.
- The keyboard's long input keeps as much of its end as fits (dot letters are wider; the cursor was cut off).
- **Text draws faster in every look**: the Painter keeps pixel letters colour-keyed and run-length coded instead of
  with per-pixel alpha (the same pixels; a line of big letters blits about 7 times faster on a PC). On the Brick
  the bigger dot-matrix letters had made drawing a frame about 3 ms dearer.
- The GPU path forgets the frame's chosen marks when it shows it (it does not call `Painter.finish()`).
## 0.4.4 (December 2026)

- **`changed="auto"` gives up sooner on moving frames**: once the band checksums show that more than half the frame
  changed (grown by the look's reach), the frame is finished whole the normal way, straight away: no column diff,
  no copy of the frame, and VFD and dot-matrix stop keeping their partial layers (`look.rest()`). Before, such a
  frame was finished whole in partial mode (the VFD glow redone every frame, and the layers and the frame copied),
  which on the Brick cost up to twice a whole finish. Now a moving frame costs a whole finish plus the check. The
  next frame that changes little is finished whole once more (to build the layers again), then partial or skipped.
  Moving frames keep the normal VFD glow lag (redone every third frame), as without `"auto"`; still and partly
  changed frames stay pixel for pixel the same as a whole finish. `p.moving` says the last frame was one.
  On the Brick, a list moving every frame: VFD 34.8 ms (0.4.3: 82.6, whole 28.8), dot-matrix 47.2 (70.4, whole 39.2).
- **A whole `finish()` after `"auto"` frames** (an app that finishes whole when most of the screen moves and with
  `"auto"` otherwise, like FM-1) no longer stays in partial mode: unless the Painter was made with `partial=True`,
  the look drops its kept layers first, so the whole finish costs what it costs without `"auto"` (in 0.4.3 about
  1.5 times that for VFD). The VFD glow is redone on that frame.
- With `partial=True`, an `"auto"` frame that changes most of the frame still keeps the layers, so a
  `finish(changed)` after it stays exact.
- Looks: `rest()` drops the layers kept for partial finishes.
- The still-frame check costs 3 to 5 ms a frame on the Brick (the checksums, about 3.3 ms, plus the bookkeeping),
  not 3.5 ms as the docs said.
- **Bench**: an `auto-shift` screen, a list that moves a few px every frame (all of it changes).

## 0.4.3 (December 2026)

- **`changed="auto"`** (opt-in): `p.finish("auto")` and `screen.show(p, "auto")` for apps that draw the whole frame
  each time. The Painter keeps a checksum per band of 16 rows (`areas.sums`), finds the bands that changed, and
  sends only those to the GPU; on the CPU, VFD and dot-matrix also find the changed columns (`areas.diff`) and
  finish only them, unless that would redo more than half the frame. Nothing changed: no finish and no flip or
  present, and `finish()` / `show()` return `False`. The check costs about 3.5 ms a frame on the Brick: worth it
  for mostly still screens (still frames save 7 to 27 ms), not for constant scrolling (Brick table in
  `speed-and-battery.md`). Pixel for pixel the same as a whole
  finish (tests check every look at DIMMER 4 and 1). A new look, COLOUR or DIMMER, or a new size, is finished
  whole by itself. Things on top that move or change also show a frame; `p.changed_on_top()` for a picture redrawn
  in place.
- Looks: `can_redo(size)` says whether a partial finish will redo only what the rects affect.
- **Bench**: `auto-idle`, `auto-scroll` and `auto-progress` screens, FM-1-like, drawn whole and passed as `"auto"`.
- **Docs**: a cookbook recipe, `changed="auto"` in `speed-and-battery.md`, the API reference, `llms.txt` and the
  LLM guide.

## 0.4.2 (December 2026)

- **Live pictures**: `brick_ui.LivePicture` shows a small picture that changes every frame (a device's screen
  streamed over USB, like the FM-1's 240 x 240) scaled up by a whole number with nearest pixels, on top of the look.
  The app keeps the picture and updates it in place, then each frame calls `live.changed(rects)` and
  `live.draw(p, box)`. No copy of the whole picture and no picture cache entry a frame. Software path: only the
  changed rects are dimmed (at the small size) and scaled into one kept big surface, and only those, plus what the
  look's partial finish wrote over the box, are put on the frame. GPU path: one kept texture, updated only in the
  changed rects, merged into at most two uploads a frame, dimmed by its colour mod and scaled by the GPU. It works
  with partial frames: its box need not be in `changed`, and when it stops showing the Painter puts the look back
  under it.
- Looks: `REACH` (how far past its cells a partial finish writes), `redone` and `written(bounds)` (where the last
  finish wrote on the frame), so things on top are put back only there.
- New example `examples/live_screen.py`, a cookbook recipe, a pictures.md section, and `tools/bench.py --live`
  (the old stand-in against `LivePicture`).

## 0.4.1 (December 2026)

- **Partial frames on the CPU path**: `p.finish(changed=[rects])`, `screen.show(p, changed)` on the software path
  and `look.finish(s, changed)` redo only what the changed rects affect. VFD and dot-matrix keep their layers
  between frames (the frame as drawn, the frame through the mesh or the dot grid, the small glows), bring them up
  to date under each rect and rebuild the finished pixels in the rect grown by the glow's reach. The result is the
  same as finishing the whole frame, pixel for pixel. The first frame, and the first after a new look, COLOUR or
  DIMMER, is finished whole; the app draws that frame whole too, as colours are mapped when drawn. Things on top are added every frame they show, as on the GPU path.
  `Painter(surface, look, partial=True)` says the app will pass `changed=`; only then do whole frames keep a copy
  of the frame (3.6 ms on the Brick), so apps that draw whole frames pay nothing.
- **GPU: pictures changed in place**: `screen.changed(surf, rects=None)` sends a kept picture's new pixels into
  its own texture (only the rects, merged, if given) instead of `forget()` and a new texture each frame.
- **`brick_ui.areas`**: rect helpers (merge, minus, aligned, grown, and `up`, a smooth grow that can be done one
  part at a time).
- The VFD glow and the dot-matrix glow are grown with that `up` (pixel centres where they were; the edge one
  pixel shorter), so a part of the glow can be redone exactly.
- **Bench**: `tape` and `tape-colour` screens, like Tape Deck's playing screen, passing `changed=`.
- **Glass**: `brick_ui.glass` shows what is behind thick glass or clear plastic (a cassette shell, cover glass, a
  CRT's bulge, a lens). A greyscale height map's slope bends the view; its thickness adds blur, tint, haze and a
  faint ghost of the second face; steep edges darken and catch the light. The view is baked once and re-baked by
  dirty rects, spread over frames within a per-frame budget (`b.work(ms)`), and shown with `p.glass(b, at)` on
  both the CPU and GPU paths. numpy is optional and makes the bake 3.5 to 5 times cheaper. `glass.slab()` and `glass.dome()` make height
  maps. `tools/glass_maps.py` turns a 16-bit height map into a shift map (`Glass(shift=...)`), keeping fine
  moulding 8 bits would lose; `fresnel_map=`, `reflect=`, `blur_amount=` and `haze_colour=None` (toward the mean)
  match Tape Deck's shells. `tools/bench.py --glass` measures it; the Brick's numbers are in `bench/` and `docs/glass.md`.
- Glass, tuned against a real clear shell: thick parts bend more (`tools/glass_maps.py --thickness`), `frost=`
  blurs and hazes stippled plastic, `--dimple` makes the stipple's bumps scramble what is behind, and `sheen=`
  adds soft diagonal reflections (`glass.bands()`), the bumps' highlights (`glass_maps.facets()`) and light caught by
  the edges (`glass_maps.glints()`).
- Glass without numpy: a line with more runs than a bake step takes (fine stipple) is now baked over several
  steps, so a step stays near a millisecond (it reached 9.7 ms a frame on the Brick with the tuned shells).
  The tuned shells' Brick numbers are in `bench/` and `docs/glass.md`.
- Gallery: a `glass` scene.
- **Pacer, run as a Port**: with EmulationStation paused the Brick's `present()` often returns before the vsync
  (the driver queues the frame), so frames could start early and run at 43 to 51 a second at the 30 cap. The Pacer
  now keeps a floor (no moving frame starts sooner than one interval after the last, less 1.5 ms) and a long-run
  budget (0.99 of an interval a frame, at most 1.5 ms of credit). Measured as a Port: 28.3 to 30 frames a second,
  33 ms apart.
- **Bench**: `--capped` draws from frame 0, so the `tape` screens set themselves up (whole first frame) as an app
  does. The Brick's before and after numbers at the 30 cap are in `bench/brick-port-capped-2026-12-06.md`.
- **Docs**: the README gives the speed per look and path; a new example, `examples/glass_shell.py`, and a cookbook
  recipe show a clear shell over a background with `Screen` and partial frames; `speed-and-battery.md` has the
  0.3.1 against 0.4.1 numbers at the 30 cap and the partial-frame numbers; `llms.txt` and the LLM guide name
  `Screen`, `FRAME_RATE`, partial frames and `screen.ready()`.

## 0.4.0 (December 2026)

- **30 frames a second by default, set in one place**: `style.FRAME_RATE` (30) is the Pacer's default cap for
  moving screens. An app that wants 60 sets `brick_ui.style.FRAME_RATE = 60` once at start, or passes
  `Pacer(fps=60)`. `FPS_MOVING` stays as the same number for older apps.
- **Paced to the vsync**: `Pacer(look, screen=screen)` with a `Screen` on the GPU path lands moving frames on every
  second refresh of a 60 Hz panel, evenly spaced, with no judder even when the panel runs at 59.7 or 60.3 Hz or
  frames take very different times (a quick frame's present is held for its own vsync).
  `Screen` gains `refresh`, `shown_at`, `ready_at` and `hold_until`; `screen.refresh_rate()` and `pacer.synced()` are new.
- **Dot-matrix and VFD faster on the CPU**: blended `fill()`s are done as blits of a kept solid surface
  (`looks.base.blend_fill`; on the Brick a blended fill is about 8 times slower than a blended blit), and the
  dot-matrix gaps are one alpha blend instead of a multiply and an add. On the Brick the dot-matrix finish went from
  43.5 to 32.9 ms (faster than 0.3.0 too), VFD from 17.7 to 16.1 ms.
- **Cheaper frames**: still line pictures are drawn once and kept (a tight colour-keyed copy, fast to blit on the
  Brick); the VFD's GPU finish draws its wires as two textures instead of two fills per wire, and redoes its glow
  every third frame (or at once after `look.changed()`), as the CPU finish does.
- **Fixes**: `p.picture()` of a surface with alpha no longer fails on the GPU path (no display mode there, so
  no `convert_alpha()`); apps load pictures with `screen.ready(surf)` instead. `footer()` never draws a hint cut
  off: it tightens the gap, then drops hints from the end. The row picture placeholder spaces its two lines by the
  look's own letter height (they overlapped under dot-matrix).
- **Bench**: `tools/bench.py --capped [--fps N]` runs each look and screen at the cap and gives ms a frame, CPU %
  and the spacing of frames.

## 0.3.0 (December 2026)

- **GPU path**: `brick_ui.screen.Screen` opens the display with SDL's renderer and does each look's finish on the
  GPU (`brick_ui.gpu`). It falls back to the CPU path when there is no accelerated renderer; `BRICK_UI_RENDER`
  forces `gpu` or `software`. Only changed parts are sent when the app passes `changed=`. On the Brick VFD and
  dot-matrix are 2 to 3 times faster (list screen 57 to 59 fps against 22 to 32), and cost about the same as plain.
- **Warp, quad and shadow**: `p.warp(picture, rows)` draws a picture as a card turned in 3D, in strips;
  `p.quad()` and `p.shadow()` go with it. All sit on top of the look, on both paths (`brick_ui.ontop`).
- **Long lists**: `parts.item_rows` and `parts.item_cards` take `first=` and `total=`, so an app can pass a
  window of a long list; the notes and page count count the whole list.
- VFD `set_colour()` rebuilds the glass only when the COLOUR changes.
- **Bench**: `tools/bench.py --render gpu|software`, `tools/refresh.py` (the screen's own frame rate), and
  `tools/brick_bench.sh` to run both as a Port. Brick results are in `bench/`.

## 0.2.0 (December 2026)

The first public version.

- **Looks**: `plain`, `vfd` (an 80s hi-fi VFD: hex mesh, glow, grey unlit segments, grid wires, 7-segment
  counters) and `dotmatrix` (a blue car-stereo LCD: 256 x 192 rounded dots, glow, backlight). A look maps colours
  while the screen draws, then lays its texture over the frame in `finish()`.
- **COLOUR** presets for every look; the first is the agreed one.
- **DIMMER** with 4 steps. Text, dim text and accent never drop below 3:1 contrast at any step, in any look or
  COLOUR; the tests check every one.
- **Shared settings**: LOOK, COLOUR and DIMMER saved in one file every app reads, with "This app only", safe
  writes, and the settings rows (`settings.rows`, `settings.press`).
- **Colour pictures over a look**: `p.picture()` keeps true colours on top by default; `in_look=True` draws them as
  part of the display; `p.keep(rect)` keeps a part out of the look; `p.finish()` ends every frame.
- **Dots**: lines, rings, rounded boxes, paths, grid fills, pixel art and pictures as dots (a pygame surface needs
  no Pillow), with `dots.layer()` for still shapes.
- **Pacer**: draw only when something changed, capped rates when moving, sleep when still.
- **Parts**: lists, settings rows, menu, question, toast, chips, item rows and cards, the first screen, hold bar,
  progress, work screen, cell map, on-screen keyboard.
- **Buttons**: both Brick controller numberings, the stick and hat together, repeats, Start + Select to quit,
  logo taps, a PC keyboard for development.
- **Tools**: `tools/sync.py` (pinned copies with `VENDORED.json`), `tools/gallery.py` (every scene in every look,
  contact sheets, the contrast report), `tools/bench.py` (frame time and battery on the Brick).
- **Docs and examples**: this documentation, runnable examples, and tests that run every example and check the
  docs against them.

## 0.1.0 (December 2026, internal)

Not published. The shared UI pulled out of the first Brick apps: the Painter, the parts, line pictures, buttons,
hold to confirm, the keyboard, and the plain and VFD looks.
