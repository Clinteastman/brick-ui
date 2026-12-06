# brick-ui

One shared pygame UI for apps on the TrimUI Brick (KNULLI, 1024 x 768, Python 3.12,
pygame 2.5.2). The apps use it so they look and behave the same and reuse each other's parts.

It gives every app the same parts, the same buttons and the same switchable display looks.

## What is in it

| Module | What |
|---|---|
| `brick_ui/style.py` | The palette and spacing sheet: colours, margins, rule and row heights, frame rates. |
| `brick_ui/pixelfont.py`, `fonts.py` | The 5 x 7 pixel letters (sizes 2, 3, 4) and DejaVuSans for other scripts. |
| `brick_ui/painter.py` | `Painter`: text that fits or wraps, rules, boxes, title, step trail, button hints. |
| `brick_ui/parts.py` | Lists, settings rows, menu, question, toast, chips, item rows and cards, the first screen (`home`), hold bar, work bar, cell map. |
| `brick_ui/pictures.py` | Line pictures (`pictogram`, add your own with `@picture`), thin-line numbers, 7-segment counters, dial, reel, gauge, bar meter. |
| `brick_ui/keyboard.py` | The on-screen keyboard (state and drawing). |
| `brick_ui/hold.py` | Hold A to confirm. |
| `brick_ui/inputs.py` | The Brick's buttons (and a PC keyboard) as names, down and up, with repeat, Start + Select to quit, logo taps. |
| `brick_ui/looks/` | Display looks: `plain`, `vfd`, `dotmatrix`. Each has COLOUR presets and a DIMMER. |
| `brick_ui/settings.py` | LOOK, COLOUR and DIMMER saved in one file shared by all apps, and the settings rows for them. |
| `brick_ui/dots.py` | Shapes made of dots (lines, rings, rounded boxes, outlines, grid fill, pixel art) and pictures as dots. |
| `brick_ui/pacer.py` | Draw only when something changed, cap the frame rate, sleep when still. |

## Using it

```python
from brick_ui import Painter, inputs, looks, parts, settings
from brick_ui.pacer import Pacer

display = settings.Settings("myapp")     # the shared LOOK, COLOUR and DIMMER
look = display.look()
p = Painter(screen, look)                 # every colour goes through the look
keys = inputs.Inputs()                    # repeats: the d-pad, L2, R2 (pass repeats= to change)
pacer = Pacer(look)

while running:
    for event in pacer.events(moving=playing):   # sleeps when nothing moves
        ...                                       # if the screen changes: pacer.wake()
    if pacer.due(moving=playing):
        p.header("Saved", right="9 firmwares")
        parts.list_rows(p, rows, sel)
        p.footer([("a", "Open"), ("b", "Back")])
        p.finish()                        # the look over the frame, colour pictures on top
        pygame.display.flip()
```

The settings screen: `parts.settings(p, settings.rows(display), cursor)`, and on left, right or A
`if settings.press(display, cursor, button): look = display.apply(look); p.look = look; pacer.set_look(look)`.
`apply` keeps the same look object when only DIMMER or COLOUR changed, so nothing is made again.

Draw through the Painter (`p.text`, `p.rect`, `p.line`, `p.circle`, `p.polygon`), not `pygame.draw`, so the
colours follow the look.

## Looks, COLOUR and DIMMER

- **plain**: the house style as it is. COLOUR swaps the accent: amber, blue, green, red.
- **vfd**: the 80s hi-fi vacuum fluorescent display agreed on 6 Dec 2026 (hex mesh, phosphor, glow, grey unlit
  segments, grid wires). Big numbers become 7-segment counters with ghost 8s. COLOUR: blue-green (agreed),
  green, amber, white, each with its own accent.
- **dotmatrix**: the deep-blue dot-matrix car-stereo LCD (Dec 2026):
  256 x 192 rounded dots, lit (170,240,255), unlit (6,24,74), a small glow, a backlight brighter in the middle.
  Text sits on the dot grid. COLOUR: blue (agreed), green, amber, red.

A look only does what its real display could do. So a full-colour picture is never forced
through a look: `p.picture(img, box)` keeps it in its true colours, on top of the look (the tape deck's real tape
under VFD). `p.picture(img, box, in_look=True)` draws it as part of the display instead. `p.keep(rect)` keeps a
part already drawn out of the look. Pictures in the display's own dots: `dots.picture()`.

DIMMER has 4 steps, like the button on an old hi-fi. Step 4 is the agreed level; lower steps dim the light but keep
the texture. `looks.next_dimmer(n)` goes round 1 to 4. No text, dim text or accent ever drops below 3:1 contrast
with the background in any look, COLOUR or step: lower steps dim until they reach that floor and stop there.
`gallery/contrast.md` lists every one, and the tests fail if any is below.

To add a look: a `Look` subclass in its own module (name, `PRESETS`, `map_colour()`, `finish()`), added to
`looks.LOOKS`. App screens do not change.

Speed and battery: colours are mapped once and kept. The VFD's mesh, glass and wires are made once at start. Per frame it is
only blits, fills and smoothscales, no pixel-by-pixel work. `tools/bench.py` measures it (run it on the Brick;
`--headless` when an app has the screen).

Measured on the Brick, 6 Dec 2026, headless, the first screen with its moving picture, while another app was
running (load about 3): plain 12.5 ms a frame (80 fps); VFD 12.8 ms to draw plus 24 ms to finish (about 27 fps;
the finish was 48 ms before the glow was made cheaper). The VFD glow is worked out every third frame, or at once
after `look.changed()` (call it when the screen or the chosen item changes). Making the VFD mesh at start takes
0.4 s. Not yet measured full screen with the display flip, as an app had the screen.

`tools/bench.py` gives the median and p95 frame time per look x DIMMER for a still list, the moving home screen and
a playing screen; `--power` gives battery draw, CPU load and clock per look while idle, scrolling and animating.
`--save` keeps the results in `bench/`. The `Pacer` keeps the cost down: no frame at all when nothing changes.

## Pinned copies in each app

brick-ui is the only place shared UI work happens. An app that needs a part, a fix or a
speed-up asks for it here; brick-ui cuts a version and tells the apps to sync. Apps never edit their copy.

Each app keeps its own copy of `brick_ui`, so it runs alone as a Port and updating one app never changes another.

```
python tools/sync.py ../my-app                        # copy into my-app/brick_ui
python tools/sync.py ../my-app --into vendor/brick_ui
python tools/sync.py ../my-app --into vendor/brick_ui --check
```

The copy gets a `VENDORED.json`: version, brick-ui commit, date and a sha256 of each file. A copy that was edited
is not overwritten (make the change here instead), unless you pass `--force`.

## Gallery

```
python tools/gallery.py            # exits 1 if any look x COLOUR x DIMMER is below the contrast bar
```

Drawn headless into `gallery/`: every scene full size per look (agreed COLOUR, top step), a contact sheet of
every scene at each DIMMER step (`dimmer-<n>.png`), every COLOUR at every step (`colours.png`), and the contrast
report (`contrast.md`).

## Tests

```
python -m venv .venv
.venv/Scripts/python -m pip install pygame==2.5.2 pytest pillow numpy
.venv/Scripts/python -m pytest
```

Headless (`SDL_VIDEODRIVER=dummy`). Pillow and numpy are only for the tests; the package needs only pygame
(Pillow only if an app passes PIL pictures).
