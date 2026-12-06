# Looks

A look is how the whole screen is drawn. The user picks one (the LOOK setting), and every brick-ui app shows it.
Apps never draw a look themselves: they draw the screen through the Painter, and the look does the rest.

| Look | Name | What it is |
|---|---|---|
| ![plain](../gallery/plain/list.png) | `plain` | The house style as it is: white text on black, one amber accent. |
| ![VFD](../gallery/vfd/list.png) | `vfd` | An 80s hi-fi vacuum fluorescent display: phosphor light through a hex mesh, a soft glow, grey unlit segments, faint grid wires. Big numbers become 7-segment counters with ghost 8s. |
| ![dot-matrix](../gallery/dotmatrix/list.png) | `dotmatrix` | An early-2000s car-stereo LCD in deep blue: 204 x 153 dots, one every 5 px, each a hard square with a dark gap round it (so they read as dots on the Brick's 400 ppi screen), unlit dots faintly showing, a backlight brighter in the middle, no glow. Text, lines, boxes and rings light whole dots: sizes 2 and 3 use a 3 x 5 dot alphabet (20 px a letter, 25 px tall), sizes 4 and up the 5 x 7 one (30 px a letter, 35 px tall at size 4). So text is bigger than in the other looks, and long lines are cut sooner. |

```python
from brick_ui import looks

look = looks.make("vfd")                          # the agreed COLOUR, top DIMMER step
look = looks.make("dotmatrix", dimmer=2, colour="green")
```

Most apps do not call `make()` themselves: they take the user's choice from the shared settings file with
`settings.Settings("myapp").look()` (see [settings.md](settings.md)).

## How a look works

A look has two jobs, and both are cheap enough for every frame on the Brick:

1. **While the screen draws, it maps colours.** Every colour given to the Painter goes through
   `look.colour(c)`. That is a dictionary lookup after the first time. The VFD turns white text into phosphor
   blue-green; the dot-matrix turns colours into how lit their dots are.
2. **Once the frame is drawn, it lays its texture over it.** `p.finish()` calls `look.finish(surface)`. The VFD
   multiplies by its mesh, adds the glow and the wires. The dot-matrix takes one pixel from the middle of each dot,
   colours the dots and lays the gaps over them. The surfaces it uses are made once, on the first frame.

Each look also has:

- **COLOUR presets** (`Look.PRESETS`), the first being the agreed one. See [colour.md](colour.md).
- **A DIMMER** of 4 steps. See [dimmer.md](dimmer.md).
- **A MESH**, VFD only: the hex mesh over the light, `bold` (the agreed one, 6 px, easiest to see) or `fine`
  (4.5 px). Chosen in the shared settings; see [settings.md](settings.md).
- `digits`: how `pictures.big_number()` draws numbers: `"lines"` (thin strokes) or `"segments"` (the VFD's
  7-segment counter).
- `snap`: the look's dot grid in px (5 for the dot-matrix, 1 for the others). On a grid the Painter puts text,
  lines, boxes, rings and `dots` on whole dots, each letter pixel covering whole dots. `p.width()` gives the width
  as drawn, so `fit` and `wrap` stay right.
- `ghost`: the colour of unlit segments (`p.ghost_polygon()`).
- `mark`: how `p.chosen()` marks the chosen row, item or key. `"box"` (an edge) in plain and VFD. The dot-matrix
  look draws no edge near text: `"inverse"` (the default) makes it a fully lit bar with its letters' dots fully
  off and a dot of bar round every line, or `DotMatrix(mark="bright")` lights the chosen text fully (white text is
  80% lit, dim text 60%). Use `p.chosen()` for your own chosen things, not
  `p.rect(..., 2)`.

## Only what the real display could do

A look only does what its real display could. A VFD cannot show a photo in full colour, and a blue LCD cannot
show red. So a full-colour picture is never forced through a look: by default `p.picture()` shows it in its true
colours, on top of the look, like a printed label in front of the display. See [pictures.md](pictures.md) and
[design-rules.md](design-rules.md).

## Changing the look while the app runs

```python
if settings.press_row(display, name, button):  # the user changed LOOK, COLOUR, DIMMER or MESH
    look = display.apply(look)                 # the same object if only COLOUR or DIMMER changed
    p.look = look
    pacer.set_look(look)
```

`display.apply()` keeps the same look object when only the DIMMER or COLOUR changed, so the VFD mesh or the dot
masks are not made again (a new LOOK or MESH makes a new one). A layer you drew yourself in the old look's colours (`dots.layer()`) must be made again.

## Other functions

- `looks.LOOKS`: every look by name. `looks.READY`: the names that are built.
- `looks.next_look(name)`: the next look, round to the first.
- `looks.combinations()`: every (look, colour, dimmer step), for galleries and checks.
- `look.readable()` and `look.readability()`: whether text, dim text and accent keep their contrast.

## Adding a look

A look is a `Look` subclass in its own module with a `name`, a `title`, `PRESETS`, `map_colour()` and `finish()`,
added to `LOOKS`. App screens do not change. The steps are in [cookbook.md](cookbook.md#add-a-new-look) and a
working one is in [`examples/custom_look.py`](../examples/custom_look.py).
