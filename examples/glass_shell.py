"""A clear shell over a background, and a counter that is the only thing redrawn: glass and partial frames.

    python examples/glass_shell.py

A tape pack behind the clear shell grows every two seconds; only that part of the glass is baked again, a few ms
a frame. The counter on the right is the only part of the frame drawn again, so the look redoes only that part.
Y steps the DIMMER, B quits. BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless).
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import Painter, glass, inputs, looks, settings  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.screen import Screen  # noqa: E402
from brick_ui.style import BG, DIM, GREEN, LEFT, RIGHT, TOP  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit

SHELL = pygame.Rect(LEFT, TOP + 20, 560, 340)  # the clear shell, on screen
PACK = (180, 170)  # the tape pack's middle, inside the shell
COUNTER = pygame.Rect(RIGHT - 300, TOP + 20, 300, 120)  # the only part redrawn each frame


def draw_behind(behind: pygame.Surface, radius: int) -> pygame.Rect:
    """What is behind the shell: stripes and a tape pack. Returns the pack's rect."""
    for y in range(0, behind.get_height(), 20):
        behind.fill((70, 60, 50) if y // 20 % 2 else (90, 80, 66), (0, y, behind.get_width(), 20))
    pygame.draw.circle(behind, (40, 26, 18), PACK, radius)
    pygame.draw.circle(behind, (230, 230, 220), PACK, 30)
    return pygame.Rect(0, 0, 2 * radius, 2 * radius).move(PACK[0] - radius, PACK[1] - radius)


def main() -> None:
    pygame.init()
    screen = Screen.open()  # the GPU path when SDL has one, else software
    display = settings.Settings("glass-example")
    look = display.look()
    p = Painter(screen.surface, look, partial=True)  # this app passes changed=
    pacer = Pacer(look, screen=screen)  # style.FRAME_RATE (30) while moving, paced to the vsync
    keys = inputs.Inputs()
    keys.open()

    g = glass.Glass(glass.slab(SHELL.size, edge=28, radius=36), bend=7, ghost=0.12, blur=2, fresnel=0.35,
                    shine=0.5, tint=(225, 232, 240), tint_amount=0.2, haze=0.08)  # once, while loading
    behind = pygame.Surface(SHELL.size)
    radius = 60
    draw_behind(behind, radius)
    b = g.bake(behind)  # baked over the next frames, a few ms each

    start, grown = time.monotonic(), time.monotonic()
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
                whole = True  # colours are mapped as they are drawn: draw it all at the new DIMMER
        if now - grown > 2 and radius < 140:  # the pack grew: draw the change behind, re-bake that part
            grown, radius = now, radius + 4
            b.dirty(draw_behind(behind, radius))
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
        turns += 1
        running = running and turns != FRAMES
    screen.close()
    pygame.quit()


if __name__ == "__main__":
    main()
