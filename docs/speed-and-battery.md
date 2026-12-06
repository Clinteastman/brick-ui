# Speed and battery

The Brick runs on a battery and a small ARM CPU. A look that lays a mesh and a glow over every frame costs real
time. These rules keep apps quick and the battery full.

## The rules

1. **Draw only when something changed.** Use the [Pacer](pacer.md). A still screen draws no frames at all.
2. **Cap the rate when something moves.** `style.FRAME_RATE`, 30 frames a second, is the default; on the GPU
   path the Pacer shows them on every second vsync, so they are evenly spaced. An app that needs 60 sets
   `style.FRAME_RATE = 60` once at start (see [pacer.md](pacer.md)). Never "as fast as possible".
3. **No pixel-by-pixel work per frame.** Not in Python, not in a look. Per frame there should only be blits,
   fills, and small `smoothscale`s.
4. **Make slow things once.** A look makes its mesh, glass, wires and dot masks once, at the first frame. Colours
   are mapped once and kept in a dictionary. Text is rendered once and kept.
5. **Still shapes in dots go in a layer.** Draw them once with `dots.layer()` and blit the layer each frame
   (see [dots.md](dots.md)). A picture as dots can be thousands of blits; never redo it every frame.
6. **Make a picture once and pass the same object each frame.** Pictures are kept by the object. If you redraw a
   picture in place (a reused buffer), call `painter.forget_picture(img)` so the old one is dropped; on the GPU
   path call `screen.changed(img)` too, so its texture gets the new pixels (not `screen.forget(img)`, which makes
   a new texture). A picture that changes every frame (a streamed screen) is a `LivePicture`: it redoes only the
   changed rects, with no copy of the whole picture (see [pictures.md](pictures.md#live-pictures)).
9. **Use blits, not blended fills.** On the Brick a blended `fill()` (`BLEND_ADD`, `BLEND_MULT`) costs about 8
   times a blit of a kept solid surface with the same flag. A look uses `looks.base.blend_fill()`, which does the
   blit.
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
  half a dot). It comes out exactly as finishing the whole frame would (tests check it).
- **GPU path**: only the rects are sent. For a picture on top that you redraw in place (a true-colour reel),
  call `screen.changed(surf)` (or `screen.changed(surf, rects)`): its own texture gets the new pixels. Do not
  `forget()` it each frame: that makes a new texture and sends it all, about 1 ms on the Brick.

Make the Painter with `Painter(surface, look, partial=True)` when the app will pass `changed=`. The rules: every
pixel of each changed rect was drawn since the last frame, and nothing outside them. Things on
top (`p.picture`, `warp`, `quad`, `shadow`, `keep`) are added again every frame they show (the GPU path draws them
fresh each frame anyway). Draw the first frame, and the first after a new look, COLOUR or DIMMER, whole and pass no
`changed=`: colours are mapped by the look as they are drawn, so a part left from before would keep the old ones. `tools/bench.py` has a `tape` screen that
does this.

A whole frame gains nothing: pass `changed=` only when a small part changed. The look redoes a margin round each
rect (the glow's reach), so join rects that are close (`brick_ui.areas.merge`). Measured on the Brick (CPU ms a
frame, 6 Dec 2026; 0.4.0 finishes whole frames, 0.4.1 passes `changed=`):

| Screen | Path | plain | VFD | dot-matrix |
|---|---|---|---|---|
| tape (reels drawn in the look) | software, 0.4.0 | 7.9 | 29.1 | 38.3 |
| | software, 0.4.1 | 1.5 | 15.0 | 9.0 |
| tape (true-colour reels on top, `screen.changed()`) | software, 0.4.0 | 8.9 | 29.3 | 38.3 |
| | software, 0.4.1 | 2.6 | 8.3 | 7.2 |
| tape | GPU, 0.4.0 | 21.0 | 21.8 | 23.2 |
| | GPU, 0.4.1 | 9.1 | 10.7 | 11.6 |
| list and home (whole frames) | software | the same | the same | the same |

### When the app draws the whole frame: `changed="auto"`

Many apps draw the whole screen every frame and do not track what changed. They can pass `changed="auto"`:
`screen.show(p, "auto")`, or `p.finish("auto")` without a `Screen`. It is opt-in, never the default. An app that
knows what changed should keep passing `changed=[rects]`: that costs nothing to find. The Painter keeps a checksum
of each band of 16 rows from the last frame, checks the new frame against them, and:

- **nothing changed** (and nothing on top moved): no finish, no flip or present. `show()` returns `False`.
- **some bands changed**: on the GPU path only those bands are sent. On the CPU path VFD and dot-matrix finish only
  the columns that changed in them (a partial finish), unless that would redo more than half the frame; plain has
  nothing to redo. Pixel for pixel the same as a whole finish (tests check it).
- **more than half the frame changed** (the changed bands, grown by the look's reach): finished whole the normal
  way at once. No compare of columns and no copies; VFD and dot-matrix stop keeping their partial layers. So a
  moving frame costs a whole finish plus the check, and the VFD glow lags as without `"auto"` (redone every third
  frame). The next frame that changes little is finished whole once more, to build the layers again.
- **the first frame, or the first after a new look, COLOUR or DIMMER**: finished whole, by itself.

An app may also finish some frames whole (`changed=None`) and others with `"auto"`, for example whole when the
chosen line moves. Unless the Painter was made with `partial=True`, such a whole finish costs what it costs
without `"auto"`: the look drops the layers the `"auto"` frames kept.

**The rule:** use `"auto"` for screens that are mostly still (menus, an idle player, a progress bar). It is not
worth it for a screen that scrolls or moves all the time: finding what changed costs 3 to 5 ms a frame on the
Brick (a checksum of the whole frame, about 3.3 ms and the fastest of 13 ways timed, plus the bookkeeping), which is more
than a plain finish or sending a whole frame to the GPU (2.9 ms). The app needs no
`partial=True` and no rects. It must still draw the whole frame every time (the Painter compares all of it). A
picture on top redrawn in place (the same object) is not seen by the compare: call `p.changed_on_top()`, and on the
GPU path `screen.changed(surf)` as before.

Measured on the Brick with 0.4.4 (CPU ms a frame, mean, 6 Dec 2026; `tools/bench.py` screens `auto-idle`,
`auto-scroll`, `auto-progress`, `auto-shift`: an FM-1-like list drawn whole each frame, still, its cursor moving
every frame, a progress bar moving a few px a frame, and the whole list moving a few px every frame). The software
rows are offscreen (no flip):

| Screen | Path | plain whole | plain auto | VFD whole | VFD auto | dot-matrix whole | dot-matrix auto |
|---|---|---|---|---|---|---|---|
| still | software | 4.1 | 8.1 | 26.5 | 8.1 | 34.9 | 8.0 |
| scrolling | software | 4.0 | 8.8 | 26.3 | 32.4 | 34.8 | 27.6 |
| progress bar | software | 4.1 | 8.6 | 26.5 | 18.0 | 35.5 | 18.3 |
| all moving | software | 5.1 | 10.8 | 28.8 | 34.8 | 39.2 | 47.2 |
| still | GPU | 16.6 | 8.2 | 17.6 | 8.3 | 19.2 | 8.3 |
| scrolling | GPU | 16.3 | 18.2 | 18.3 | 16.3 | 19.0 | 17.7 |
| progress bar | GPU | 15.8 | 15.6 | 18.2 | 16.7 | 20.4 | 18.6 |
| all moving | GPU | 17.9 | 21.6 | 18.7 | 22.5 | 20.1 | 24.6 |

Still frames: auto saves 8 to 27 ms a frame on every path. A frame that changes a little costs the check more than
a whole one for plain, and on the GPU path about the same. All moving: auto costs a whole frame plus about 4 to 8 ms
(in 0.4.3 VFD was 82.6 and dot-matrix 70.4 on the software path). Scrolling on VFD: a cursor moving every frame
still costs more with auto than whole.

On the panel (the software path with its flip, which costs about 13 ms of CPU on the Brick), plain whole is 17.0
ms a frame; with auto a still frame is 8.2 ms and a changed one 3 to 4 ms more than whole. So `"auto"` pays for
plain too on a mostly still screen.

An app that knows when most of the screen changes (the chosen line moved) can finish those frames whole with
`p.finish()` and use `"auto"` for the rest: the whole frames then pay no check. In 0.4.4 such a whole finish costs
what it costs without `"auto"` (VFD on the Brick: 34.2 ms after `"auto"` frames, 34.4 without; 0.4.3: 41.8).

Dot-matrix in 0.5.0 (5 px dots, no glow) on the Brick, CPU path, `tools/bench.py --headless`, median ms of two
rounds, 0.4.4 then 0.5.0 (the tables above are 0.4.4):

| Screen | Frame 0.4.4 | Frame 0.5.0 | Finish 0.4.4 | Finish 0.5.0 |
|---|---|---|---|---|
| list | 35.7 | 25.9 | 31.2 | 18.8 |
| home | 38.5 | 30.3 | 31.2 | 18.5 |
| playing | 39.4 | 28.9 | 31.7 | 18.2 |
| tape (partial) | 9.8 | 9.9 | 7.7 | 5.4 |
| still, auto | 7.8 | 10.2 | 4.2 | 4.5 |
| scrolling, auto | 22.0 | 25.6 | 18.5 | 19.0 |
| progress bar, auto | 15.6 | 19.3 | 11.8 | 12.8 |
| all moving, auto | 41.4 | 33.8 | 36.8 | 26.1 |

A whole finish is about 40% cheaper. Frames that `"auto"` finishes in part cost about the same (the check
dominates; the still row was 11.5 and 8.9 in the two rounds). The GPU path was not timed.

## The native core

The looks' full-frame passes can run in C ([native.md](native.md)); brick-ui uses it by itself where a library for
the machine is shipped. Today: the VFD finish. Measured on the Brick (study build, 6 Dec 2026, software path,
1024 x 768, EmulationStation running), ms a whole-frame finish and, at the 30 cap, CPU of all threads:

| VFD finish | ms | at the 30 cap |
|---|---|---|
| pygame | 34 | 100% CPU, 22.5 frames a second, 44 ms CPU a frame |
| C, one core | 20 | 87% CPU, 30 frames a second, 29 ms CPU a frame |
| C, four cores | 11.8 | 107% CPU, 30 frames a second, 36 ms CPU a frame |

- The Brick's four cores share one clock (one cpufreq policy for cpus 0 to 3), so more cores never run at a lower
  clock: they only add CPU time. The native core uses one thread, and two only while frames are late.
- Memory sets the floor: one whole-frame copy is 3.8 ms on the Brick, a blended blit 7 to 8 ms. The C wins by
  reading and writing the frame twice instead of about eight times.
- The GPU path gains nothing here: it does the looks on the GPU.

As an app runs (0.6.0 on the Brick, 6 Dec 2026, `tools/bench.py --capped --headless --fps 30 --seconds 6`,
software path, EmulationStation running, 51 to 63 C). CPU is this process's CPU time over wall time; two runs each:

| VFD screen | CPU, C | CPU, pure Python | Spacing ms, C | Spacing ms, pure Python |
|---|---|---|---|---|
| list (still) | 35 to 40% | 45 to 46% | 110 | 111 |
| home (moving picture) | 80 to 81% | 90 to 95% | 33.4 | 25.9 to 27.8 |
| playing | 79% | 89 to 92% | 33.4 | 25.3 to 25.4 |
| tape | 35 to 36% | 53 to 54% | 33.3 | 33.3 |
| tape, colour | 25 to 27% | 34 to 35% | 33.3 | 33.3 |
| auto, idle | 33 to 34% | 35 to 37% | 33.4 | 33.3 |
| auto, scrolling | 84 to 85% | 95 to 96% | 31.5 to 31.7 | 29.4 to 31.1 |
| auto, shifting | 86 to 88% | 98 to 99% | 33.2 to 33.3 | 27.3 to 27.6 |
| auto, progress bar | 57 to 59% | 62% | 32.8 to 33.5 | 33.2 to 33.3 |

- Every VFD screen uses less CPU with C, and the moving ones now run evenly at 30 frames a second, 33 ms apart (in
  pure Python they run unevenly: 25 to 28 ms apart, with 95th-percentile gaps of 48 to 53 ms).
- A whole finish alone: pygame 33 to 40 ms, C on one thread 23 to 24 ms, on two threads 15 ms.

## The GPU path

`Screen.open()` (see [api.md](api.md#brick_uiscreen)) sends each frame to the GPU once and does the look's mesh,
glow and dots there with SDL's renderer. It falls back to the CPU path by itself when SDL has no accelerated
renderer. `BRICK_UI_RENDER=software` (or `gpu`) forces one. Pass `changed=[rects]` to `screen.show()` when you know
what changed: only those parts are sent (a strip of 100 rows costs 0.8 ms on the Brick, the whole frame 2.9 ms).

## Measured

### At the 30 cap, as an app runs (0.4.1)

brick-ui 0.3.1 against 0.4.1 on the Brick, run as a Port (EmulationStation paused), with
`tools/bench.py --capped --fps 30`. A moving screen (the home screen's moving picture, the playing screen) at
DIMMER 4. Work is the median ms a frame of draw, look and show; CPU is this process's CPU time over wall time
(one core is 100%; over 100% is a second thread at work).

| Look | Path | Screen | 0.3.1 work | 0.4.1 work | 0.3.1 CPU | 0.4.1 CPU | 0.4.1 frames/s |
|---|---|---|---|---|---|---|---|
| plain | GPU | home | 23.3 | 22.6 | 73% | 71% | 29.7 |
| VFD | GPU | home | 27.1 | 22.0 | 81% | 72% | 28.3 |
| VFD | GPU | playing | 23.1 | 22.7 | 70% | 73% | 28.7 |
| dot-matrix | GPU | home | 23.9 | 23.4 | 75% | 73% | 29.8 |
| plain | software | home | 22.9 | 22.1 | 74% | 69% | 29.5 |
| VFD | software | home | 37.7 | 32.2 | 102% | 101% | 24.9 |
| dot-matrix | software | home | 59.2 | 45.9 | 100% | 101% | 21.4 |
| dot-matrix | software | playing | 54.7 | 46.3 | 102% | 101% | 21.4 |

- On the GPU path every look holds 30 (28.3 to 30 frames a second, 33 ms apart, 95th percentile 36 to 40 ms).
- On the software path VFD and dot-matrix still cannot hold 30 on whole frames: use the GPU path, or partial frames.
- A still screen (a list) draws only on the Pacer's idle tick, about 9 frames a second.
- Full tables, and the 60 cap: [bench/brick-port-capped-2026-12-06.md](../bench/brick-port-capped-2026-12-06.md).

### Uncapped (0.3.0)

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
