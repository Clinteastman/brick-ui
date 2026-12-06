# Changelog

## 0.2.0 (December 2026)

The first public version.

- **Looks**: `plain`, `vfd` (an 80s hi-fi VFD: hex mesh, glow, grey unlit segments, grid wires, 7-segment
  counters) and `dotmatrix` (a blue car-stereo LCD: 256 x 192 rounded dots, glow, backlight). A look maps colours
  while the screen draws, then lays its texture over the frame in `finish()`.
- **COLOUR** presets for every look; the first is the agreed one.
- **DIMMER** with 4 steps. Text, dim text and accent never drop below 3:1 contrast at any step, in any look or
  COLOUR; the tests check every one.
- **Shared settings**: LOOK, COLOUR and DIMMER saved in one file every app reads, with "This app only", safe
  writes, and the settings rows (`settings.rows`, `settings.press`).
- **Colour pictures over a look**: `p.picture()` keeps true colours on top by default; `in_look=True` draws them as
  part of the display; `p.keep(rect)` keeps a part out of the look; `p.finish()` ends every frame.
- **Dots**: lines, rings, rounded boxes, paths, grid fills, pixel art and pictures as dots (a pygame surface needs
  no Pillow), with `dots.layer()` for
  still shapes.
- **Pacer**: draw only when something changed, capped rates when moving, sleep when still.
- **Parts**: lists, settings rows, menu, question, toast, chips, item rows and cards, the first screen, hold bar,
  progress, work screen, cell map, on-screen keyboard.
- **Buttons**: both Brick controller numberings, the stick and hat together, repeats, Start + Select to quit,
  logo taps, a PC keyboard for development.
- **Tools**: `tools/sync.py` (pinned copies with `VENDORED.json`), `tools/gallery.py` (every scene in every look,
  contact sheets, the contrast report), `tools/bench.py` (frame time and battery on the Brick).
- **Docs and examples**: this documentation, runnable examples, and tests that run every example and check the
  docs against them.

## 0.1.0 (December 2026, internal)

Not published. The shared UI pulled out of the first Brick apps: the Painter, the parts, line pictures, buttons,
hold to confirm, the keyboard, and the plain and VFD looks.
