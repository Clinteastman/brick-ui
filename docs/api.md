# API reference

Every public function and class in brick-ui 0.7.2, by module. Arguments with a default are optional. Colours are
`(r, g, b)` tuples; draw with the house palette from `brick_ui.style`. Rects are anything `pygame.Rect()` takes.

In the examples, `p` is a `Painter`, `look` a look, `display` a `settings.Settings`.

```python
from brick_ui import (Hold, KeyboardState, LivePicture, Painter, draw_keyboard, dots, fonts, inputs, live, looks,
                      pacer, parts, pictures, pixelfont, settings, style)
```

`brick_ui.__version__` is `"0.7.2"`.

Contents: [painter](#brick_uipainter), [looks](#brick_uilooks), [settings](#brick_uisettings),
[parts](#brick_uiparts), [inputs](#brick_uiinputs), [hold](#brick_uihold), [keyboard](#brick_uikeyboard),
[pacer](#brick_uipacer), [pictures](#brick_uipictures), [live](#brick_uilive), [dots](#brick_uidots), [style](#brick_uistyle),
[fonts](#brick_uifonts), [pixelfont](#brick_uipixelfont), [inside the looks](#inside-the-looks).

## brick_ui.painter

### `Painter(surface, look=None, partial=False)`

Draws on `surface` (the screen, or any surface) through `look` (plain if None). Attributes: `s` (the surface),
`look` (set it when the look changes), `small`, `body`, `big` (the pixel letters at 2, 3 and 4), `over` and `kept`
(what `finish()` puts on top). `partial=True` (or the attribute `partial`): the app will pass `changed=`, so whole
frames keep the frame as drawn too (one copy, 3.6 ms on the Brick); without it nothing is kept and a whole frame
costs what it did. The first `finish(changed)` sets it, but that frame must then have been drawn whole.

```python
p = Painter(screen, settings.Settings("my-app").look())
```

Text:

- `font(size)`: the `Letters` at a pixel size. 2, 3 and 4 are kept; others are made each call.
- `letters(font)`: the letters at a size (or a `Letters`) as this look draws them, on its dot grid if it has one.
  `text`, `width`, `fit` and `wrap` all use it, so a width is always the width drawn.
- `c(colour)`: the colour as the look shows it.
- `render(text, font, colour)`: the text as a surface, kept for the next frame (up to 2000 kept).
- `text(x, y, text, font=None, colour=INK, right=False, centre=False, middle=False)`: draws text with its top at y
  (its middle with `middle=True`), its left at x (its right edge with `right=True`, its middle with
  `centre=True`). `font` is a `Letters` or a pixel size; default `p.body`. Returns its width.
  `p.text(RIGHT, 40, "v1.0", p.small, DIM, right=True)`
- `width(text, font=None)`: how wide text is.
- `fit(text, width, font=None)`: text cut with "..." to fit. `p.fit("A long name", 200)`
- `wrap(text, width, font=None)`: a list of lines no wider than width. A word too long for a line is broken.
- `lines_cut(text, width, font, most)`: wrapped to at most `most` lines, the last ending "..." if there was more.

Shapes (every colour goes through the look):

- `fill(colour=BG)`: the whole surface.
- `rect(colour, rect, width=0)`: filled when width is 0. `p.rect(AMBER, (40, 100, 200, 4))`
- `line(colour, a, b, width=2)`, `lines(colour, points, width=2, closed=False)`.
- `circle(colour, centre, radius, width=0)`, `polygon(colour, points, width=0)`.
- `ghost_polygon(points)`: an unlit segment in `look.ghost`, not dimmed.
- `rule(y, x0=LEFT, x1=RIGHT)`: a 2 px rule in `LINE`.
- `box(rect, edge=AMBER)`: a black box with a 2 px edge.
- `darken()`: darkens everything drawn so far, for a box over the screen. Waiting colour pictures go into the frame
  first, behind the shade.
- `chosen(rect, colour=AMBER, width=2, rest=None, bar=True)`: marks the chosen row, item or key; draw it before
  what goes inside. Most looks draw an edge in `colour`, `width` px (none with 0). The dot-matrix look draws no edge
  there (on the Brick it covered letters): with `look.mark` `"inverse"` (the default) rect is a fully lit bar
  with the text inside in dots fully off, the bar growing to keep a dot round each line (`bar=False` for big parts
  with pictures, which are marked bright instead); with `"bright"` text inside lights fully and the rest of the
  screen's text stays a step dimmer. `rest`: the edge the others get (a key's `LINE` box), drawn
  round this one too where the look draws no edge. `p.chosen((x, y, w, h), AMBER, 2, rest=LINE)`
- `trace`: None, or a list the Painter adds `("text", rect, text)`, `("edge", rect, width)` and `("fill", rect)`
  to as it draws (tests use it to check no edge comes within a dot of text).

Pictures:

- `picture(img, box, in_look=False)`: a PIL image or pygame surface, fitted in `box` and centred. By default it
  keeps its true colours and goes on top in `finish()`; `in_look=True` draws it as part of the display. Returns
  the `pygame.Rect` it takes. `p.picture(cover, pygame.Rect(744, 276, 240, 240))`
- `keep(rect)`: keep this part of the frame, already drawn, out of the look's finish.
- `finish(changed=None)`: ends the frame: the look laid over it, then kept parts and colour pictures on top. Call
  once per frame, before `pygame.display.flip()`. With a `Screen`, call `screen.show(p, changed)` instead (it does
  this, or the GPU version of it). `changed`: the rects drawn since the last frame, if the app knows them; the look
  then redoes only what they affect, so VFD and dot-matrix cost about what plain costs when little changes (see
  [partial frames](speed-and-battery.md#partial-frames)). The rules: every pixel of each changed rect was drawn;
  nothing outside them was; things on top (`picture`, `warp`, `quad`, `shadow`, `keep`) are added again every frame
  they show, as on the GPU path. `None`: the whole frame was drawn. After a COLOUR or DIMMER change or a new look, draw
  the whole frame again and pass `None`: colours are mapped by the look as they are drawn, so pixels left from before keep the old ones.
  `changed="auto"`: the app drew the whole frame, and the Painter works out what changed by comparing it with the
  last frame (a checksum per band of 16 rows: 3 to 5 ms a frame on the Brick, so use it for mostly still
  screens; see [the rule](speed-and-battery.md#when-the-app-draws-the-whole-frame-changedauto)). Nothing changed: nothing is finished, and `finish()`
  returns `False` (nothing to show; the surface holds the frame as drawn). Otherwise only the changed bands are
  finished, pixel for pixel as a whole finish, and it returns `True`. The first frame, and the first after a new
  look, COLOUR or DIMMER, is finished whole by itself. Things on top that move or change also make a frame show.
  When more than half the frame changed, it is finished whole the normal way at once (no compare of columns, no
  copies; the look drops its partial layers) and `moving` is `True`; the VFD glow then lags as without `"auto"` (not with `partial=True`: the layers are kept
  for the app's own partial frames). A whole `finish()` after `"auto"` frames drops the look's layers too, unless
  `partial` is set.
  See [partial frames](speed-and-battery.md#partial-frames).
- `moving`: the last `"auto"` frame changed more than half the frame and was finished whole the normal way.
- `changed_on_top()`: for `changed="auto"`: a picture on top was redrawn in place (the same object), so the next
  frame is shown even if nothing else changed.
- `forget_auto()`: a frame was shown without `"auto"`, so the next `"auto"` frame is finished whole. `finish()` and
  `screen.show()` call it themselves.
- `auto(exact=None)`: the step of `finish("auto")` that compares the frame (`exact`: find the changed columns
  too, for VFD and dot-matrix on the CPU; else whole-width bands): the rects that changed, `None` for a whole
  finish, or `False` when nothing changed. `screen.show(p, "auto")` uses it on the GPU path.

A picture turned in 3D, on top of the look like colour pictures (see `brick_ui.ontop`):

- `warp(picture, rows, brightness=1.0)`: a pygame surface drawn as a flat card turned about a level line. `rows` is
  a list of `(src_y0, src_y1, dst_x0, dst_x1, dst_y0, dst_y1)`, one horizontal strip each; floats are fine. Make
  each strip's `dst_y1` the next one's `dst_y0` so no gaps show. `brightness` 0..1 dims the card; the DIMMER also
  applies. Pass the same surface each frame. `p.warp(card, rows, 0.9)`
- `quad(points, colour)`: a flat convex 4-point shape in one colour (a card's thickness edge).
  `p.quad([(100, 600), (924, 600), (930, 610), (94, 610)], (60, 60, 60))`
- `shadow(points, softness=24, darkness=0.5)`: a soft dark patch over the box round the points, over what is
  already drawn. Queue it before the `warp` so it sits under the card.
- `glass(bake, at, ms=None)`: the view through a `glass.Bake` (what is behind, bent by thick glass or plastic) on
  top of the look, its top left at `at`. `ms`: bake for up to that many ms first. The DIMMER dims it.
  `p.glass(b, (16, 92), ms=3)`. See [glass.md](glass.md).

The frame every screen shares:

- `title(title, colour=AMBER, right="", room=None)`: the title in size 3 with a 4 px bar under the word, a rule
  under it all, and `right` in small DIM on the right. `room` limits the title's width.
- `header(title, colour=AMBER, right="", step=None, trail=("Download", "Check", "Install"))`: clears the screen
  and draws the title. With `step` (an index into `trail`), a step trail on the right.
  `p.header("Installing", step=2)`
- `footer(hints)`: button hints after a rule. `hints` is a list of `(button, words)`. Buttons: `a`, `b`, `x`, `y`,
  `l1`, `r1`, `l2`, `r2`, `start`, `select`, `dpad`, `logo` (draws the mark), `hold:a` (HOLD A), or `""` (words
  alone). Stops at the right edge. `p.footer([("a", "Open"), ("hold:a", "Delete"), ("b", "Back")])`
- `logo(x, y, colour=INK)`: the three-circle mark, its middle at y. Returns its width.
- `scrollbar(x, y, height, top, shown, total)`: a thin bar, drawn only when `total > shown`.

### Functions

- `steps(p, trail, step)`: the step trail on the title line. `header(step=...)` calls it.
- `trail_width(p, trail)`: how wide the trail is.
- `ready(surf)`: `convert_alpha()` (or `convert()`) when a display mode is set, else 32-bit ARGB (the GPU path).
- `picture_surface(img, w, h, look=None)`: the picture as a surface no bigger than w x h, in the look, kept for the
  next frame. `p.picture()` uses it.
- `forget_picture(img=None)`: drop a kept picture (one redrawn in place), or all of them.
- `BUTTON_NAMES`: how `footer()` writes each button.

## brick_ui.areas

Helpers for parts of the screen (rects), used by partial finishes and texture updates.

- `clipped(rects, bounds)`: the rects inside bounds, empty ones left out.
- `merge(rects)`: rects that overlap or touch joined into the box round them, until none do.
- `minus(r, others)`: the parts of `r` outside every rect in `others`.
- `sums(s, band=16)`: a checksum (crc32) of each band of `band` rows, read in place.
- `diff(a, b, band=16, chunk=64, bands=None)`: where two surfaces of the same size differ: bands `band` rows tall, each cut
  down to the columns that differ (in steps of `chunk` px). `[]` when they are the same; the whole rect when their
  sizes or layouts differ.
- `aligned(r, step, bounds)`: `r` grown out to whole cells of a `step` px grid. `grown(r, by, bounds)`: `r` grown
  by `by` px. `scaled(r, k)`: `r` in a layer `k` times smaller.
- `up(small, n, at, area)`: part `area` of `small` grown `n` times smoothly, small pixel `i` landing on big pixel
  `at + n * i`. Any part comes out exactly as the same part of the whole grown at once.

## brick_ui.smooth

- `smoothscale(surface, size, dest=None)`: `pygame.transform.smoothscale`, safe with pictures 1 pixel wide or
  high (pygame's can read past the end of a 1-pixel-high picture; on the Brick a 1 x 1 cover crashed). Such a
  picture is stretched to 2 x 2 or more with plain scale first. brick-ui calls only this; apps should too.

## brick_ui.screen

### `Screen`

The display an app draws to. `Screen.open()` picks the GPU path (SDL's renderer: GLES2 on the Brick) or the
software path, and `show(p)` finishes and shows each frame.

```python
screen = Screen.open()                      # BRICK_UI_RENDER=gpu or software forces a path
p = Painter(screen.surface, look)
...draw...
screen.show(p)                              # instead of p.finish() and pygame.display.flip()
```

- `Screen.open(size=(W, H), mode=None, fullscreen=None, title="brick-ui")`: `mode` is `auto` (default: the GPU if
  SDL gives an accelerated renderer, else software), `gpu` or `software`. `fullscreen` defaults to on for a device
  with no window system. On a screen of another size the frame is scaled to fit with black bars.
- `surface`: the surface to draw on (always the app's size). `mode`: `gpu` or `software`.
- `show(p, changed=None)`: finish and show the frame. `changed`: a list of rects drawn since the last frame, if
  known (same rules as `p.finish(changed)`). GPU path: only those are sent (a 100-row strip costs 0.8 ms on the
  Brick, the whole frame 2.9 ms). Software path: the look redoes only what they affect. `changed="auto"`: the app
  drew the whole frame and the Painter finds what changed (`p.finish("auto")`); only that is finished and sent, and
  when nothing changed nothing is shown (no flip, no present). Returns `False` then, `True` when a frame was shown.
- `compose(p, changed=None)`: `show()` without the present, for tests.
- `ready(surf)`: a loaded picture in a layout quick to draw. Use it instead of `convert_alpha()`, which fails on
  the GPU path (there is no display mode there).
- `texture_of(surf)`: the kept GPU texture of a surface drawn on top.
- `changed(surf, rects=None)`: a kept picture's pixels changed in place: the next time it is drawn, its own
  texture gets the new pixels (only `rects`, in the picture's own px, if given; overlapping rects are merged first,
  as each upload costs about 1 ms on the Brick). Far cheaper than `forget()`, which makes a new texture. Does
  nothing on the software path or for a picture not on the GPU yet.
- `forget(surf=None)`: drop a kept texture (or all of them).
- `grab()`: what is on the screen, as a surface (slow on the GPU path; for tests and screenshots).
- `close()`: free the GPU things and the window.
- `refresh`: the screen's refresh rate in Hz on the GPU path (0 when unknown). `shown_at`: `time.monotonic()` just
  after the last frame was shown (on the GPU path: at its vsync). `ready_at`: when the last frame was ready, before
  the wait for the vsync. `hold_until`: set by the Pacer; `show()` does not present before it. The Pacer reads
  and sets these.
- `MODES`: `("auto", "gpu", "software")`.
- `refresh_rate()`: the screen's refresh rate in Hz (60 when SDL does not say).

## brick_ui.gpu

The looks' finish done on the GPU (`Screen` uses it; apps do not call it).

- `texture(renderer, size, target=False, smooth=True, streaming=False, depth=0)`: a texture, linear or nearest.
  `depth=32` matches a pygame `SRCALPHA` surface, so updating it is a plain copy.
- `from_surface(renderer, surf, smooth=True)`: a texture of a surface.
- `Finish(renderer, look, size)`: plain (the frame as it is). `draw(frame)` draws it; `stale(look, size)` says it
  must be made again. `VfdFinish` and `DotFinish` do the VFD and dot-matrix.
- `finish_for(renderer, look, size)`: the right one for a look. `FINISHES` maps look names to them.
- `on_gpu(look)`: whether the look is finished on the GPU (plain, vfd and dotmatrix themselves). A look an app made
  is finished on the CPU by its own `finish()`, then shown, so it looks the same on both paths.
- `NONE`, `BLEND`, `ADD`, `MOD`: SDL blend modes.

## brick_ui.ontop

What the Painter draws on top of the look (`p.over`). Each has `soft(surface)` (the CPU path), `gpu(screen)` and
`bounds()` (the rect it covers; the Painter takes it off again before a partial finish).

- `Picture(surf, at)`, `Warp(surf, rows, brightness=1.0)`, `Quad(points, colour)`,
  `Shadow(points, softness=24, darkness=0.5)`: made by `p.picture`, `p.warp`, `p.quad` and `p.shadow`.
- `dimmed(surf, brightness)`: a darker copy, kept (32 steps).
- `strip_rects(row)`: a warp row as whole pixels.
- `spans(points)`: `(y, x0, x1)` for each row a convex shape covers.
- `blob(darkness, soft)`: the small grey patch a shadow is stretched from.

## brick_ui.glass

What is behind, seen through thick glass or clear plastic: bent by the slope of a height map, softened, tinted
and hazed by its thickness, darkened and lit at its edges. Baked once, re-baked by parts, spread over frames. See
[glass.md](glass.md).

```python
g = glass.Glass(height, bend=7, ghost=0.12, blur=2, fresnel=0.35, shine=0.5, tint=(225, 232, 240), tint_amount=0.2)
b = g.bake(behind)          # behind: a surface the size of height
p.glass(b, (16, 92), ms=3)  # each frame: bake for up to 3 ms, show it on top of the look
b.dirty(rect)               # behind changed in rect: re-bake that part
```

- `Glass(height=None, bend=6.0, ghost=0.0, ghost_offset=(3, 2), blur=0, fresnel=0.0, shine=0.0, light=(-1, -1),
  tint=(255, 255, 255), tint_amount=0.0, haze=0.0, haze_colour=(128, 128, 128), thickness=None, soften=0,
  numpy=None, shift=None, fresnel_map=None, reflect=(0, 0, 0), blur_amount=1.0, frost=None, frost_blur=6,
  frost_haze=0.3, frost_colour=(235, 235, 235), sheen=None, sheen_amount=0.1, sheen_colour=(255, 255, 255))`: a
  glass made from its height
  map (greyscale, brighter is thicker) or a `shift` map made beforehand by `tools/glass_maps.py`. Make it once,
  while loading (0.3 to 0.65 s on the Brick at 992 x 584); one Glass can bake many pictures. The settings are in
  [glass.md](glass.md#the-settings). `size`, `reach` (the most a pixel moves), `use_numpy`.
  - `bake(behind)`: a `Bake` of `behind` through it. Nothing is done until `work()`.
  - `bent(behind)`: the whole bent view at once, as a surface (for loading screens, tools and tests).
- `Bake(glass, behind)`: a picture bent through a glass, a part at a time. `surface` is the bent view (shown by
  `p.glass`); until the first bake is done it is `behind` unbent.
  - `work(ms=3.0)`: bake for at most about `ms` (a step starts only if it is likely to fit; the first always
    runs). Returns `busy`.
  - `busy`: work is left. `done`: bakes finished. `overrun`: the most a `work()` went past its `ms`.
  - `dirty(rect)`: `behind` changed in `rect` (draw the change into `behind` first): re-bake what it shows through.
    Rects that overlap are joined.
  - `finish()`: all the work left, now.
  - `take_changes()`: the rects shown since the last call (the GPU path updates its texture by these).
- `Shown(bake, at, brightness=1.0)`: a bake on top of the look at a place, made by `p.glass`; `soft(surface)` and
  `gpu(screen)` as in `brick_ui.ontop`.
- `slab(size, edge=24, radius=32, top=200)`: a height map of a flat slab with rounded corners and a bevelled edge.
- `dome(size, top=255, base=0)`: a height map of a round bulge that magnifies evenly (a lens, a watch crystal).
- `bands(size, angle=-30.0, width=60, gap=140, soft=0.5, top=255, seed=1)`: a sheen map of soft parallel bands of
  light across a face, for `Glass(sheen=...)`.
- `thickness_surface(surf, size)`: a map checked for size and made ready (`Glass` uses it).
- `RUNS_A_STEP`, `LINE_COST`, `TILE`, `NP_PIXELS`: how big a step of the bake is (about a millisecond each on the
  Brick).

## brick_ui.looks

- `make(name="plain", dimmer=DIMMER_TOP, colour=None, mesh=None)`: a look by name, at a DIMMER step and COLOUR (the
  agreed one if None or unknown), and the MESH for a look that has one (VFD; others ignore it). An unknown name
  raises `ValueError`; a slot not built yet raises `NotReady`.
  `looks.make("vfd", 3, "amber")`
- `next_look(name)`: the next ready look, round to the first.
- `next_dimmer(step)`: the next DIMMER step, round from 4 back to 1.
- `combinations()`: yields every `(look, colour, dimmer)`.
- `blend_fill(surf, colour, flags, rect=None)`: like `surf.fill(colour, rect, special_flags=flags)`, done as a blit of a
  kept solid surface (a blended fill is about 8 times slower than a blended blit on the Brick).
- `contrast(a, b, flare=WCAG_FLARE)`: the WCAG contrast ratio of two colours, 1 to 21. `flare` is the room's
  light on the screen: `WCAG_FLARE` (0.05, a lit room) or `DARK_FLARE` (0.005, a dark room, for the lower DIMMER
  steps). `looks.contrast(INK, BG)`
- `LOOKS`: name to class (`plain`: `Look`, `vfd`: `Vfd`, `dotmatrix`: `DotMatrix`). `READY`: the built names.
- `DIMMER_STEPS` (`{1: 0.3, 2: 0.5, 3: 0.72, 4: 1.0}`), `DIMMER_TOP` (4), `READABLE` (3.0).
- `NotReady`: a `ValueError` for a look with a slot but not built yet.
- `Preset(name, title, lit, accent, unlit=(0, 0, 0), gap=(0, 0, 0), glass=(0, 0, 0))`: one COLOUR (frozen
  dataclass). See [colour.md](colour.md).

### `Look(dimmer=DIMMER_TOP, colour=None)`

The plain look, and the base of every look. Class attributes: `name`, `title`, `PRESETS`, `ghost`, `digits`
(`"lines"` or `"segments"`), `snap`. Attributes: `dimmer`, `preset`.

- `find_preset(name)` (class method): the preset by name; the first for an unknown name.
- `colours()` (class method): the preset names. `looks.Vfd.colours()`
- `light` (property): the DIMMER step's light, 0 to 1.
- `flare` (property): the room light contrast is worked out with: `WCAG_FLARE` at the top step, `DARK_FLARE` below.
- `factor(brightness)`: how much the DIMMER takes down a part of this brightness (0 to 1): the step's light, the
  same for every part.
- `set_dimmer(step)`, `set_colour(name)`: change in place; clears the colour cache and calls `changed()`.
- `colour(colour)`: the colour as the look draws it (kept after the first time). The Painter calls it.
- `map_colour(rgb)`: works out one colour. Override it in a new look.
- `floored(make, f, text=True)`: the DIMMER factor `f`, raised just enough that `make(f)` keeps 3:1 contrast
  against the background as shown at this step (with `flare`). Use it in `map_colour()`.
- `through(drawn)`: about how a drawn colour ends up once finished (for contrast checks). Override it if your
  `finish()` darkens.
- `shown(rgb)`: a house colour as it ends up on screen.
- `background()`: the background as it ends up on screen.
- `readability()`: `(role, contrast, least needed)` for text, dim text and accent. `readable()`: all pass.
- `picture(img)`: a PIL picture drawn in this look (for `in_look=True`).
- `surface(surf)`: a pygame picture drawn in this look, as a new surface.
- `changed()`: the screen or the chosen item changed (the Pacer's `wake()` calls it).
- `prepare(size)`: make what the look needs for a screen size. `finish()` calls it on the first frame.
- `finish(surface, changed=None)`: lay the look over a drawn frame. The Painter's `finish()` calls it. `changed`:
  the rects drawn since the last finish (see the Painter's `finish()`); the look redoes only what they affect.
  A look of an app's own may keep `finish(surface)`; it is then always given the whole frame, as drawn (the
  Painter keeps a copy of it for that).
- `GRID`: for a look that rewrites the frame, the cell size (px) its partial finish works in (VFD 32, dot-matrix
  8; 0 for plain). `start(surface, changed)`: the first step of such a look's `finish()`: keeps the frame as drawn
  and gives the rects to redo, or `None` for a whole finish. `raw()`: the frame as last drawn, kept by such a look
  (`None` for plain).
- `REACH`: how far past those cells a partial finish writes on the frame, in px (VFD 40, dot-matrix one dot, plain 0).
  `redone`: the rects the last partial finish redid (`None` after a whole finish). `written(bounds)`: where the last
  `finish()` wrote on the frame: rects (none for plain), or `None` for all of it. The Painter uses it to put a live
  picture back only where the look wrote over it.
- `rest()`: stop keeping layers for partial finishes until the next `finish(surface, changed)`; the next whole
  finish is a normal one (the Painter calls it on a `"auto"` frame where most of the frame changed, and on a whole
  `finish()` when `partial` is not set).
- `can_redo(size)`: the next `finish(surface, changed)` on a frame of this size will redo only what the rects
  affect (each lined up on `GRID` and grown by `REACH`), not the whole frame.

`Vfd` and `DotMatrix` are subclasses; see [inside the looks](#inside-the-looks).

## brick_ui.settings

- `path()`: the settings file in use: `BRICK_UI_SETTINGS`, else `BRICK` (`/userdata/system/brick-ui/settings.json`)
  on the Brick, else `PC` (`~/.brick-ui/settings.json`).
- `shown(s)`: the shared settings rows `(name, value, what)` for `parts.settings()`: LOOK, COLOUR, DIMMER, MESH
  (only while the look has a mesh: VFD), This app only. Its length changes with the look: count it each time.
- `press_row(s, name, button)`: left, right or A on the `shown(s)` row called `name`. True if something changed.
  `if settings.press_row(display, rows[cursor][0], "right"): look = display.apply(look)`
- `rows(s)`, `press(s, row, button)`: the four fixed rows of before (`ROWS`: LOOK, COLOUR, DIMMER, This app only,
  no MESH), pressed by index, for apps that count `len(settings.ROWS)`. New screens use `shown()`.
- `ROWS`: the four fixed rows' names. `KEYS`: `("look", "mesh", "dimmer", "colour")`.

### `Settings(app, file=None)`

The shared settings, read from `file` (default `path()`). `app` names your app for "This app only".

- `look_name` (property): the look to show; plain if this copy does not know the saved one.
- `dimmer` (property): the DIMMER step, always valid.
- `colour(look_name=None)`: the COLOUR preset name for a look (default: the current look).
- `mesh` (property): the VFD mesh by name (`looks.vfd.MESHES`), always valid; kept when another look is shown.
- `app_only` (property): True when this app keeps its own choice.
- `get(key)`: a raw value from where this app reads (its own entry or the shared one).
- `look()`: a new look made from the file.
- `apply(look)`: the look the settings ask for: the same object with DIMMER and COLOUR set when the LOOK is the
  same, else a new one.
- `set(key, value)`: change `"look"`, `"dimmer"` or `"colour"` (the colour of the current look) and save.
  `display.set("dimmer", 2)`
- `set_app_only(on)`: keep this app's own choice (starting from what it shows now), or go back to the shared one.
- `reload()`: read the file again (not while `unsaved`).
- `save()`: write the file safely (whole, then renamed over the old one). `set()` calls it.

Attributes: `app`, `file`, `data` (the file's contents), `unsaved` (True when the last save failed, on a
read-only card).

## brick_ui.parts

Text blocks and notes:

- `sections(p, parts, x, y, width, bottom, first=0)`: blocks of `(text, colour)`; `"label\tvalue"` lines in two
  columns. Returns `(lines shown, lines in all)`.
  `parts.sections(p, [("Saved.", INK), ("Size\t4 MB", INK)], LEFT, TOP, RIGHT - LEFT, BOTTOM)`
- `empty(p, text, right_edge=RIGHT, error=False)`: why a list is empty; with `error`, amber and "Press A to try
  again".
- `loading(p, x, y, t, word="Loading")`: "Loading..." with counting dots (t in seconds).
- `more_note(p, above, below, y=BOTTOM - 14, x=LEFT)`: "3 more above, 2 more below".

Lists:

- `Row(label, sub="", right="", colour=INK, right_colour=DIM, data=None)`: one list row (dataclass).
- `list_rows(p, rows, sel, top=TOP, bottom=BOTTOM - 34, right_edge=RIGHT)`: the list, kept around the cursor.
  Returns how many short rows fit (page by it). `fits = parts.list_rows(p, rows, sel)`
- `window(sel, count, fits)`: `(first, last)` rows to show.
- `settings(p, rows, cursor, top=TOP, bottom=BOTTOM)`: settings rows `(name, value, what)`. `bottom`: where they
  must end when the app draws something under them: they close up to fit (no closer than `SETTING_STEP_MIN`), and
  on a dot grid, rows that do not all fit with their help show only the chosen row's.
- `OFF_WORDS`: values drawn DIM ("Off", "Open", "Never", "off", "").

Boxes over the screen (each darkens behind and returns its `pygame.Rect`):

- `menu(p, title, rows, sel)`: rows of `(label, value)`. `parts.menu(p, "Sort", [("By name", "on")], 0)`
- `question(p, text, yes="Yes", no="No")`: "A Yes  B No".
- `toast(p, message)`: a short message at the top. It does not darken.

Chips, items, cards:

- `Chip(word, colour=DIM, filled=False)` (dataclass). `chip_width(p, chip)`.
- `draw_chips(p, x, y, right, chips)`: chips (or `(word, colour, filled)` tuples) in a row up to `right`. Returns
  how many were drawn. On a dot grid a filled chip is a bar a dot round its word and an outlined one is its word
  alone (no room for an edge a dot clear of the letters).
- `line_step(p, font, step)`: step px between lines, or on a dot grid at least the letters' height and a dot.
- `clear_of_foot(p, y, font)`: y, moved up on a dot grid so text there ends a dot clear of the hints' rule.
- `Item(name, colour=INK, version="", by="", chips=[], what="", link="", count="", count_word="installs",
  trend="", picture=None, faded=False, starred=False)` (dataclass).
- `thumb(p, item, box)`: the item's picture, or its name on a dark field of its colour.
- `item_row(p, item, y, on)`: one item as a row. Returns its height (`ROW_SHUT` 104, `ROW_OPEN` 196; taller on
  a dot grid, see `row_heights`).
- `row_heights(p)`: `(shut, open)` item row heights as this look draws them: `ROW_SHUT` and `ROW_OPEN`, or on a
  dot grid taller, from the dot letters' heights (125 and 215 at 5 px), so name, maker, chips and lines are a dot
  apart.
- `item_rows(p, items, sel, top=TOP, bottom=BOTTOM, first=0, total=None)`: items as rows. Returns how many fit.
  For a long list pass only a window: `first` is its place in the whole list, `total` the whole size, `sel` a
  place in the whole list; the window should reach that many rows either side of `sel`.
- `item_card(p, item, box, on)`: one item as a card.
- `item_cards(p, items, sel, cols=2, rows=1, top=TOP, bottom=BOTTOM, first=0, total=None)`: a page of cards.
  `first` and `total` as for `item_rows`; the window should hold `sel`'s page.
- `Pic(label, image=None, picture="", colour=AMBER, data=None)`: one tile of a picture grid.
- `picture_grid(p, pics, sel, cols=6, rows=3, top=TOP, bottom=BOTTOM, t=0.0)`: a page of pictures with their names
  under them (two lines when one is too wide, broken at spaces), the chosen one edged in its colour; "1 of 3"
  with more than one page.
- `grid_move(sel, n, cols, button)`: where `sel` goes for "left", "right", "up" or "down" in a grid of `n`, `cols`
  across.

The first screen:

- `Tile(label, picture, colour=INK, about="", value="", counts="", data=None)` (dataclass). `picture` names a line
  picture; `value` all digits is drawn big.
- `home(p, tiles, sel, t=0.0, cols=3, strip=STRIP)`: names, pictures and the chosen tile's strip. Draw the header
  first. `parts.home(p, tiles, sel, time.monotonic())`

Hold, work, the map:

- `hold_bar(p, held, verb="go ahead", y=BOTTOM - 120, seconds=2.0)`: "Hold A for 2 seconds to ..." and its bar
  (`held` 0 to 1).
- `progress(p, x, y, width, done, total, note="")`: an amber bar and the percentage. Returns the height used (0 if
  total is 0).
- `work(p, status, done=0, total=0, warning="", note="", width=RIGHT - LEFT)`: a work screen's left side. Returns
  the y it stopped at.
- `cell_map(p, states, x0=None, y0=TOP + 8, cols=16, size=22, gap=4, marks=CELL_MARKS, legend=CELL_LEGEND)`: cells
  marked by state (an index into `marks`), with a legend.

## brick_ui.inputs

- `Inputs(repeats=REPEATS)`: the buttons. `repeats` names the buttons that repeat when held.
  - `open()`: find the controller and its button map.
  - `feed(event, now)`: a pygame event in, a list of `(name, "down" | "up")` out.
  - `repeats(now)`: the repeats due now, as `(name, "down")`.
  - `holding` (property): any button held.
  - `settle()`: no repeats carried onto a new screen.
  - `reset()`: forget everything held (after a wake from sleep).
- `presses(pairs)`: only the names pressed down. `for button in inputs.presses(keys.feed(event, now)): ...`
- `button_map(name)`: the button numbers for a controller name.
- `BUTTONS`, `DPAD`, `REPEATS`, `CHORD` (Start + Select), `KEYS` (the PC keys), `PRO` and `PLAIN` (button numbers),
  `FIRST` (0.4 s), `NEXT` (0.11 s), `STICK` (0.6), `TAP` (0.6 s).

See [inputs.md](inputs.md).

## brick_ui.hold

### `Hold(seconds=HOLD_S, button="a")`

Hold a button to confirm.

- `press(button, now)`: True if it is this hold's button (it starts filling).
- `release(button)`: letting go empties it.
- `held(now)`: how full, 0 to 1.
- `done(now)`: True once, when held long enough.

Attributes: `seconds`, `button`, `since` (when it started, or None).

## brick_ui.keyboard

### `KeyboardState(text="", done_key="Search", max_text=40)`

The on-screen keyboard's text and cursor.

- `press(button)`: answers a button. Returns `DONE`, `CANCEL` or None.
- `type(key)`: types a key (`"Space"`, `"Delete"`, `"Clear"` or one character).
- `keys()`: each row's keys as `(key, first column, columns)`.
- `chosen()`: the key under the cursor.
- `hints()`: the footer hints for it.

Attributes: `text`, `row`, `col`, `done_key`, `max_text`.

- `draw_keyboard(p, kb, preview=None)`: the text, the keys, and up to three lines of `preview` under them.
- `DONE`, `CANCEL`, `KEY_ROWS`, `MAX_TEXT`, `KEY_W`, `KEY_H`, `KEY_GAP`.

## brick_ui.pacer

### `Pacer(look=None, fps=None, idle=FPS_REST, clock=time.monotonic, screen=None)`

`fps` None means `style.FRAME_RATE` (30). `screen`: the `Screen`; on the GPU path moving frames are paced to its
vsync (every second refresh at 30 on 60 Hz).

- `events(moving=False)`: the waiting events, sleeping first for up to `timeout()` if there are none.
- `due(moving=False)`: True if a frame should be drawn now (and counts it).
- `wake()`: the screen changed; also calls `look.changed()`.
- `set_look(look)`: a new look; also wakes.
- `timeout(moving=False)`: how long `events()` may wait, in seconds.
- `synced()`: True when frames are paced to the screen's vsync.
- `interval()`: seconds between moving frames (on a synced screen a whole number of refreshes: 2/60 at 30).

Attributes: `look`, `fps`, `idle`, `screen`, `dirty`, `drawn` (frames allowed so far). See [pacer.md](pacer.md).

## brick_ui.pictures

Line pictures:

- `pictogram(p, name, cx, cy, size, colour=INK, data=None, on=True, t=0.0)`: a line picture by name, centred.
  `pictures.pictogram(p, "lens", 400, 300, 160, BLUE, on=True, t=1.5)`
- `picture(name)`: a decorator that adds a line picture: `@picture("bell")` on `def bell(pen, data)`.
- `PICTURES`: name to drawing function.
- `Pen(p, cx, cy, size, colour, on=True, t=0.0)`: draws in -1..1 around (cx, cy). Attributes: `p`, `on`, `t`,
  `ink`, `soft`, `tint`, `colour`.
  - `at(x, y)`: screen point. `shade(colour)`: the colour, dimmed when off.
  - `line(points, c=None, width=3)`, `ring(x, y, r, c=None, width=3)`, `box(x0, y0, x1, y1, c=None, width=3)`.
  - `fill(x, y, w, h, c=None, width=0)`: a rectangle, filled unless width is given.
  - `spoke(x, y, r0, r1, deg, c=None, width=2)`: a line out from (x, y) at an angle.
- `arc(cx, cy, rx, ry, a0, a1, steps=24)`: points along an ellipse, degrees clockwise from three o'clock.
- `bar_meter(pen, x, bottom, w, step, full, bars=8, red_from=6)`: stacked bars lit from the bottom.

Big numbers:

- `big_number(p, x, y, text, height, colour, right=False)`: in the look's own digits.
  `pictures.big_number(p, RIGHT, 120, "42", 84, AMBER, right=True)`
- `big_number_width(p, text, height)`.
- `line_number(p, x, y, text, height, colour, right=False)`: thin-line digits. `number_width(text, height)`.
- `seven_segments(p, x, y, text, height, colour, right=False, places=3)`: a 7-segment counter with ghost 8s.
  `counter_width(text, height, places=3)`.
- `segment_shapes(x, y, w, h, t)`: one slanted digit's segments as polygons (long pointed hexagons), by letter `a`
  to `g`. `DIGIT_W`, `DIGIT_GAP`, `SEGMENT_T`: a digit's width, the gap between digits and a segment's thickness,
  as shares of the counter's height.
- `DIGITS`, `SEGMENTS`: the strokes and segments of each digit.

Dials:

- `dial(p, x, y, r, level, colour=AMBER)`: a volume knob, level 0 to 100 or None.
- `reel(p, x, y, r, angle, colour=AMBER)`: a reel turned to angle degrees.
- `tick_gauge(p, x, y, r, value, colour=AMBER, ticks=13)`: ticks and a needle, value 0 to 1.

## brick_ui.live

A small picture that changes every frame (a device's screen streamed over USB, a camera, an emulator) shown scaled
up by a whole number with nearest pixels, on top of the look, as cheaply as each path allows. See
[pictures.md](pictures.md#live-pictures).

```python
live = LivePicture(device_screen)               # once: a surface the app updates in place
live.changed(rects)                             # each frame: what changed, in the picture's own px
live.draw(p, pygame.Rect(152, 24, 720, 720))    # each frame it shows; returns where it went
screen.show(p, changed=ui_rects)                # its box need not be in changed
```

### `LivePicture(picture)`

- `changed(rects=None)`: parts of the picture changed in place (rects in its own px, clipped to it), or all of it.
- `draw(p, box)`: show it in `box`, at the biggest whole-number scale that fits (at least 1), centred, on top of the
  look. Returns where it went. The frame under it is drawn dark (no glow comes off it); the DIMMER dims it as a
  backlight would. Software path: only the changed rects are scaled (dimmed first, at the small size) into one kept
  big surface, and put on the frame with whatever the look's partial finish wrote over the box. GPU path: one kept
  texture, updated only in the changed rects (merged into at most `MAX_UPLOADS`), dimmed by its colour mod.
- `place(box)`: `(scale, rect)`: where `draw()` puts it.
- `texture(renderer)`: its texture on a renderer, brought up to date (`draw()` does this on the GPU path).
  `drop_texture()`: let go of it (`Screen.close()` does this for every live picture shown on it, before the
  renderer goes; a later draw makes it again).
- `uploads`: how many texture uploads it has made (for checks and benches).
- `picture`: the surface it shows.

Functions and the rest:

- `fit(size, box)`: `(scale, rect)` for a picture of that size in box.
- `uploads(pending, bounds)`: the rects to send to a texture for these changes: merged, and the box round them all
  when that leaves more than `MAX_UPLOADS` (2; each upload costs about 1 ms on the Brick).
- `scale_rect(r, k)`: `r` made `k` times bigger.
- `Shown(picture, k, at, light, batch=None)`: a live picture on top for one frame (in `p.over`; `draw()` makes
  it). Besides `soft(surface)`, `gpu(screen)` and `bounds()` it has `under(surface, rects)` (the frame under it
  drawn dark), `soft_parts(surface, touched)` (only what changed and where something else wrote over it this
  frame; returns the rects it wrote) and `same(other)`. One picture drawn in several places in a frame shares that
  frame's changes between them (`batch`).
- `MAX_UPLOADS` (2), `MAX_PENDING` (64: more changed rects waiting than this redo the whole picture).

## brick_ui.dots

Every shape takes `colour`, and most take `step` (px between dots) and `r` (dot radius).

- `dot(p, x, y, colour=INK, r=R)`: one dot.
- `line(p, a, b, colour=INK, step=STEP, r=R)`.
- `path(p, points, colour=INK, closed=True, step=STEP, r=R)`.
- `ring(p, cx, cy, radius, colour=INK, step=STEP, r=R)`.
- `round_rect(p, rect, radius, colour=INK, step=STEP, r=R)`.
- `fill(p, rect, inside=None, colour=FILL, grid=GRID, r=R * 0.8)`: a grid of dim dots; `inside(x, y)` keeps some.
- `block(p, x, y, rows, colour=AMBER, step=9, r=3.2)`: pixel art from rows of `"0"`/`"1"` or `" "`/`"#"`.
  `dots.block(p, 100, 100, ["0110", "1111", "0110"])`
- `picture(p, img, rect, step=GRID, r=None, bits=None, colour=INK)`: a picture as dots. A pygame surface needs only
  pygame; a PIL image needs Pillow.
- `layer(size, look, draw)`: a transparent surface with `draw(painter)` drawn on it once.
  `layer = dots.layer((600, 380), look, draw_cassette)`
- `stamp(r, colour)`: one anti-aliased dot surface, kept.
- `STEP` (8), `GRID` (10), `R` (2.6), `FILL` (the dim dot colour), `SHADES` (6).

## brick_ui.style

The palette and spacing sheet.

- Screen: `W`, `H` (1024, 768).
- House colours: `BG`, `INK`, `DIM`, `AMBER` (also `ACCENT`), `LINE`; `GOOD` (INK), `BAD` (AMBER).
- Picture colours (for line pictures and chips, not running text): `BLUE`, `GREEN`, `RED`, `PICTURE_COLOURS`,
  `MORE_COLOURS`, `TAPES`.
- Letter sizes: `SMALL` 2, `BODY` 3, `BIG` 4.
- Layout: `LEFT` 40, `RIGHT` 984, `PAD`, `TITLE_Y`, `TITLE_BAR`, `TITLE_RULE`, `TOP` 96, `BOTTOM` 700, `FOOT_RULE`
  712, `FOOT` 742, `RULE_W`.
- Rows and boxes: `ROW` 44, `BIG_ROW` 72, `SETTING_STEPS`, `SETTING_STEP_MIN`, `LABEL_W`, `SHADE_ALPHA`, `MENU_W`,
  `MENU_ROW`, `TOAST_S` (5 s), `CHIP_H`, `CHIP_PAD`, `CHIP_GAP`, `HOLD_S` (2 s).
- Frame rates: `FRAME_RATE` 30 (the one cap for moving screens; an app may set it to 60 before making its Pacer),
  `FPS_MOVING` 30 (the same, for older apps), `FPS_REELS` 24, `FPS_REST` 15, `FPS_DARK` 6.
- `dim(colour, by=0.38)`: a colour at a share of its brightness. `style.dim(GREEN, 0.5)`
- `lift(colour, floor=170)`: lifted so its brightest channel is at least `floor`.
- `item_colour(hexa=None, key="")`: an item's colour from `"#rrggbb"`, lifted to show on black; without one, one of
  `MORE_COLOURS` picked from `key`, the same every time.
- `setting_step(rows)`: the spacing of settings rows for this many rows.

## brick_ui.fonts

- `Letters(scale, grid=1)`: the pixel letters at one size, with the parts of a pygame `Font` the Painter uses:
  `size(text)`, `get_height()`, `render(text, colour)`, and `fallback()` (DejaVu Sans at scale x 8, for text the
  letters cannot show). `grid`: a dot grid in px, so every letter pixel covers whole dots. `on(grid)`: the same
  letters on a grid (kept).
- `font(px, bold=False)`: DejaVu Sans at px, made once.
- `find_font(bold=False)`: the path of DejaVu Sans, or whatever pygame finds close. `FONT_DIRS`: where it looks.

## brick_ui.pixelfont

The 5 x 7 capitals, digits and punctuation.

- `plain(text)`: the text in letters the alphabet has (capitals, accents dropped, curly quotes made plain), or
  None if it cannot be written.
- `width(text, scale, grid=1)`, `height(scale, grid=1)`: how big.
- `render(text, scale, colour, grid=1)`: a surface. Pass text through `plain()` first. On a grid (dot-matrix: 5)
  sizes 2 and 3 use the 3 x 5 `DOT_GLYPHS`, one dot a pixel (20 px a letter, 25 px tall at 5 px); sizes from
  `SMALL_BELOW` (4) up use the 5 x 7 letters with each pixel `dots_a_pixel(scale, grid)` dots square
  (`max(1, round(scale / grid))`: one dot at size 4, 30 px a letter and 35 px tall).
- `GLYPHS`, `DOT_GLYPHS`, `SWAP`.

## brick_ui.native

The [native core](native.md): the looks' pixel work in C, used by the looks themselves. Apps only need `status()`.

- `status()`: which path is in use, `"C (aarch64)"` or `"pure Python (why)"`. `log_status()` logs it once (INFO,
  `brick_ui` logger).
- `lib()`: the loaded library, or None. `machine()`: this machine's name as the libraries are named.
  `library_path()`: the file looked for. `BRICK_UI_NATIVE` (a path, or `none`) overrides it.
- `usable(kernel)`, `checked(kernel, check)`, `failed(kernel, why)`: whether a look may use its C, its self-check
  run once, and turning it off when the check fails.
- `threads()`: 1, or 2 while frames are late. `late(is_late)`: the Pacer calls it once a moving frame.
- `fits(surface)`: 32 bits a pixel, no per-pixel alpha (what the C works on in place). `addr(surface)`: its
  pixels' address. `difference(a, b)`: largest and mean RGB difference of two small surfaces.
- `reset(env=None)`: load again (tests).

## Inside the looks

You do not call these from an app. They are listed for people working on a look.

### brick_ui.looks.base

- `luminance(rgb)`: relative luminance, for `contrast()`.
- `ROLES`: the house colours checked for contrast (text, dim text, accent, rule). `NEEDS`: the least each needs.
- `TEXT_FROM`: colours this bright or brighter count as text and are kept readable.
- `WCAG_FLARE`, `DARK_FLARE`: the room light used for contrast at the top DIMMER step and below it.
- `mark` (a `Look` attribute): how `Painter.chosen()` marks the chosen thing, `"box"` (an edge) but in dot-matrix.
  `marked(shown, dark)` (a `Look` method): a colour as drawn for text inside such a mark (dark: on a lit bar).
- `partial_ok(w, h)` (a `Look` method): whether a partial finish can work on a frame this size (by default only when it is
  whole `GRID` cells; the dot-matrix look always can, as the edge past its last dot is gap).

### brick_ui.looks.vfd

- `Vfd(dimmer, colour, mesh=None)`: the VFD look, with the hex mesh `mesh` (`MESHES`: `"bold"`, the agreed one, or
  `"fine"`; `mesh_name` says which). A new mesh is a new look: the mesh is made once for it. Adds `make_glow(surface)` (the glow of a frame plus the glass),
  `glow_every` (3: the glow is worked out every third frame), `glass_colour()` and `wire_light()` (the glass and
  the wires' own light at this DIMMER step) and `ghost` (unlit segments, dimmed with the rest).
- `light_level(rgb)`: how brightly a colour lights, and whether it is warm.
- `phosphor(level, warm, light=1.0, lit=PHOSPHOR, accent=WARM)`: the colour a segment glows at a level.
- `MESHES`: the meshes by name, `(px between holes, light through the wire)`: bold `(6, 0.15)`, fine `(4.5, 0.15)`.
  `MESH`: the agreed one (`"bold"`). `MESH_TITLES`: their names on the settings screen. `mesh_name(mesh)`: the
  mesh by name, the agreed one for None or an unknown name.
- `mesh_tile(mesh=None)`, `mesh_for(w, h, mesh=None)`: the hex mesh, made once a run. `mesh_rows(mesh=None)`: how
  many rows it takes to repeat. `mesh_across(mesh=None)`: how many holes across it takes to repeat in whole px (1,
  or 2 for a pitch of a half, as fine's 4.5).
- `CHECK_MAX`, `CHECK_MEAN`: how far the native core's finish may be from the pygame one (its self-check and tests).
- `tiled(tile, w, h)`: a tile repeated over w x h.
- `glass_surface(w, h, glass=GLASS)`: the glass behind the segments.
- `grow(onto, small, n)`: adds a small surface, made n times bigger, with its pixel centres lined up.
- Tuning constants: `PHOSPHOR`, `WARM`, `GHOST`, `GHOST_DRAWN`, `GLASS`, `MESH_*`, `WIRE_*`, `CHOSEN_MAX`,
  `OTHER_MAX`, `CORE`, `NEAR_*`, `FAR_*`, `GLOW_EVERY`.

### brick_ui.looks.dotmatrix

- `DotMatrix(dimmer, colour, pitch=PITCH, mark=None)`: the dot-matrix look, one dot every `pitch` px (4 or 5;
  5 is the agreed one; not 6, whose taller letters run into each other). `mark`: `"inverse"` (the default) or `"bright"`, see `Painter.chosen()`.
  `unlit_drawn()`: how an unlit dot is drawn (a low level per channel); a drawn 0 is off, as dark as the gaps
  (the inverse bar's letters). Adds `pitch`, `bright()` (the backlight at this DIMMER step, raised to keep contrast),
  `dot(level, f=None)` (the colour of a dot lit this much), `grid(size)` (dots across and down) and `area()` (the
  px the dots cover; the rest is gap).
- `dot_level(rgb)`: how lit the dots for a colour are, 0 to 1.
- `grid_size(w, h, pitch=PITCH)`: dots across and down for a screen (204 x 153 at 5 px on the Brick), each with its
  middle pixel on the screen.
- `dot_cover(pitch=PITCH)`: how much of each pixel of one dot is dot (a hard square, half-lit corners).
  `dot_tile(gap=False, pitch=PITCH)`, `mask_for(w, h, gap=False, pitch=PITCH)`: the dot mask (or the gap mask),
  made once.
- `backlight(w, h)`: the backlight, brightest in the middle. `mid(colour)`: a colour in the middle of it.
- Tuning constants: `PITCH` (5 px a dot), `PITCHES`, `DOT_SIZE` (px lit of each dot, by pitch), `CORNER`,
  `BACKLIGHT_MID`, `BACKLIGHT_EDGE`, `TEXT_MAX` (white text 80% lit), `DIM_FLOOR` (dim text at least 60%),
  `LIFT_FROM`, `MARKS`.
