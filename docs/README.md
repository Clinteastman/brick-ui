# brick-ui documentation

These pages describe brick-ui 0.6.0. Start with the [main README](../README.md) for what it is and a quick start.

## Start here

- [painter.md](painter.md): the `Painter`, the one way every screen draws.
- [parts.md](parts.md): the ready-made screen parts (lists, settings rows, menus, cards, ...).
- [inputs.md](inputs.md): the Brick's buttons, and the PC keys that stand in for them.
- [pacer.md](pacer.md): draw only when something changed.

## The display

- [looks.md](looks.md): plain, VFD and dot-matrix, and how a look works.
- [colour.md](colour.md): the COLOUR presets of each look.
- [dimmer.md](dimmer.md): the 4-step DIMMER, and why text never gets too dim.
- [settings.md](settings.md): the settings file every app shares, where it lives, and the settings rows.

## Pictures

- [pictures.md](pictures.md): colour pictures over a look (`p.picture`, `in_look`, `p.keep`), live pictures
  (`LivePicture`: a streamed screen, changed every frame), line pictures, big numbers, dials and gauges.
- [dots.md](dots.md): shapes and pictures drawn as dots.
- [glass.md](glass.md): what is behind, seen through thick glass or clear plastic (a cassette shell, cover glass,
  a lens): bent, softened, tinted, baked once and re-baked by parts.

## Making apps well

- [speed-and-battery.md](speed-and-battery.md): what costs time and battery, and the rules that keep it low.
- [native.md](native.md): the native core, the looks' pixel work in C: which path is in use, the libraries, building for other hardware.
- [vendoring.md](vendoring.md): keeping a pinned copy of brick-ui in your app.
- [design-rules.md](design-rules.md): the rules every look and every screen keeps.
- [cookbook.md](cookbook.md): worked recipes: a list, settings, a playing screen, a clear shell with partial frames, a screen streamed live, a new look.
- [api.md](api.md): every public function and class.
- [llm-guide.md](llm-guide.md): one page for a language model writing a brick-ui app.

## Words used in these pages

| Word | Means |
|---|---|
| look | How the whole screen is drawn: `plain`, `vfd` or `dotmatrix`. The user's LOOK setting. |
| COLOUR | A colour preset of a look, for example VFD blue-green or VFD amber. |
| DIMMER | How bright the light is: step 1 (dimmest) to 4 (the agreed level). |
| frame | One full drawing of the screen, ended by `p.finish()` and `pygame.display.flip()`. |
| the house palette | The colours screens draw with: `INK`, `DIM`, `AMBER`, `LINE`, `BG` in `brick_ui/style.py`. |
| accent | `AMBER`, the one colour that marks the chosen item, titles and warnings. |
| vendored copy | The pinned copy of `brick_ui` inside an app. |
