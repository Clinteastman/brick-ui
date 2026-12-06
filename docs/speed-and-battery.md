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

## Measured

These numbers are for brick-ui 0.2.0 on the Brick, measured with `tools/bench.py --headless` while another app
had the screen (load about 3). They will change as the drawing gets faster.

| Look | Draw the frame | The look's finish | About |
|---|---|---|---|
| plain | 12.5 ms | none | 80 frames a second |
| VFD | 12.8 ms | 24 ms | 27 frames a second |

- The screen measured is the home screen with its moving picture.
- The VFD's finish was 48 ms before its glow was made cheaper.
- Making the VFD mesh at start takes 0.4 s.
- Not yet measured full screen with the display flip.

So a moving screen in the VFD look is held at 24 to 30 frames a second, and a still one costs nothing.

## Measure it yourself

```
python tools/bench.py                       # time per look x DIMMER: a still list, the moving home screen, a playing screen
python tools/bench.py --headless            # without the display, while another app has the screen
python tools/bench.py --power --seconds 20  # battery draw, CPU load and clock per look: idle, scrolling, animating
python tools/bench.py --save                # keep the results as markdown in bench/
```

`--power` reads the Brick's battery from `/sys/class/power_supply`, so it is only meaningful on the Brick and
unplugged. Run `bench.py` before and after a change to a look, and put the numbers in the pull request.
