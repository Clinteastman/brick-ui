# Frame pacing

`brick_ui.pacer.Pacer` draws a frame only when something changed, caps the frame rate when something moves, and
lets the CPU sleep in between. It is the main thing that keeps a brick-ui app easy on the battery.

```python
from brick_ui.pacer import Pacer

pacer = Pacer(look, screen=screen)           # or Pacer(look, fps=style.FPS_REELS); screen: a Screen
while running:
    for event in pacer.events(moving=playing):       # waits here: briefly when moving, longer when still
        ...                                          # handle it; if the screen changes: pacer.wake()
    if pacer.due(moving=playing):                    # True on a change, or every frame while moving
        ...                                          # draw the screen
        screen.show(p)                               # or p.finish() and pygame.display.flip()
```

## What it does

- **Nothing moving, nothing changed:** no frame is drawn at all. `events()` waits in `pygame.event.wait()` for up
  to 1/`idle` seconds (default `style.FPS_REST`, 15 a second), so the CPU sleeps. Held-button repeats and clocks
  still get a turn that often.
- **Moving** (a playing tape, a moving picture, a filling bar): frames at `fps` (default `style.FRAME_RATE`, 30 a
  second), never faster, and no burst of frames to catch up after a slow one.
- **Paced to the screen**: given the `Screen` on the GPU path (`Pacer(look, screen=screen)`), moving frames land on
  the screen's vsync: every second refresh for 30 on a 60 Hz panel, so they are evenly spaced and never judder,
  even when the panel really runs at 59.7 or 60.3 Hz. When `present()` waited for the vsync (so its time
  is known), the next frame starts at once and `screen.show()` holds its present until just after the vsync before
  its slot: a quick frame never shows early, and a slow one (up to the whole 33 ms) still makes its slot. Without
  that, a timer at exactly that many refreshes paces the frames. A rate that is not
  a whole step of the refresh goes down to the next one (24 on 60 Hz: every third vsync, 20 a second). Without a
  screen, or on the software path, frames are paced by the clock as before.
- `pacer.synced()`: whether frames are paced to the vsync.
- **`pacer.wake()`**: the screen changed; the next `due()` is True. It also calls `look.changed()`, so a look that
  keeps work between frames (the VFD's glow) redoes it at once.
- **`pacer.set_look(look)`**: after the LOOK changes. It also wakes.
- The first `due()` is always True.

## What counts as moving

Pass `moving=True` only while the screen really changes by itself:

- a playing animation (the home screen's moving picture, turning reels, a counter),
- a bar filling while A is held (`Hold`),
- a "Loading..." with counting dots.

A list that only changes on a button press is not moving: call `pacer.wake()` when a button changes it.

## Rates

`style.FRAME_RATE` is the one cap for moving screens, and the Pacer's default. It is 30: half the Brick's 60 Hz,
which keeps the CPU and the battery low. To run an app at 60, set it once at start, before making the Pacer:

```python
import brick_ui.style
brick_ui.style.FRAME_RATE = 60       # or Pacer(look, fps=60, screen=screen) for one pacer
```

Nothing else in brick-ui has the rate baked in.

| Constant | Frames a second | For |
|---|---|---|
| `style.FRAME_RATE` | 30 | moving screens (the default; an app may set 60) |
| `style.FPS_MOVING` | 30 | the same as FRAME_RATE when brick-ui loads, kept for older apps |
| `style.FPS_REELS` | 24 | turning reels |
| `style.FPS_REST` | 15 | how often a still app wakes to check buttons and clocks (the default `idle`) |
| `style.FPS_DARK` | 6 | a suggestion for apps that keep running with the screen dark |

The Brick's screen runs at 60 Hz. brick-ui does not draw at 60 unless the app asks: see
[speed-and-battery.md](speed-and-battery.md).

## Other parts

- `pacer.timeout(moving)`: how long `events()` may wait, in seconds.
- `pacer.drawn`: how many frames `due()` has allowed. Useful in tests.
- `Pacer(clock=...)`: pass your own clock for tests.
- `Pacer(screen=...)`: anything with `mode`, `refresh`, `shown_at` and `ready_at` (a `Screen`, or a fake in tests).

A working example: [`examples/playing_screen.py`](../examples/playing_screen.py).
