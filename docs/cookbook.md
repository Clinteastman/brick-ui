# Cookbook

Worked recipes. The code here is copied from the [examples](../examples/), which the tests run, so it works.

Every app has the same skeleton: make the screen, a look, a Painter, the buttons and a Pacer, then loop.

<!-- from examples/hello.py -->
```python
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    look = settings.Settings("hello").look()  # the LOOK, COLOUR and DIMMER all apps share
    p = Painter(screen, look)  # every colour goes through the look
    keys = inputs.Inputs()
    keys.open()
    pacer = Pacer(look)  # draws only when something changed
```

## A list screen

From [`examples/list_app.py`](../examples/list_app.py): a long list with paging, a detail screen, a question
before deleting, and a toast.

Buttons change the state, then wake the Pacer:

<!-- from examples/list_app.py -->
```python
        elif self.items:
            step = {"up": -1, "down": 1, "l1": -self.fits, "r1": self.fits}.get(button)
            if step:
                self.sel = max(0, min(len(self.items) - 1, self.sel + step))
            elif button == "a":
                self.screen = "detail"
            elif button == "x":
                self.screen = "ask"
        self.pacer.wake()  # any button may change the screen
```

The list draws from plain `Row`s. `list_rows()` returns how many rows a page holds, which L1 and R1 page by. A
question box goes over the list, and a toast over everything:

<!-- from examples/list_app.py -->
```python
            p.header("Fruit", right="%d kinds" % len(self.items))
            if self.items:
                rows = [Row(name, "%d letters" % len(name), "new" if n < 2 else "", data=name)
                        for n, name in enumerate(self.items)]
                self.fits = parts.list_rows(p, rows, self.sel)
            else:
                parts.empty(p, "Nothing left. Every fruit was deleted.")
            p.footer([("a", "Open"), ("x", "Delete"), ("l1", "Page"), ("b", "Quit")])
            if self.screen == "ask":
                parts.question(p, "Delete %s from the list?" % self.items[self.sel], "Delete", "Keep")
        if self.toast:
            parts.toast(p, self.toast)
        p.finish()
        pygame.display.flip()
```

A toast goes away by itself, so the loop checks the clock and wakes the Pacer when it is time:

<!-- from examples/list_app.py -->
```python
        if app.toast and now > app.toast_until:
            app.toast = ""
            app.pacer.wake()
```

