# brick-ui for language models

One page to read before writing a brick-ui app. It covers the API you need, the conventions, the do's and don'ts,
and a full working app. For every argument of every function, see [api.md](api.md).

## What brick-ui is

A pygame UI library for apps on the TrimUI Brick handheld (KNULLI Linux, aarch64, Python 3.12, pygame 2.5.2,
1024 x 768 screen). It gives:

- a `Painter` that draws text (5 x 7 pixel capitals at sizes 2, 3, 4), shapes, the title, the button hints,
- screen parts: lists, settings rows, menus, questions, toasts, chips, item rows and cards, a first screen, hold
  to confirm, progress, an on-screen keyboard,
- display looks the user picks: `plain`, `vfd` (80s hi-fi VFD) and `dotmatrix` (blue car-stereo LCD), each with
  COLOUR presets and a 4-step DIMMER, saved in one file all apps share,
- button handling for the Brick's controller (and a PC keyboard),
- a `Pacer` that draws only when something changed,
- line pictures, big numbers, dials, shapes and pictures made of dots.

brick-ui lays out at 1024 x 768 only (in 0.7.2); `Screen` scales the frame to fit other screens. Apps run on a desktop too, for development.

## The shape of every app

```python
import time
import pygame
from brick_ui import Painter, inputs, parts, settings
from brick_ui.pacer import Pacer
from brick_ui.parts import Row
from brick_ui.style import H, W

pygame.init()
screen = pygame.display.set_mode((W, H))
display = settings.Settings("my-app")        # the shared LOOK, COLOUR and DIMMER
look = display.look()
p = Painter(screen, look)                    # all drawing goes through p
keys = inputs.Inputs()
keys.open()
pacer = Pacer(look)

running = True
while running:
    now = time.monotonic()
    pairs = [pair for event in pacer.events(moving=False) for pair in keys.feed(event, now)] + keys.repeats(now)
    for button in inputs.presses(pairs):     # "a", "b", "up", ..., "quit"
        if button == "quit":
            running = False
        ...                                  # change your state
        pacer.wake()                         # the screen must be drawn again
    if pacer.due(moving=False):
        p.header("Title", right="small note")    # clears the screen, draws the title
        ...                                      # draw the body with parts.* and p.*
        p.footer([("a", "Open"), ("b", "Back")])
        p.finish()                               # ALWAYS last: lays the look over the frame
        pygame.display.flip()
pygame.quit()
```

Keep state in your own variables or objects. Each frame draws the whole screen again from that state.

## Do

- **Draw through the Painter:** `p.text`, `p.rect`, `p.line`, `p.lines`, `p.circle`, `p.polygon`, `p.fill`,
  `p.rule`, `p.box`. Every colour then goes through the look.
- **End every frame with `p.finish()`**, then `pygame.display.flip()`. Not `look.finish()`.
- **Or open the screen with `Screen.open()` and end every frame with `screen.show(p)`** instead (no `p.finish()`, no
  `flip()`). It does the look on the GPU when there is one, about 2 to 3 times faster for VFD and dot-matrix on the
  Brick, and falls back to the CPU by itself. Draw on `screen.surface`. Load pictures with `screen.ready(surf)`, not
  `convert_alpha()` (that fails on the GPU path: there is no display mode).
- **When only small parts move** (reels, a counter), make the Painter with `partial=True`, draw only those parts
  and pass them: `screen.show(p, changed=[rects])` (or `p.finish(changed=[rects])`). VFD and dot-matrix then cost about what plain costs. Every
  pixel of each rect must be drawn, nothing outside them; add things on top (`p.picture`, `p.keep`) every frame they
  show. A picture on top that you redraw in place: `screen.changed(surf)`, not `screen.forget(surf)`.
  After a new look, COLOUR or DIMMER, draw the whole frame again and pass no `changed=` (colours are mapped as
  they are drawn).
- **When the app draws the whole frame each time, does not track what changed, and the screen is mostly still**
  (a menu, an idle player, a progress bar), pass `changed="auto"`. Not for a screen that scrolls every frame: the
  check costs 3 to 5 ms a frame on the Brick:
  `screen.show(p, "auto")` (or `p.finish("auto")`). The Painter compares the frame with the last one, finishes
  only the changed bands, and shows nothing when nothing changed. A picture on top redrawn in place (same object):
  call `p.changed_on_top()` (and `screen.changed(surf)` on the GPU path).
- **Draw with the house palette** from `brick_ui.style`: `INK` text, `DIM` second lines and help, `AMBER` the one
  accent (chosen item, titles, values that are on, warnings), `LINE` rules, `BG` black.
- **Use the parts** (`parts.list_rows`, `parts.settings`, `parts.menu`, `parts.question`, `parts.toast`,
  `parts.item_rows`, `parts.home`, ...) before drawing your own.
