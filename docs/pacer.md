# Frame pacing

`brick_ui.pacer.Pacer` draws a frame only when something changed, caps the frame rate when something moves, and
lets the CPU sleep in between. It is the main thing that keeps a brick-ui app easy on the battery.

```python
from brick_ui.pacer import Pacer

pacer = Pacer(look)                          # or Pacer(look, fps=style.FPS_REELS)
while running:
    for event in pacer.events(moving=playing):       # waits here: briefly when moving, longer when still
        ...                                          # handle it; if the screen changes: pacer.wake()
    if pacer.due(moving=playing):                    # True on a change, or every frame while moving
        ...                                          # draw the screen
        p.finish()
        pygame.display.flip()
```

## What it does

- **Nothing moving, nothing changed:** no frame is drawn at all. `events()` waits in `pygame.event.wait()` for up
  to 1/`idle` seconds (default `style.FPS_REST`, 15 a second), so the CPU sleeps. Held-button repeats and clocks
  still get a turn that often.
- **Moving** (a playing tape, a moving picture, a filling bar): frames at `fps` (default `style.FPS_MOVING`, 30 a
  second), never faster, and no burst of frames to catch up after a slow one.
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

| Constant | Frames a second | For |
|---|---|---|
| `style.FPS_MOVING` | 30 | most moving screens (the default) |
| `style.FPS_REELS` | 24 | turning reels |
| `style.FPS_REST` | 15 | how often a still app wakes to check buttons and clocks (the default `idle`) |
| `style.FPS_DARK` | 6 | a suggestion for apps that keep running with the screen dark |

The Brick's screen runs at 60 Hz. brick-ui does not try to draw at 60: see
[speed-and-battery.md](speed-and-battery.md).

## Other parts

- `pacer.timeout(moving)`: how long `events()` may wait, in seconds.
- `pacer.drawn`: how many frames `due()` has allowed. Useful in tests.
- `Pacer(clock=...)`: pass your own clock for tests.

A working example: [`examples/playing_screen.py`](../examples/playing_screen.py).
