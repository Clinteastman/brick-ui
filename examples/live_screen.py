"""A small screen streamed live, shown three times as big: LivePicture and partial frames.

    python examples/live_screen.py

Stands in for a device's 240 x 240 screen sent over USB (the FM-1's): a level meter and a counter change a few
small parts of it every frame. Only those parts are scaled up and shown again; nothing else on the frame is drawn
again. Y steps the DIMMER, B quits. BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless).
"""

import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import LivePicture, Painter, inputs, looks, settings  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.screen import Screen  # noqa: E402
from brick_ui.style import AMBER, DIM, RIGHT  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit

BOX = pygame.Rect(152, 24, 720, 720)  # where the device's screen goes: 240 x 240 at 3 times
METER = pygame.Rect(20, 40, 200, 24)  # parts of the device's own screen that change
DIGITS = pygame.Rect(20, 120, 200, 60)


def device_frame(dev: pygame.Surface, t: float) -> list[pygame.Rect]:
    """What the device sends: its screen redrawn in place, and the rects that changed (as a USB stream gives)."""
    level = round(METER.w * (0.5 + 0.5 * math.sin(t * 3)))
    dev.fill((30, 30, 34), METER)
    dev.fill((80, 220, 120), (METER.x, METER.y, level, METER.h))
    dev.fill((0, 0, 0), DIGITS)
    for i, ch in enumerate("%04d" % (int(t * 10) % 10000)):  # four blocky digits
        x = DIGITS.x + i * 50
        n = int(ch)
        for bit in range(7):
            if (n + bit) % 3:
                dev.fill((255, 150, 30), (x + bit % 3 * 14, DIGITS.y + bit // 3 * 20, 12, 18))
    return [METER, DIGITS]


def main() -> None:
    pygame.init()
    screen = Screen.open()  # the GPU path when SDL has one, else software
    display = settings.Settings("live-example")
    look = display.look()
    p = Painter(screen.surface, look, partial=True)  # this app passes changed=
    pacer = Pacer(look, screen=screen)
    keys = inputs.Inputs()
    keys.open()

    dev = pygame.Surface((240, 240))  # the device's screen, kept and updated in place
    dev.fill((12, 12, 16))
    live = LivePicture(dev)  # once

    start = time.monotonic()
    whole = True  # the first frame is drawn whole
    turns, running = 0, True
    while running:
        now = time.monotonic()
        pairs = [pair for event in pacer.events(moving=True) for pair in keys.feed(event, now)]
        for button in inputs.presses(pairs + keys.repeats(now)):
            if button in ("quit", "b"):
                running = False
            elif button == "y":
                display.set("dimmer", looks.next_dimmer(display.dimmer))
                look = display.apply(look)
                p.look = look
                pacer.set_look(look)
                whole = True  # a new DIMMER: draw the whole frame (colours are mapped as they are drawn)
        if pacer.due(moving=True):
            live.changed(device_frame(dev, now - start))  # only what changed, in the device's own px
            if whole:
                p.fill()
                p.text(RIGHT, 40, "LIVE", p.small, AMBER, right=True)  # hints beside it: it fills the height
                p.text(RIGHT, 80, "Y DIMMER", p.small, DIM, right=True)
                p.text(RIGHT, 110, "B BACK", p.small, DIM, right=True)
            live.draw(p, BOX)  # on top of the look, every frame it shows
            screen.show(p, None if whole else [])  # nothing else on the frame was drawn again
            whole = False
        turns += 1
        running = running and turns != FRAMES
    screen.close()
    pygame.quit()


if __name__ == "__main__":
    main()