For a list of things with pictures and facts, use `parts.item_rows()` or `parts.item_cards()` with `Item`s
instead (see [parts.md](parts.md#chips-items-and-cards)).

## A settings screen

From [`examples/settings_screen.py`](../examples/settings_screen.py): the shared LOOK, COLOUR, DIMMER and "This
app only" rows, then a setting of the app's own.

<!-- from examples/settings_screen.py -->
```python
        for button in inputs.presses(pairs):
            shared = len(settings.ROWS)  # LOOK, COLOUR, DIMMER, This app only
            if button in ("quit", "b"):
                running = False
            elif button in ("up", "down"):
                cursor = (cursor + (1 if button == "down" else -1)) % (shared + 1)
            elif button == "y":
                display.set("dimmer", looks.next_dimmer(display.dimmer))
                look = display.apply(look)
            elif button in ("left", "right", "a"):
                if cursor < shared:
                    if settings.press(display, cursor, button):
                        look = display.apply(look)  # the same object unless the LOOK itself changed
                else:
                    sounds = not sounds
            p.look = look
            pacer.set_look(look)  # also wakes the pacer, so the screen is drawn again
        if pacer.due():
            rows = settings.rows(display) + [("Sounds", "On" if sounds else "Off", "Clicks when you move.")]
            p.header("Display")
            parts.settings(p, rows, cursor)
            p.footer([("dpad", "Change"), ("y", "Dimmer"), ("b", "Back")])
            p.finish()
            pygame.display.flip()
```

The look changes on the very next frame in this app. Other apps show it when they next read the file (when they start, or after `display.reload()`). Keep your own
settings (here "Sounds") in your app's own file, not the shared one.

## A playing screen

From [`examples/playing_screen.py`](../examples/playing_screen.py): a cassette in dots with turning reels, a time
counter, and a colour picture on top. It moves only while playing, at 24 frames a second.

The Pacer is told the rate, and whether it is moving:

<!-- from examples/playing_screen.py -->
```python
    pacer = Pacer(look, fps=FPS_REELS)
```

<!-- from examples/playing_screen.py -->
```python
        pairs = [pair for event in pacer.events(moving=playing) for pair in keys.feed(event, now)]
```

The still parts of the cassette are drawn once into a layer, and made again only when the look changes. The reels
are drawn each frame on top. The counter uses `big_number()`, so it is a 7-segment counter in the VFD look and thin
lines in the others. The cover keeps its true colours:

<!-- from examples/playing_screen.py -->
```python
            if layer_for != (look.name, look.dimmer, look.preset.name):  # the layer is in the look's colours
                layer = dots.layer(BODY.size, look, draw_cassette)
                layer_for = (look.name, look.dimmer, look.preset.name)
            p.header("Now playing", right="Side A")
            p.s.blit(layer, BODY.topleft)
            turn = played * 90  # degrees
            for cx in HUBS:
                x, y = BODY.x + cx, BODY.y + 190
                dots.ring(p, x, y, 56)
                for spoke in range(3):
                    a = math.radians(turn + spoke * 120)
                    dots.line(p, (x + 14 * math.cos(a), y + 14 * math.sin(a)),
                              (x + 44 * math.cos(a), y + 44 * math.sin(a)), AMBER)
            p.text(BODY.x + 40, BODY.bottom - 70, "Song number 2", p.big, INK)
            seconds = int(played)
            pictures.big_number(p, RIGHT, TOP + 20, "%02d%02d" % (seconds // 60 % 100, seconds % 60), 84, GREEN,
                                right=True)
            p.text(RIGHT, TOP + 116, "MIN SEC", p.small, DIM, right=True)
            p.picture(cover, pygame.Rect(RIGHT - 240, TOP + 180, 240, 240))  # true colours, on top of the look
```

## A clear shell over a background, with partial frames

From [`examples/glass_shell.py`](../examples/glass_shell.py): what is behind a clear plastic shell, bent by it,
and a counter that is the only part of the frame drawn again. It uses `Screen`, so it takes the GPU path on the
Brick, and the Pacer paces it to the vsync at `style.FRAME_RATE` (30).

The Painter is told the app will pass `changed=`, and the Glass is made once, while loading. `bake()` returns at
once: the bake is done over the next frames, a few ms each.

<!-- from examples/glass_shell.py -->
```python
    screen = Screen.open()  # the GPU path when SDL has one, else software
    display = settings.Settings("glass-example")
    look = display.look()
    p = Painter(screen.surface, look, partial=True)  # this app passes changed=
    pacer = Pacer(look, screen=screen)  # style.FRAME_RATE (30) while moving, paced to the vsync
```

<!-- from examples/glass_shell.py -->
```python
    g = glass.Glass(glass.slab(SHELL.size, edge=28, radius=36), bend=7, ghost=0.12, blur=2, fresnel=0.35,
                    shine=0.5, tint=(225, 232, 240), tint_amount=0.2, haze=0.08)  # once, while loading
    behind = pygame.Surface(SHELL.size)
    radius = 60
    draw_behind(behind, radius)
    b = g.bake(behind)  # baked over the next frames, a few ms each
```

When something behind changes, draw the change into `behind` and mark that rect: only it, and what the glass
bends it into, is baked again.

<!-- from examples/glass_shell.py -->
```python
        if now - grown > 2 and radius < 140:  # the pack grew: draw the change behind, re-bake that part
            grown, radius = now, radius + 4
            b.dirty(draw_behind(behind, radius))
```

The first frame is drawn whole. After that only the counter is drawn, and `screen.show()` is told so. The glass
is on top, so it is added every frame (on the GPU path it is one texture draw):

<!-- from examples/glass_shell.py -->
```python
        if pacer.due(moving=True):
            if whole:
                p.fill()
                p.header("Glass", right="clear shell")
                p.footer([("y", "Dimmer"), ("b", "Quit")])
            p.rect(BG, COUNTER)  # every pixel of a changed rect is drawn
            p.text(COUNTER.right, COUNTER.y, "%5.1f" % (now - start), p.big, GREEN, right=True)
            p.text(COUNTER.right, COUNTER.y + 70, "SECONDS", p.small, DIM, right=True)
            p.glass(b, SHELL.topleft, ms=3)  # on top: shown every frame, baking up to 3 ms first
            screen.show(p, None if whole else [COUNTER])
            whole = False
```

After a new look, COLOUR or DIMMER, the whole frame is drawn again: colours are mapped by the look as they are drawn, so the header and
footer drawn before would keep the old brightness. The example sets `whole = True` when the DIMMER changes:

<!-- from examples/glass_shell.py -->
```python
                pacer.set_look(look)
                whole = True  # colours are mapped as they are drawn: draw it all at the new DIMMER
```

Things to know:

- The rects must hold every pixel drawn since the last frame, and nothing outside them may have changed. If in
  doubt, draw the whole frame and pass nothing: that is always right. To keep drawing inside a rect, draw with
  `p.s.set_clip(rect)`, and set it back with `p.s.set_clip(None)` before the frame is shown.
- A whole frame gains nothing from `partial=True`. It helps only when a small part changes.
- The look redoes a margin round each rect (the glow's reach: VFD 40 px, dot-matrix 8 px), so many small rects
  far apart cost more than one rect round them. `brick_ui.areas` merges and clips rects.
- When the shell slides on or off the screen, move the baked view: `p.glass(b, new_at)` costs the same anywhere,
  and the bake goes on. If what is behind changes every frame of a slide, do not mark it dirty each frame (the
  bake would never catch up): keep showing the last bake, and mark what changed once the slide stops.
- On the GPU path, a picture on top that you redraw in place (a reel drawn in true colour) gets
  `screen.changed(surf)` after it changes, not `screen.forget(surf)`: the first sends only the new pixels into the
  same texture, the second makes a new one (about 1 ms on the Brick).

## A screen streamed live

From [`examples/live_screen.py`](../examples/live_screen.py): a device's 240 x 240 screen, sent over USB a few
small parts at a time, shown three times as big. Only the parts that changed are scaled up and shown again, and
nothing else on the frame is drawn again after the first. It uses `Screen` and partial frames.

The device's screen is a surface the app keeps and updates in place; the `LivePicture` is made once:

<!-- from examples/live_screen.py -->
```python
    dev = pygame.Surface((240, 240))  # the device's screen, kept and updated in place
    dev.fill((12, 12, 16))
    live = LivePicture(dev)  # once
```

Each frame, tell it what changed (the decoder knows), draw it, and show the frame. The first frame is drawn
whole; after that nothing else on the frame changes, so `changed` is empty: the live picture puts itself back.

<!-- from examples/live_screen.py -->
```python
        if pacer.due(moving=True):
            live.changed(device_frame(dev, now - start))  # only what changed, in the device's own px
            if whole:
                p.fill()
```

<!-- from examples/live_screen.py -->
```python
            live.draw(p, BOX)  # on top of the look, every frame it shows
            screen.show(p, None if whole else [])  # nothing else on the frame was drawn again
            whole = False
```

Things to know:

- The scale is a whole number (720 is 3 times 240): every device pixel is a sharp square block.
- Give `changed()` the rects your decoder wrote. Many small ones are fine: on the GPU path they are merged into at
  most two uploads a frame, on the software path into as few scales as cover them.
- If something else on the screen changes (a readout beside the picture), draw it and pass its rect as usual. The
  live picture's box need not be in `changed`.
- The DIMMER and the looks need nothing from the app: the picture stays in true colours on top of the look and is
  dimmed as a backlight would dim it.

## A screen drawn whole each frame, with `changed="auto"`

An app that draws the whole screen each frame (a list, a progress bar) and does not track what changed passes
`"auto"`. The Painter compares the frame with the last one and finishes and sends only the bands that changed;
when nothing changed, nothing is shown.

```python
    screen = Screen.open()
    p = Painter(screen.surface, look)  # no partial=True needed
    while running:
        if pacer.due(moving=installing):
            p.header("Saved", right="12 firmwares")
            parts.list_rows(p, rows, cursor)
            if installing:
                p.rect(LINE, (LEFT, 640, RIGHT - LEFT, 16))
                p.rect(AMBER, (LEFT, 640, round((RIGHT - LEFT) * done), 16))
            p.footer([("a", "Install"), ("b", "Back")])
            screen.show(p, "auto")  # finds what changed; shows nothing if nothing did
```

Things to know:

- Draw the whole frame every time, as without `"auto"`: the Painter compares all of it.
- A new look, COLOUR or DIMMER is seen by itself: that frame is finished whole.
- A picture on top that you redraw in place (the same surface) is not part of the compare: call
  `p.changed_on_top()` after it changes (and `screen.changed(surf)` on the GPU path). A picture that moves, or a
  new picture object, is seen by itself.
- Still use the Pacer: `"auto"` saves the finish and the flip, not the drawing.
- Use it for mostly still screens. Finding what changed costs 3 to 5 ms a frame on the Brick, so a screen that
  scrolls every frame is cheaper drawn whole (see [speed and battery](speed-and-battery.md)). When the app knows
  a frame changed most of the screen (the chosen line moved), `p.finish()` that frame whole: no check is paid.
- Plain on the CPU path has nothing to save, so `"auto"` there just finishes whole.

## Add a new look

A look is a `Look` subclass with a `name`, a `title`, `PRESETS`, `map_colour()` and `finish()`. This one, from
[`examples/custom_look.py`](../examples/custom_look.py), is a green-screen monitor:

<!-- from examples/custom_look.py -->
```python
class Mono(looks.Look):
    """A monochrome monitor: every colour becomes a brightness of one phosphor; the accent is a paler tint of it.
    A real one could not show colours, so this look does not either."""

    name = "mono"
    title = "Mono"
    PRESETS = (  # the first is the agreed one
        Preset("green", "Green", (90, 255, 120), (210, 255, 170)),
        Preset("white", "White", (220, 225, 230), (255, 255, 255)),
    )

    def __init__(self, dimmer: int = looks.DIMMER_TOP, colour: str | None = None):
        super().__init__(dimmer, colour)
        self.lines = None
        self._size = None

    def map_colour(self, rgb: tuple) -> tuple:
        level = max(rgb) / 255
        tint = self.preset.accent if rgb == AMBER else self.preset.lit

        def make(f):
            return tuple(min(255, round(c * level * f)) for c in tint)

        # floored() keeps text, dim text and the accent at 3:1 contrast at every DIMMER step
        return make(self.floored(make, self.factor(level), max(rgb) >= TEXT_FROM))

    def through(self, drawn) -> tuple:
        """About how a drawn colour looks once the scan lines are over it (for the contrast checks)."""
        mean = ((LINE_EVERY - 1) + LINE_KEEP) / LINE_EVERY
        return tuple(round(c * mean) for c in drawn[:3])

    def prepare(self, size) -> None:
        w, h = size
        self.lines = pygame.Surface((w, h))
        self.lines.fill((255, 255, 255))
        keep = round(255 * LINE_KEEP)
        for y in range(0, h, LINE_EVERY):
            self.lines.fill((keep, keep, keep), (0, y, w, 1))
        self._size = (w, h)

    def finish(self, s: pygame.Surface) -> None:
        if self._size != s.get_size():
            self.prepare(s.get_size())
        s.blit(self.lines, (0, 0), special_flags=pygame.BLEND_MULT)
```

What each part does:

- `map_colour(rgb)` turns one house colour into what the look draws. It is called once per colour, then kept.
- `self.floored(make, f, is_text)` raises the DIMMER factor just enough that text keeps 3:1 contrast. Always use
  it for text colours.
- `through(drawn)` says how a colour ends up after `finish()`, so the contrast checks are honest. Override it if
  `finish()` darkens.
- `prepare(size)` makes the slow parts once. `finish(s)` is only blits and fills.

To ship it in brick-ui:

1. Put the class in `brick_ui/looks/<name>.py`.
2. Add it to `LOOKS` in `brick_ui/looks/__init__.py`. It is then in `READY`, the settings rows and the gallery.
3. Run `python tools/gallery.py`: it draws every screen in the new look and fails if any COLOUR at any DIMMER step
   is below the contrast bar. Look at the pictures.
4. Run `python -m pytest` and `python tools/bench.py` on the Brick. Put the timings in the pull request.
5. Check [design-rules.md](design-rules.md): the look must only do what its real display could.

App screens do not change at all.

## Add a COLOUR preset

Add a `Preset` to the look's `PRESETS` in brick-ui. The first stays the agreed one, so add new ones after it:

```python
class Vfd(Look):
    PRESETS = (
        Preset("bluegreen", "Blue-green", PHOSPHOR, WARM, glass=GLASS),
        ...
        Preset("violet", "Violet", (200, 150, 255), (255, 170, 90), glass=(10, 8, 14)),   # new
    )
```

Then run `python tools/gallery.py`. It redraws `gallery/<look>/colours.png` with the new row and
`gallery/contrast.md` with its numbers, and exits 1 if text, dim text or accent is below 3:1 at any DIMMER step.
If it is, make the colours brighter (or, for the dot-matrix, the unlit dots darker) until it passes. Commit the
new gallery pictures with the change.
