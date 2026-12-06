# COLOUR

Each look has a few COLOUR presets. The first is the agreed one, used when nothing else is chosen. The user picks
one per look: choosing amber for the VFD does not change the dot-matrix.

| Look | Presets (first is agreed) | Sheet |
|---|---|---|
| plain | amber, blue, green, red: the accent changes, text stays white | [plain/colours.png](../gallery/plain/colours.png) |
| vfd | bluegreen, green, amber, white: the phosphor, each with its own accent for warm colours | [vfd/colours.png](../gallery/vfd/colours.png) |
| dotmatrix | blue, green, amber, red: the lit and unlit dots and the gap between them | [dotmatrix/colours.png](../gallery/dotmatrix/colours.png) |

Each sheet shows the home screen in every COLOUR (rows) at every DIMMER step (columns).

## In code

```python
look = looks.make("vfd", colour="amber")
look.set_colour("white")            # change it in place; nothing is made again
look.preset.name, look.preset.title # "white", "White"
looks.Vfd.colours()                 # ("bluegreen", "green", "amber", "white")
```

An unknown name gives the agreed preset, never an error, so an old settings file is always safe.

## What a preset holds

`Preset(name, title, lit, accent, unlit=(0, 0, 0), gap=(0, 0, 0), glass=(0, 0, 0))`. What each colour means
depends on the look:

| Field | plain | vfd | dotmatrix |
|---|---|---|---|
| `lit` | text (stays white) | the phosphor | lit dots |
| `accent` | what `AMBER` becomes | what warm colours (amber, red) become | not used (same as `lit`) |
| `unlit` | not used | not used | unlit dots |
| `gap` | not used | not used | between dots |
| `glass` | not used | the glass behind the segments | not used |

## Screens draw in the house palette

Screens never pick preset colours. They draw with the house palette (`INK`, `DIM`, `AMBER`, `LINE`, `BG`) and the
look maps it. So one screen shows correctly in every look and every COLOUR.

## Adding a preset

Add a `Preset(...)` to the look's `PRESETS` in brick-ui, then run the gallery: it fails if any text, dim text or
accent drops below 3:1 contrast at any DIMMER step. See [cookbook.md](cookbook.md#add-a-colour-preset).
