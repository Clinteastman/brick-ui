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
  whole step of the refresh goes down to the next one (24 on 60 Hz: every third vsync, 20 a second). The timer
  runs at exactly that step and is nudged after each frame by how long present() waited for the vsync, so frames
  are ready about half a refresh early and stay there even when the panel runs a little fast or slow.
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
        self._seen = None  # the last vsync seen from the screen

    def synced(self) -> bool:
        """Whether frames are paced to the screen's vsync (a Screen on the GPU path)."""
        s = self.screen
        return s is not None and getattr(s, "mode", "") == "gpu" and bool(getattr(s, "refresh", 0))

    def interval(self) -> float:
        """Seconds between moving frames: 1/fps, or on a synced screen a whole number of refreshes (2 at 30 on
        60 Hz), so the timer and the vsync run at the same rate."""
        if self.synced():
            return max(1, math.ceil(self.screen.refresh / self.fps - 0.01)) / self.screen.refresh
        return 1 / self.fps

    def _follow_vsync(self) -> None:
        """After a frame is shown: nudge the timer so frames are ready about half a refresh before their vsync.
        present() waits for the vsync, so how long it waited says where the frame fell: a long wait means it was
        ready early (start later), a short one that it nearly missed (start earlier). One frame moves it at most
        1 ms, so a slow frame now and then changes nothing. A present() that did not wait says nothing: the timer
        then runs as it is."""
        shown = getattr(self.screen, "shown_at", None)
        if shown is None or shown == self._seen:
            return
        self._seen = shown
        ready = getattr(self.screen, "ready_at", None)
        if ready is None:
            return
        waited = shown - ready
        period = 1 / self.screen.refresh
        if 0.0003 < waited < 2 * period:
            self.next += max(-0.001, min(0.001, (waited - period / 2) / 2))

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
            step = self.interval()
            self.next = self.next + step if moving and self.next + step > now else now + step  # no catch-up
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
