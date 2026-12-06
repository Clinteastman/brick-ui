"""The smallest brick-ui app: a list you move through, in whatever LOOK the user chose.

    python examples/hello.py

Up and down move, B quits (so do Start + Select, Esc, or closing the window).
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
from brick_ui.style import H, W  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit


def main() -> None:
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
        turns += 1
        running = running and turns != FRAMES
    pygame.quit()


if __name__ == "__main__":
    main()
