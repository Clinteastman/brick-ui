# brick-ui

A small pygame UI library for apps on the **TrimUI Brick** handheld running **KNULLI**.

It gives every app the same screen parts (lists, settings rows, menus, questions, toasts, cards, a keyboard), the
same buttons, and the same switchable display **looks**: plain, an 80s hi-fi **VFD**, and a blue **dot-matrix**
car-stereo LCD. The user picks the look, its **COLOUR** and a 4-step **DIMMER** once, and every brick-ui app shows
it. Apps draw their screens once; the look does the rest.

| Plain | VFD | Dot-matrix |
|---|---|---|
| ![The home screen in the plain look](gallery/plain/home.png) | ![The home screen in the VFD look](gallery/vfd/home.png) | ![The home screen in the dot-matrix look](gallery/dotmatrix/home.png) |
| ![A screen drawn in dots, plain](gallery/plain/dots.png) | ![A screen drawn in dots, VFD](gallery/vfd/dots.png) | ![A screen drawn in dots, dot-matrix](gallery/dotmatrix/dots.png) |

Every COLOUR at every DIMMER step: [plain](gallery/plain/colours.png), [VFD](gallery/vfd/colours.png),
[dot-matrix](gallery/dotmatrix/colours.png). Every screen part in every look is in [`gallery/`](gallery/).

## Hardware

| | |
|---|---|
| Built for | TrimUI Brick (aarch64), KNULLI Linux |
| Python | 3.12 |
| pygame | 2.5.2 (the tests use the same version) |
| Screen | 1024 x 768 at 60 Hz. brick-ui 0.6.0 draws at this size only. |
| Controllers | "TRIMUI Brick Pro Controller" and "TRIMUI Brick Controller" (both button numberings) |

**Tested:** the TrimUI Brick only. **Expected to work, not tested:** other Linux handhelds with Python 3 and
pygame 2.5 and a 1024 x 768 screen. **For development:** Windows, macOS and Linux desktops, with the keyboard
standing in for the buttons (see [docs/inputs.md](docs/inputs.md)). The tests run headless on a desktop.

## Quick start

Install pygame, then run the smallest app:

```
python -m pip install pygame==2.5.2
python examples/hello.py
```

This is the heart of [`examples/hello.py`](examples/hello.py): a list you move through, in whatever look the user
chose.

<!-- from examples/hello.py -->
```python
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    look = settings.Settings("hello").look()  # the LOOK, COLOUR and DIMMER all apps share
    p = Painter(screen, look)  # every colour goes through the look
    keys = inputs.Inputs()
    keys.open()
    pacer = Pacer(look)  # draws only when something changed
    rows = [Row("Apples", "Red and green"), Row("Pears"), Row("Plums", "Sweet and dark")]
    sel, turns, running = 0, 0, True
    while running:
        now = time.monotonic()
        pairs = [pair for event in pacer.events() for pair in keys.feed(event, now)] + keys.repeats(now)
        for button in inputs.presses(pairs):
            if button in ("quit", "b"):
                running = False
            elif button in ("up", "down"):
                sel = (sel + (1 if button == "down" else -1)) % len(rows)
                pacer.wake()
        if pacer.due():
            p.header("Hello")
            parts.list_rows(p, rows, sel)
            p.footer([("dpad", "Move"), ("b", "Quit")])
            p.finish()  # the look over the frame; always last
            pygame.display.flip()
```

Three rules make it work in every look:

1. Draw through the `Painter` (`p.text`, `p.rect`, `p.line`, ...), never `pygame.draw` on the screen.
2. End every frame with `p.finish()`, then `pygame.display.flip()`.
3. Let the `Pacer` decide when to draw, so a still screen costs nothing.

