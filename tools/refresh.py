"""How fast the display can show frames at all: empty frames, GPU (vsync on and off) and software flips.

    python3 tools/refresh.py

Prints frames a second. On the Brick this is the ceiling for any app, whatever it draws.
"""

import os
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402
from pygame._sdl2 import video  # noqa: E402


def rate(step, seconds: float = 2.0) -> float:
    t0, n = time.perf_counter(), 0
    while time.perf_counter() - t0 < seconds:
        step(n)
        n += 1
    return n / (time.perf_counter() - t0)


def main() -> None:
    pygame.display.init()
    for vsync in (True, False):
        win = video.Window("refresh", size=(1024, 768), fullscreen_desktop=True)
        r = video.Renderer(win, accelerated=1, vsync=vsync)

        def gpu(n):
            r.draw_color = (n % 255, 0, 0, 255)
            r.clear()
            r.present()

        print("gpu vsync=%s: %.1f fps" % (vsync, rate(gpu)), flush=True)
        del r
        win.destroy()
    s = pygame.display.set_mode((1024, 768), pygame.FULLSCREEN)

    def soft(n):
        s.fill((n % 255, 0, 0))
        pygame.display.flip()

    print("software flip: %.1f fps" % rate(soft), flush=True)
    pygame.quit()


if __name__ == "__main__":
    main()
