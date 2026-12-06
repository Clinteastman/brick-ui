# Speed and battery

The Brick runs on a battery and a small ARM CPU. A look that lays a mesh and a glow over every frame costs real
time. These rules keep apps quick and the battery full.

## The rules

1. **Draw only when something changed.** Use the [Pacer](pacer.md). A still screen draws no frames at all.
2. **Cap the rate when something moves.** 30 frames a second for most things, 24 for reels. Never "as fast as
   possible".
3. **No pixel-by-pixel work per frame.** Not in Python, not in a look. Per frame there should only be blits,
   fills, and small `smoothscale`s.
4. **Make slow things once.** A look makes its mesh, glass, wires and dot masks once, at the first frame. Colours
   are mapped once and kept in a dictionary. Text is rendered once and kept.
5. **Still shapes in dots go in a layer.** Draw them once with `dots.layer()` and blit the layer each frame
   (see [dots.md](dots.md)). A picture as dots can be thousands of blits; never redo it every frame.
6. **Make a picture once and pass the same object each frame.** Pictures are kept by the object. If you redraw a
   picture in place (a reused buffer), call `painter.forget_picture(img)` so the old one is dropped.
7. **Change the look, not the screen.** `display.apply(look)` keeps the same look object when only DIMMER or COLOUR
   changed, so nothing is made again.
8. **Tell the look when the screen changes.** `pacer.wake()` does it (it calls `look.changed()`). The VFD glow is
   worked out every third frame and kept between; `changed()` makes it redo the glow on the next frame.

## Partial frames

When only small parts of a screen change (a tape's reels, a counter, a readout), draw only those parts and say
which: `screen.show(p, changed=[rects])`, or `p.finish(changed=[rects])` without a `Screen`.

- **CPU path**: the look redoes only what the rects affect. VFD and dot-matrix keep their layers between frames
  (the frame as drawn, the frame through the mesh or the dot grid, the small glows) and bring them up to date under
  each rect only; the finished pixels are rebuilt in each rect grown by the glow's reach (VFD 40 px, dot-matrix
  8 px). It comes out exactly as finishing the whole frame would (tests check it).
- **GPU path**: only the rects are sent. For a picture on top that you redraw in place (a true-colour reel),
  call `screen.changed(surf)` (or `screen.changed(surf, rects)`): its own texture gets the new pixels. Do not
  `forget()` it each frame: that makes a new texture and sends it all, about 1 ms on the Brick.

Make the Painter with `Painter(surface, look, partial=True)` when the app will pass `changed=`. The rules: every
pixel of each changed rect was drawn since the last frame, and nothing outside them. Things on
top (`p.picture`, `warp`, `quad`, `shadow`, `keep`) are added again every frame they show (the GPU path draws them
fresh each frame anyway). The first frame, and the first after a new look, COLOUR or DIMMER, is finished whole by
itself from the frame as last drawn; you need not draw it all again. `tools/bench.py` has a `tape` screen that
does this.

## The GPU path

`Screen.open()` (see [api.md](api.md#brick_uiscreen)) sends each frame to the GPU once and does the look's mesh,
glow and dots there with SDL's renderer. It falls back to the CPU path by itself when SDL has no accelerated
renderer. `BRICK_UI_RENDER=software` (or `gpu`) forces one. Pass `changed=[rects]` to `screen.show()` when you know
what changed: only those parts are sent (a strip of 100 rows costs 0.8 ms on the Brick, the whole frame 2.9 ms).

## Measured

brick-ui 0.3.0 on the Brick, full screen, run as a Port (EmulationStation not drawing), with
`tools/bench.py --frames 60`. Median milliseconds a frame (draw, look and show), at DIMMER 4:

| Look | Path | List (still) | Playing | Home (moving picture) |
|---|---|---|---|---|
| plain | software | 16.4 (61 fps) | 16.0 (62 fps) | 20.6 (49 fps) |
| plain | GPU | 16.5 (61 fps) | 17.8 (56 fps) | 20.8 (48 fps) |
| VFD | software | 31.1 (32 fps) | 33.4 (30 fps) | 39.0 (26 fps) |
| VFD | GPU | 17.4 (57 fps) | 21.4 (47 fps) | 25.5 (39 fps) |
| dot-matrix | software | 46.4 (22 fps) | 48.7 (21 fps) | 53.4 (19 fps) |
| dot-matrix | GPU | 17.0 (59 fps) | 21.1 (47 fps) | 24.8 (40 fps) |

- The screen itself does 60 frames a second, on both paths, when nothing else is drawing.
- On the GPU path the looks cost about the same as plain. What is left is drawing the frame on the CPU (8 to 13 ms)
  and sending it. DIMMER makes little difference.
- Run over SSH while EmulationStation is still drawing, every path is held to about 40 frames a second.
- Full tables: `bench/brick-port-gpu.md` and `bench/brick-port-software.md`.

So on the Brick use the GPU path, and keep the Pacer: a still screen still costs nothing.

## Measure it yourself

```
python tools/bench.py                       # time per look x DIMMER: a still list, the moving home screen, playing, tape
python tools/bench.py --headless            # without the display, while another app has the screen
python tools/bench.py --power --seconds 20  # battery draw, CPU load and clock per look: idle, scrolling, animating
python tools/bench.py --save                # keep the results as markdown in bench/
```

`--power` reads the Brick's battery from `/sys/class/power_supply`, so it is only meaningful on the Brick and
unplugged. Run `bench.py` before and after a change to a look, and put the numbers in the pull request.
