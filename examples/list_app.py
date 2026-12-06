"""A list app: a long list with paging, a detail screen, a question before deleting, and a toast.

    python examples/list_app.py

Up and down move (held, they repeat), L1 and R1 page, A opens, X deletes (after a question), B goes back.
BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless that way).
"""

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