- **Use the Pacer.** Call `pacer.wake()` when state changes. Pass `moving=True` only while something animates by
  itself (playing, a filling hold bar, a moving picture). Moving screens run at `style.FRAME_RATE` (30). To offer 60,
  set `brick_ui.style.FRAME_RATE = 60` once at start; do not put a rate into each screen. With a `Screen`, pass it:
  `Pacer(look, screen=screen)` paces frames to the vsync so 30 never judders.
- **Handle `"quit"`.** It comes from Start + Select, Esc, or closing the window.
- **Show button hints** on every screen with `p.footer([...])`.
- **Take the look from the shared settings** (`settings.Settings("my-app").look()`), and offer the shared rows
  (`settings.shown(display)`, `settings.press_row(...)`) on your settings screen.
- **After the look changes:** `look = display.apply(look)`, then `p.look = look` and `pacer.set_look(look)`.
- **Show colour pictures with `p.picture(img, box)`.** They keep their true colours on top of the look. Make the
  picture once and pass the same object every frame.
- **A picture that changes every frame** (a device's screen streamed over USB): `live = LivePicture(surf)` once,
  then each frame `live.changed(rects)` and `live.draw(p, box)`. Not `p.picture()` with `forget_picture()`.
- **Draw still dot shapes once** with `dots.layer(size, look, draw)` and blit the layer each frame. Make it again
  when the look, COLOUR or DIMMER changes.
- **Ask before anything that cannot be undone:** `parts.question()`, or hold A (`Hold` and `parts.hold_bar()`).
- **Write plain short words** on screen. The letters are capitals only; the Painter upper-cases for you.

## Don't

- **Don't call `pygame.draw` on the screen.** It skips the look, so colours are wrong in VFD and dot-matrix.
  (Drawing on your own picture surface, then showing it with `p.picture()`, is fine.)
- **Don't forget `p.finish()`**, and don't call it twice in a frame.
- **Don't draw every loop turn.** Only when `pacer.due()` says so.
- **Don't edit the vendored copy** of `brick_ui` in an app. Change brick-ui itself, then run
  `python tools/sync.py <app>` again. Add your own line pictures with `@pictures.picture("name")` in app code.
- **Don't hard-code look colours** (phosphor green, dot blue). Draw in the house palette; the look maps it.
- **Don't put text in picture colours** (`BLUE`, `GREEN`, `RED`). They are for line pictures, chips and stripes.
- **Don't do pixel-by-pixel work per frame**, and don't redo big dot pictures every frame.
- **Don't save your app's own settings in the shared settings file.** Use your own file.
- **Don't use another screen size.** brick-ui 0.7.2 lays out for 1024 x 768 (`style.W`, `style.H`).

## The API you need most

| Want | Call |
|---|---|
| a look from the user's choice | `settings.Settings("my-app").look()` |
| a look by name | `looks.make("vfd", dimmer=4, colour=None)` |
| clear the screen and title it | `p.header(title, right="")` |
| button hints | `p.footer([("a", "Open"), ("b", "Back")])` |
| text | `p.text(x, y, text, p.body, INK, right=False, centre=False)`; fonts `p.small`, `p.body`, `p.big` |
| fit or wrap text | `p.fit(text, width)`, `p.wrap(text, width)` |
| a list | `fits = parts.list_rows(p, [Row(label, sub, right)], sel)` |
| settings rows | `parts.settings(p, [(name, value, what)], cursor)` |
| the shared display rows | `settings.shown(display)`, `settings.press_row(display, name, button)` |
| a menu, question, toast | `parts.menu(p, title, [(label, value)], sel)`, `parts.question(p, text)`, `parts.toast(p, msg)` |
| why a list is empty | `parts.empty(p, text, error=False)` |
| text blocks with labels | `parts.sections(p, [(text, colour)], x, y, width, bottom)` |
| items with pictures | `parts.item_rows(p, [Item(...)], sel)`, `parts.item_cards(p, items, sel)` |
| pick one of many pictures | `parts.picture_grid(p, [Pic(label, image)], sel, cols, rows)`, `sel = parts.grid_move(sel, n, cols, button)` |
| the first screen | `parts.home(p, [Tile(label, picture, colour, about, value, counts)], sel, t)` |
| hold A to confirm | `Hold()`, `hold.press(name, now)`, `hold.release(name)`, `hold.done(now)`, `parts.hold_bar(p, hold.held(now), verb)` |
| progress | `parts.progress(p, x, y, width, done, total)`, `parts.work(p, status, done, total)` |
| keyboard | `KeyboardState()`, `kb.press(button)`, `draw_keyboard(p, kb)`, `p.footer(kb.hints())` |
| a colour picture | `p.picture(img, pygame.Rect(...))` |
| a picture changed every frame | `live = LivePicture(surf)`; each frame `live.changed(rects)`, `live.draw(p, box)` |
| what is behind, through glass | `b = glass.Glass(height, bend=7, ...).bake(behind)`; each frame `p.glass(b, at, ms=3)`; after a change `b.dirty(rect)` ([glass.md](glass.md)) |
| a line picture | `pictures.pictogram(p, name, cx, cy, size, colour, on=True, t=seconds)` |
| a big number | `pictures.big_number(p, x, y, "42", 84, colour, right=False)` |
| dots | `dots.ring`, `dots.line`, `dots.round_rect`, `dots.fill`, `dots.block`, `dots.picture`, `dots.layer` |
| buttons | `keys.feed(event, now)`, `keys.repeats(now)`, `inputs.presses(pairs)` |
| pacing | `pacer.events(moving)`, `pacer.due(moving)`, `pacer.wake()`, `pacer.set_look(look)` |

Button names: `a b x y l1 r1 l2 r2 select start logo up down left right quit`. On a PC: arrows, Enter (A),
Backspace (B), X, Y, Q (L1), E (R1), minus (L2), equals (R2), Tab (Select), Space (Start), L (logo), Esc (quit).

Layout: margins `LEFT` 40 and `RIGHT` 984; the body from `TOP` 96 to `BOTTOM` 700. Text is placed by its top.

## Testing an app headless

```
SDL_VIDEODRIVER=dummy BRICK_UI_SETTINGS=/tmp/settings.json python main.py
```

`SDL_VIDEODRIVER=dummy` needs no screen. `BRICK_UI_SETTINGS` keeps the run off the user's own settings file. The
examples also stop by themselves after `BRICK_UI_FRAMES` turns of their loop; copy that idea so your tests can run
the app.

## A full worked app

[`examples/list_app.py`](../examples/list_app.py): a long list with paging, a detail screen, a question before
deleting, and a toast. The tests run it, so it works with this version.

<!-- from examples/list_app.py -->
```python
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import Painter, inputs, parts, settings  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.parts import Row  # noqa: E402
from brick_ui.style import BOTTOM, DIM, H, INK, LEFT, RIGHT, TOAST_S, TOP, W  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit

FRUIT = ["Apple", "Apricot", "Banana", "Blackberry", "Blueberry", "Cherry", "Clementine", "Damson", "Date", "Fig",
         "Gooseberry", "Grape", "Greengage", "Kiwi", "Lemon", "Lime", "Lychee", "Mango", "Melon", "Nectarine",
         "Orange", "Peach", "Pear", "Plum", "Quince", "Raspberry", "Rhubarb", "Strawberry"]


class App:
    def __init__(self, screen: pygame.Surface):
        self.look = settings.Settings("list-app").look()
        self.p = Painter(screen, self.look)
        self.pacer = Pacer(self.look)
        self.items = list(FRUIT)
        self.sel = 0
        self.fits = 10  # how many rows a page holds; list_rows() says
        self.screen = "list"  # "list", "detail" or "ask"
        self.toast = ""
        self.toast_until = 0.0
        self.running = True

    # ---- buttons
    def press(self, button: str, now: float) -> None:
        if button == "quit":
            self.running = False
        elif self.screen == "ask":
            if button == "a":
                gone = self.items.pop(self.sel)
                self.sel = max(0, min(self.sel, len(self.items) - 1))
                self.toast, self.toast_until = "Deleted %s." % gone, now + TOAST_S
            if button in ("a", "b"):
                self.screen = "list"
        elif self.screen == "detail":
            if button == "b":
                self.screen = "list"
        elif button == "b":
            self.running = False
        elif self.items:
            step = {"up": -1, "down": 1, "l1": -self.fits, "r1": self.fits}.get(button)
            if step:
                self.sel = max(0, min(len(self.items) - 1, self.sel + step))
            elif button == "a":
                self.screen = "detail"
            elif button == "x":
                self.screen = "ask"
        self.pacer.wake()  # any button may change the screen

    # ---- drawing
    def draw(self) -> None:
        p = self.p
        if self.screen == "detail":
            name = self.items[self.sel]
            p.header(name)
            parts.sections(p, [("A fruit from the list.", INK),
                                ("Name\t%s\nLetters\t%d\nPlace\t%d of %d" % (name, len(name), self.sel + 1,
                                                                            len(self.items)), INK),
                                ("Press B to go back.", DIM)], LEFT, TOP + 4, RIGHT - LEFT, BOTTOM)
            p.footer([("b", "Back")])
        else:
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


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    keys = inputs.Inputs()  # held up, down, L2 and R2 repeat
    keys.open()
    app = App(screen)
    turns = 0
    while app.running:
        now = time.monotonic()
        pairs = [pair for event in app.pacer.events() for pair in keys.feed(event, now)] + keys.repeats(now)
        for button in inputs.presses(pairs):
            app.press(button, now)
        if app.toast and now > app.toast_until:
            app.toast = ""
            app.pacer.wake()
        if app.pacer.due():
            app.draw()
        turns += 1
        app.running = app.running and turns != FRAMES
    pygame.quit()


if __name__ == "__main__":
    main()
```

More: [`examples/settings_screen.py`](../examples/settings_screen.py),
[`examples/custom_look.py`](../examples/custom_look.py),
[`examples/glass_shell.py`](../examples/glass_shell.py) (glass, `Screen` and partial frames) and
[cookbook.md](cookbook.md).