On the Brick, open the display with `Screen.open()` and end each frame with `screen.show(p)` instead: it takes the
GPU path, where the looks cost about what plain costs (see [docs/api.md](docs/api.md#brick_uiscreen)).

More examples, each runnable on a desktop or the Brick:

| Example | Shows |
|---|---|
| [`examples/hello.py`](examples/hello.py) | The smallest app. |
| [`examples/list_app.py`](examples/list_app.py) | A long list with paging, a detail screen, a question, a toast. |
| [`examples/settings_screen.py`](examples/settings_screen.py) | The shared LOOK, COLOUR and DIMMER rows, plus a setting of the app's own. |
| [`examples/playing_screen.py`](examples/playing_screen.py) | A cassette in dots, turning reels, a counter, a colour picture on top, frame pacing. |
| [`examples/custom_look.py`](examples/custom_look.py) | A new look, tried out from an app. |
| [`examples/glass_shell.py`](examples/glass_shell.py) | A clear shell over a background (glass), `Screen`, and partial frames. |
| [`examples/live_screen.py`](examples/live_screen.py) | A small screen streamed live, shown 3 times as big with `LivePicture`. |

Every example runs headless for a few frames when `BRICK_UI_FRAMES` is set, and the tests run them all.

## Speed

Moving screens are capped at `style.FRAME_RATE`, 30 frames a second, shown on every second vsync so they never
judder; a still screen draws nothing. An app can set 60. Measured on the Brick as a Port, a moving screen at the
30 cap (median ms a frame of draw, look and show, and CPU; brick-ui 0.3.1 then 0.4.1):

| Look | GPU path | Software path |
|---|---|---|
| plain | 23.3 then 22.6 ms, 73% then 71% CPU | 22.9 then 22.1 ms, 74% then 69% CPU |
| VFD | 27.1 then 22.0 ms, 81% then 72% CPU | 37.7 then 32.2 ms, 100% CPU (25 fps) |
| dot-matrix | 23.9 then 23.4 ms, 75% then 73% CPU | 59.2 then 45.9 ms, 100% CPU (21 fps) |

So use the GPU path (`Screen`). When only small parts move, pass them (`screen.show(p, changed=[rects])`): a tape
screen's CPU time halves on the GPU path and drops 3 to 5 times on the software path. Glass is baked over frames,
3 ms at most a frame. Details and every table: [docs/speed-and-battery.md](docs/speed-and-battery.md) and
[bench/](bench/).

**Native core.** The looks' full-frame pixel work can run in C (`brick_ui/native/`, one small library a machine,
built with zig and shipped for aarch64, armv7hf and x86_64). The VFD finish on the software path drops from about
34 to 20 ms a frame on the Brick. Where there is no library, brick-ui runs in Python as before;
`brick_ui.native.status()` says which. Other hardware, one line from the repo:

```
zig cc -O3 -shared -fPIC -fno-sanitize=all -s -o brick_ui/native/_bui_native-<machine>.so brick_ui/native/_bui_native.c
```

See [docs/native.md](docs/native.md).

## Install

brick-ui is not on PyPI. Each app keeps its own pinned copy of the `brick_ui` folder (see below), so the only
thing to install is pygame. Pillow is optional: only needed if your app passes PIL images to brick-ui.

```
git clone https://github.com/Clinteastman/brick-ui
cd brick-ui
python -m pip install pygame==2.5.2
```

## Put a pinned copy in your app

Each app carries its own copy of `brick_ui`, so it runs alone on the Brick and updating one app never changes
another. `tools/sync.py` writes the copy and a `VENDORED.json` beside it (version, brick-ui commit, date, and a
sha256 of every file).

```
python tools/sync.py ../my-app                                  # copy into my-app/brick_ui
python tools/sync.py ../my-app --into vendor/brick_ui           # or somewhere else inside the app
python tools/sync.py ../my-app --into vendor/brick_ui --check   # exit 1 if the copy was edited
```

**Never edit the copy in your app.** Make the change in brick-ui, then sync again. A copy with local edits is not
overwritten unless you pass `--force`. See [docs/vendoring.md](docs/vendoring.md).

## Documentation

- [docs/README.md](docs/README.md): the map of every page.
- Features: [looks](docs/looks.md), [COLOUR](docs/colour.md), [DIMMER](docs/dimmer.md),
  [the settings file](docs/settings.md), [the Painter](docs/painter.md), [parts](docs/parts.md),
  [buttons](docs/inputs.md), [dots](docs/dots.md), [pictures](docs/pictures.md),
  [frame pacing](docs/pacer.md), [glass](docs/glass.md), [speed and battery](docs/speed-and-battery.md),
  [the native core](docs/native.md).
- [docs/api.md](docs/api.md): every public function and class.
- [docs/cookbook.md](docs/cookbook.md): a list screen, a settings screen, a playing screen, a clear shell with
  partial frames, a screen streamed live, a new look, a new COLOUR.
- [docs/design-rules.md](docs/design-rules.md): the rules every look and screen keeps.
- [docs/llm-guide.md](docs/llm-guide.md) and [llms.txt](llms.txt): one read for a language model writing a
  brick-ui app.

## Tests and the gallery

```
python -m venv .venv
.venv/Scripts/python -m pip install pygame==2.5.2 pytest pillow numpy     # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m pytest
.venv/Scripts/python tools/gallery.py      # redraws gallery/; exits 1 if any text is below the contrast bar
```

Everything runs headless (`SDL_VIDEODRIVER=dummy`). See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT, see [LICENSE](LICENSE). [NOTICE](NOTICE) lists what is used but not included (pygame, the DejaVu fonts if the
system has them, Pillow). Changes are in [CHANGELOG.md](CHANGELOG.md).
