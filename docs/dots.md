# Dots

`brick_ui.dots` draws shapes and pictures made of round dots, inside a normal screen: a cassette drawn in dots on
a playing screen, for example. They draw through the Painter, so they show in every look.

![Dots in the plain look](../gallery/plain/dots.png)

```python
from brick_ui import dots

dots.line(p, (x0, y0), (x1, y1))        # a dot every 8 px along it
dots.ring(p, cx, cy, radius)
dots.round_rect(p, rect, radius)
dots.path(p, points, closed=True)       # a polygon's outline
dots.fill(p, rect, inside=None)         # a looser grid of dim dots; inside(x, y) picks where
dots.block(p, x, y, rows, AMBER)        # pixel art: rows of "0"/"1" (or " "/"#"), one dot per lit cell
dots.picture(p, img, rect)              # a picture as dots: 6 shades, or bits=1 for lit-or-not dots
dots.dot(p, x, y, colour)               # one dot
```

Every call takes `colour` (default `INK`, or `FILL` for `fill`, `AMBER` for `block`), `step` (pixels between
dots) and `r` (dot radius). Defaults: `STEP` 8 px along lines, `GRID` 10 px in a fill, `R` 2.6 px.

In the dot-matrix look each of these dots is the display's own dot under it (5 px, square), not a round stamp:
the display has no dots between its dots.

## Still shapes go in a layer

Each dot is a small anti-aliased stamp, made once per size and colour and then blitted. That is quick, but a big
shape is still hundreds of blits. So draw the parts that do not move once, into a layer, and blit the layer each
frame:

<!-- from examples/playing_screen.py -->
```python
            if layer_for != (look.name, look.dimmer, look.preset.name):  # the layer is in the look's colours
                layer = dots.layer(BODY.size, look, draw_cassette)
                layer_for = (look.name, look.dimmer, look.preset.name)
            p.header("Now playing", right="Side A")
            p.s.blit(layer, BODY.topleft)
```

`dots.layer(size, look, draw)` makes a transparent surface and calls `draw(painter)` on it once. The layer is in
the look's colours, so make it again when the LOOK, COLOUR or DIMMER changes. The moving parts (the turning reels)
are drawn each frame on top. The whole screen is in
[`examples/playing_screen.py`](../examples/playing_screen.py).

## Pictures as dots

```python
dots.picture(p, img, (700, 106, 280, 180))           # grey, then 6 shades of colour; dark cells left out
dots.picture(p, img, (700, 306, 280, 180), bits=1)   # lit or not, by Floyd-Steinberg dithering
```

This is the "dot-matrix object": one picture shown as the display's own dots inside a normal screen. A pygame
surface needs only pygame; a PIL image needs Pillow. A big picture is thousands of dots, too many to redo every frame on the Brick: put it in a layer.

Compare with `p.picture()` (true colours on top, see [pictures.md](pictures.md)) and
`p.picture(..., in_look=True)` (drawn as part of the display).

## See also

[api.md](api.md#brick_uidots).
