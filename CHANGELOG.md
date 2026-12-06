# Changelog

## Unreleased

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
