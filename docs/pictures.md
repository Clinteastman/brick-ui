# Pictures

There are three kinds of picture in brick-ui:

1. **Colour pictures** (a cover, a photo, an item's picture): a PIL image or pygame surface, shown with
   `p.picture()`. One that changes every frame (a streamed screen) is a [live picture](#live-pictures).
2. **Line pictures**: small drawings made of lines (`pictures.pictogram()`), plus big numbers, dials and gauges.
   These are part of the display and go through the look.
3. **Pictures as dots**: see [dots.md](dots.md).

## Colour pictures over a look

A look only does what its real display could do, so a full-colour picture is never forced through it. By default
`p.picture()` keeps the picture in its true colours, on top of the look, like a printed label or a window in front
of the display.

```python
cover = load_cover()                                   # make it once; pass the same object each frame
at = p.picture(cover, pygame.Rect(744, 276, 240, 240)) # fitted in the box, centred; returns where it went
```

What happens:

- The frame under the picture is left dark, so no glow comes off it.
- `p.finish()` lays the look over the frame, then puts the picture on top in its true colours.
- The DIMMER still dims it, as a backlight would.

![A colour picture on top of the VFD look](../gallery/vfd/dots.png)

### As part of the display: `in_look=True`

```python
p.picture(cover, box, in_look=True)
```

Draws the picture into the frame, so the look shows it its own way: phosphor-tinted in the VFD, grey in the
dot-matrix, with the look's texture over it. Use it when the picture should look like the display drew it.

### Keeping a part out of the look: `p.keep(rect)`

```python
pictures.dial(p, 200, 400, 60, volume)    # drawn with the Painter as usual
p.keep(pygame.Rect(130, 330, 140, 140))   # but shown as drawn, not through the look's texture
```

`p.keep(rect)` keeps a part of the frame already drawn out of the look's finish: `p.finish()` puts it back as it
was drawn. Colours drawn through the Painter are still mapped by the look; only the texture (mesh, glow, dots) is
skipped. In the dot-matrix look that means grey: it maps colours to grey levels and adds its blue in the finish,
so a kept part shows in greys and white there. For true colours in every look, draw onto your own surface and use
`p.picture()`.

### Boxes over pictures

`p.darken()` (used by `parts.menu()` and `parts.question()`) puts waiting pictures into the frame first, behind the
shade, so the box drawn next covers them.

### Picture cache

Pictures are kept by the object, fitted to each box size. Make a picture once and pass the same object every
frame. If you redraw a picture in place (a reused buffer), call `painter.forget_picture(img)`; `forget_picture()`
with nothing drops them all.

Pillow is only needed if you pass PIL images. pygame surfaces need nothing extra.

## Live pictures

A picture that changes every frame (a device's screen streamed over USB, a camera, an emulator) is a job for
`LivePicture`, not `p.picture()` with `forget_picture()`: that makes and dims a new copy of the whole picture
every frame. A `LivePicture` keeps one big copy (or one texture on the GPU path) and redoes only what changed.

```python
from brick_ui import LivePicture

live = LivePicture(device_screen)               # once: a surface your app updates in place (240 x 240)
...
live.changed(rects)                             # each frame: the parts that changed, in the picture's own px
live.draw(p, pygame.Rect(152, 24, 720, 720))    # each frame it shows: 3 times as big, on top of the look
screen.show(p, changed=ui_rects)                # its box need not be in changed
```

- It is scaled by a whole number with nearest pixels (every picture pixel a square block), as big as fits in the
  box, centred. `draw()` returns where it went.
- It is a colour picture, so it sits on top of the look in its true colours, as `p.picture()` does. The frame
  under it is drawn dark, so no glow comes off it, and the DIMMER dims it as a backlight would.
- Software path: only the changed rects are scaled into the big copy, dimmed first at the small size (a ninth of
  the pixels at 3 times). Only those, and whatever the look's partial finish wrote over the box, go onto the frame.
- GPU path: one texture, updated only in the changed rects. They are merged first, and when that still leaves more
  than two, the box round them all is sent instead: each upload costs about 1 ms on the Brick, and a whole 240 x
  240 picture costs little more than one small rect. The texture's colour mod does the DIMMER, the GPU the scaling.
- With partial frames (`Painter(..., partial=True)`), leave its box out of `changed`: it puts itself back. Its box
  in `changed` does no harm, but the look then redoes the frame under it for nothing.
- Pass `changed()` every rect the picture changed in, or `changed()` with nothing for all of it (after the app drew
  it whole, or does not know). Pictures with alpha are shown opaque.
- When the picture stops showing, stop calling `draw()`: on partial frames the Painter puts the look back under
  where it was by itself.

See the recipe in [cookbook.md](cookbook.md#a-screen-streamed-live) and
[`examples/live_screen.py`](../examples/live_screen.py).

## Line pictures

Small drawings made of lines and circles, 2 to 3 px wide: white with one part in a picture colour. When `on` they
are bright and move with time `t`; when off they are dim and still. They draw through the Painter, so they show in
every look. See [gallery/plain/pictures.png](../gallery/plain/pictures.png).

```python
from brick_ui import pictures

pictures.pictogram(p, "reels", cx=300, cy=300, size=160, colour=AMBER, on=True, t=seconds)
```

Built in: `lens`, `box`, `synth`, `reels`, `shelf`, `refresh`, `card` (data: how full, 0 to 1), `gauge`, `power`.
An unknown name draws nothing.

### Add your own

```python
from brick_ui.pictures import Pen, picture

@picture("bell")
def bell(pen: Pen, data) -> None:
    """Drawn in -1..1 around the middle; pen.t is the time when on, 0 when off."""
    pen.line([(-.6, .5), (-.5, -.3), (0, -.8), (.5, -.3), (.6, .5), (-.6, .5)])
    pen.ring(0, .7, .15, pen.tint)
```

`Pen` draws in units of -1 to 1 around the middle. It gives `pen.ink` (white, or dim when off), `pen.soft` (DIM),
`pen.tint` (the picture's colour), `pen.t` (time), `pen.on`, and `line`, `ring`, `box`, `fill`, `spoke`, `at`,
`shade`. `pictures.arc()` gives points along an ellipse. `pictures.bar_meter()` draws a stacked level meter.

Register pictures in your app's own code with `@picture`, not in the vendored copy.

## Big numbers

```python
pictures.big_number(p, RIGHT, 120, "0142", 84, GREEN, right=True)
```

Draws in the look's own digits: thin lines in plain and dot-matrix, a 7-segment counter with grey ghost 8s in the
VFD. `big_number_width()` says how wide. Or pick one: `line_number()` (thin lines, digits only) or
`seven_segments()` (at least `places` digits; `-` and space work too).

## Dials and gauges

| Call | Draws |
|---|---|
| `pictures.dial(p, x, y, r, level, colour=AMBER)` | A volume knob: 11 dots lit up to level (0 to 100) and a pointer. `level=None`: nothing lit. |
| `pictures.reel(p, x, y, r, angle, colour=AMBER)` | A small reel, turned to `angle` degrees. |
| `pictures.tick_gauge(p, x, y, r, value, colour=AMBER, ticks=13)` | Ticks round an arc, lit up to value (0 to 1), and a needle. |

## See also

[dots.md](dots.md), [api.md](api.md#brick_uipictures), [design-rules.md](design-rules.md).
