"""Draw only when something changed, at the lowest smooth rate, and sleep in between: easy on the battery.

    pacer = Pacer(look)
    while running:
        for event in pacer.events(moving=playing):     # waits here: briefly when moving, longer when still
            ... handle it; if it changes the screen: pacer.wake()
        if pacer.due(moving=playing):                  # True on a change, or every frame while moving
            ... draw the screen ...
            p.finish()
            pygame.display.flip()

- Nothing moving and nothing changed: no frame is drawn at all, and events() blocks in pygame.event.wait() for up
  to 1/idle s (default FPS_REST), so the CPU sleeps. Held-button repeats and clocks still get a turn that often.
- Moving (a playing tape, a moving picture): frames at fps (default style.FRAME_RATE, 30; pass FPS_REELS for
  reels), never faster, whatever the display could do.
- Given the Screen on the GPU path (Pacer(look, screen=screen)), moving frames are paced to the screen's refresh:
  every second vsync for 30 on a 60 Hz panel, so they are evenly spaced and never judder. A rate that is not a
  whole step of the refresh goes down to the next one (24 on 60 Hz: every third vsync, 20 a second). Each frame
  starts so that it lands half a refresh before its vsync, going by how long recent frames took.
- wake() also tells the look (look.changed()), so a look that keeps work between frames (the VFD's glow) redoes
  it on the very next frame instead of up to two frames late.
"""

from __future__ import annotations

import math
import time

import pygame

from . import style
from .style import FPS_REST


class Pacer:
    def __init__(self, look=None, fps: float | None = None, idle: float = FPS_REST, clock=time.monotonic,
                 screen=None):
        self.look = look
        self.fps = fps or style.FRAME_RATE
        self.idle = idle
        self.clock = clock
        self.screen = screen
        self.dirty = True  # the first frame is always drawn
        self.next = 0.0  # when the next moving frame is due
        self.drawn = 0
        self._began = None  # when the last frame was started (to learn how long frames take)
        self._seen = None  # the last vsync seen from the screen
        self._took: list = []  # how long recent frames took to make, start to ready (the vsync wait left out)

    def synced(self) -> bool:
        """Whether frames are paced to the screen's vsync (a Screen on the GPU path)."""
        s = self.screen
        return s is not None and getattr(s, "mode", "") == "gpu" and bool(getattr(s, "refresh", 0))

    def _follow_vsync(self) -> None:
        """After a frame is shown: plan the next one to land on the vsync `step` refreshes on."""
        shown = getattr(self.screen, "shown_at", None)
        if shown is None or shown == self._seen:
            return
        self._seen = shown
        ready = getattr(self.screen, "ready_at", None)
        if self._began is not None and ready is not None and ready >= self._began:
            self._took = (self._took + [ready - self._began])[-8:]
        period = 1 / self.screen.refresh
        step = max(1, math.ceil(self.screen.refresh / self.fps - 0.01))
        took = sorted(self._took)
        middle, least = (took[len(took) // 2], took[0]) if took else (0.0, 0.0)
        # ready half a refresh before the vsync `step` on, going by the median frame; and never so early that even
        # the quickest recent frame would be ready before the vsync before it (that would show it a refresh early)
        start = max((step - 0.5) * period - middle, (step - 1) * period - least + 0.001, 0.0)
        self.next = shown + start

    def wake(self) -> None:
        """The screen changed: draw it on the next due()."""
        self.dirty = True
        if self.look is not None:
            self.look.changed()

    def set_look(self, look) -> None:
        self.look = look
        self.wake()

    def due(self, moving: bool = False) -> bool:
        """True if a frame should be drawn now (and counts it as drawn)."""
        if moving and self.synced():
            self._follow_vsync()
        now = self.clock()
        if self.dirty or (moving and now >= self.next):
            self.dirty = False
            if not (moving and self.synced()):
                step = 1 / self.fps
                self.next = self.next + step if moving and self.next + step > now else now + step  # no catch-up
            self._began = now
            self.drawn += 1
            return True
        return False

    def timeout(self, moving: bool = False) -> float:
        """How long events() may wait, in seconds."""
        if self.dirty:
            return 0.0
        if moving and self.synced():
            self._follow_vsync()
        if moving:
            return max(0.0, self.next - self.clock())
        return 1 / self.idle

    def events(self, moving: bool = False) -> list:
        """The events waiting, waiting first for up to timeout() if there are none (sleeping, not spinning)."""
        got = pygame.event.get()
        if got:
            return got
        ms = int(self.timeout(moving) * 1000)
        if ms <= 0:
            return []
        first = pygame.event.wait(ms)
        return [first] + pygame.event.get() if first.type != pygame.NOEVENT else []
