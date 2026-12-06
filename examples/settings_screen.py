"""A settings screen: the shared LOOK, COLOUR and DIMMER rows, then one setting of the app's own.

    python examples/settings_screen.py

Up and down choose a row; left, right or A change it. Y steps the DIMMER round, like the button on an old hi-fi.
B quits. The choice is saved in the shared settings file, so every brick-ui app shows it.
BRICK_UI_FRAMES=5 stops it after 5 turns of the loop (the tests run it headless that way).
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # only here: brick_ui is one folder up

import pygame  # noqa: E402

from brick_ui import Painter, inputs, looks, parts, settings  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.style import H, W  # noqa: E402

FRAMES = int(os.environ.get("BRICK_UI_FRAMES", "0"))  # 0: run until quit


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    display = settings.Settings("settings-example")
    look = display.look()
    p = Painter(screen, look)
    pacer = Pacer(look)
    keys = inputs.Inputs()
    keys.open()
    sounds = False  # the app's own setting, kept by the app (not in the shared file)
    cursor, turns, running = 0, 0, True
    while running:
        now = time.monotonic()
        pairs = [pair for event in pacer.events() for pair in keys.feed(event, now)] + keys.repeats(now)
        for button in inputs.presses(pairs):
            shown = settings.shown(display)  # LOOK, COLOUR, DIMMER, MESH (VFD only), This app only
            shared = len(shown)
            if button in ("quit", "b"):
                running = False
            elif button in ("up", "down"):
                cursor = (cursor + (1 if button == "down" else -1)) % (shared + 1)
            elif button == "y":
                display.set("dimmer", looks.next_dimmer(display.dimmer))
                look = display.apply(look)
            elif button in ("left", "right", "a"):
                if cursor < shared:
                    if settings.press_row(display, shown[cursor][0], button):
                        look = display.apply(look)  # the same object unless the LOOK itself changed
                else:
                    sounds = not sounds
            p.look = look
            pacer.set_look(look)  # also wakes the pacer, so the screen is drawn again
        if pacer.due():
            rows = settings.shown(display) + [("Sounds", "On" if sounds else "Off", "Clicks when you move.")]
            p.header("Display")
            parts.settings(p, rows, cursor)
            p.footer([("dpad", "Change"), ("y", "Dimmer"), ("b", "Back")])
            p.finish()
            pygame.display.flip()
        turns += 1
        running = running and turns != FRAMES
    pygame.quit()


if __name__ == "__main__":
    main()
