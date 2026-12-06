"""A new look, tried out from an app before it goes into brick-ui: "Mono", a green-screen monitor.

    python examples/custom_look.py

It shows how a look is made: COLOUR presets, map_colour() for each colour the screen draws, and finish() laid
over the frame. The scan lines are made once (prepare), so finish() is one blit. Up and down move, left and
right change the COLOUR, Y steps the DIMMER, B quits.

To ship a look, move the class into brick_ui/looks/<name>.py and add it to LOOKS in brick_ui/looks/__init__.py
(see docs/cookbook.md). Registering it at run time, as here, is only for trying it out: other apps will not know
it, and show plain instead.
BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless that way).
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import Painter, inputs, looks, parts  # noqa: E402
from brick_ui.looks.base import TEXT_FROM, Preset  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.parts import Row  # noqa: E402
from brick_ui.style import AMBER, H, W  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit

LINE_EVERY = 3  # a dark scan line every 3 px
LINE_KEEP = 0.7  # a scan line lets 70% of the light through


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


def register() -> None:
    """For trying it out only: add Mono to this run's looks."""
    looks.LOOKS["mono"] = Mono
    if "mono" not in looks.READY:
        looks.READY = looks.READY + ("mono",)


def main() -> None:
    register()
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    look = looks.make("mono")
    p = Painter(screen, look)
    pacer = Pacer(look)
    keys = inputs.Inputs()
    keys.open()
    rows = [Row("Readable", "Text, dim text and accent stay at 3:1 at every DIMMER step"),
            Row("One colour", "As a real monochrome monitor"), Row("Scan lines", "Made once, one blit a frame")]
    sel, turns, running = 0, 0, True
    while running:
        now = time.monotonic()
        pairs = [pair for event in pacer.events() for pair in keys.feed(event, now)] + keys.repeats(now)
        for button in inputs.presses(pairs):
            if button in ("quit", "b"):
                running = False
            elif button in ("up", "down"):
                sel = (sel + (1 if button == "down" else -1)) % len(rows)
            elif button in ("left", "right"):
                names = Mono.colours()
                way = 1 if button == "right" else -1
                look.set_colour(names[(names.index(look.preset.name) + way) % len(names)])
            elif button == "y":
                look.set_dimmer(looks.next_dimmer(look.dimmer))
            pacer.wake()
        if pacer.due():
            p.header("Mono look", right="%s, dimmer %d" % (look.preset.title, look.dimmer))
            parts.list_rows(p, rows, sel)
            p.footer([("dpad", "Move, colour"),("y", "Dimmer"), ("b", "Quit")])
            p.finish()
            pygame.display.flip()
        turns += 1
        running = running and turns != FRAMES
    pygame.quit()


if __name__ == "__main__":
    main()
