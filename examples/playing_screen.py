"""A playing screen: a cassette drawn in dots with turning reels, a time counter, and a colour picture on top.

    python examples/playing_screen.py

A plays and pauses, Y steps the DIMMER, B quits. While it plays, the Pacer draws 24 frames a second; paused, it
draws nothing and sleeps. The still parts of the cassette are drawn once into a layer and blitted each frame.
BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless that way).
"""

import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import Painter, dots, inputs, looks, pictures, settings  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.style import AMBER, DIM, FPS_REELS, GREEN, H, INK, LEFT, RIGHT, TOP, W  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit

BODY = pygame.Rect(LEFT + 10, TOP + 20, 600, 380)  # the cassette, on screen
HUBS = (170, 430)  # the reels' middles, across the cassette


def draw_cassette(p: Painter) -> None:
    """The parts that never move, in the cassette's own coordinates (0, 0 is its top left)."""
    box = pygame.Rect(0, 0, BODY.w, BODY.h).inflate(-8, -8)

    def inside(x, y):  # dim dots everywhere but the two windows round the reels
        return all(math.dist((x, y), (cx, 190)) > 70 for cx in HUBS)

    dots.fill(p, box.inflate(-16, -16), inside)
    dots.round_rect(p, box, 30)
    dots.block(p, box.right - 110, 40, ["01100110", "11111111", "11111111", "01111110", "00111100", "00011000"])


def cover_picture() -> pygame.Surface:
    """A stand-in album cover. Drawing on your own picture with pygame.draw is fine: it is not the screen."""
    s = pygame.Surface((200, 200))
    for y in range(200):
        s.fill((40 + y // 2, 30, 120 - y // 3), (0, y, 200, 1))
    pygame.draw.circle(s, (255, 200, 80), (130, 70), 36)
    return s


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    display = settings.Settings("playing-example")
    look = display.look()
    p = Painter(screen, look)
    pacer = Pacer(look, fps=FPS_REELS)
    keys = inputs.Inputs()
    keys.open()
    cover = cover_picture()  # made once: pictures are kept by the object
    layer, layer_for = None, None
    playing, played, last = True, 0.0, time.monotonic()
    turns, running = 0, True
    while running:
        now = time.monotonic()
        if playing:
            played += now - last
        last = now
        pairs = [pair for event in pacer.events(moving=playing) for pair in keys.feed(event, now)]
        for button in inputs.presses(pairs + keys.repeats(now)):
            if button in ("quit", "b"):
                running = False
            elif button == "a":
                playing = not playing
            elif button == "y":
                display.set("dimmer", looks.next_dimmer(display.dimmer))
                look = display.apply(look)
                p.look = look
                pacer.set_look(look)
            pacer.wake()
        if pacer.due(moving=playing):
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
            p.footer([("a", "Pause" if playing else "Play"), ("y", "Dimmer"), ("b", "Back")])
            p.finish()
            pygame.display.flip()
        turns += 1
        running = running and turns != FRAMES
    pygame.quit()


if __name__ == "__main__":
    main()
