import math
import random

import pygame
import pytest

from brick_ui import looks
from brick_ui.pacer import Pacer


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_draws_first_then_only_on_change():
    c = Clock()
    p = Pacer(fps=30, idle=15, clock=c)
    assert p.due() and not p.due()
    c.t = 5
    assert not p.due()  # still: nothing drawn however long
    p.wake()
    assert p.due() and p.drawn == 2


def test_moving_frames_are_capped_and_do_not_burst():
    c = Clock()
    p = Pacer(fps=10, clock=c)
    frames = 0
    for i in range(1000):  # one second in 1 ms steps
        c.t = i / 1000
        frames += p.due(moving=True)
    assert 10 <= frames <= 11
    c.t = 5.0  # a long stall
    assert p.due(moving=True)
    assert not p.due(moving=True)  # one frame, not 40 to catch up


def test_timeouts():
    c = Clock()
    p = Pacer(fps=20, idle=5, clock=c)
    assert p.timeout() == 0  # first frame due
    p.due()
    assert p.timeout() == 1 / 5
    p.due(moving=True)
    assert 0 < p.timeout(moving=True) <= 1 / 20


def test_wake_redoes_the_vfd_glow():
    look = looks.make("vfd")
    look.finish(pygame.Surface((64, 48)))
    assert look.glow is not None
    p = Pacer(look)
    p.wake()
    assert look.glow is None and p.dirty


def test_events_waits_then_returns(screen):
    pygame.event.clear()
    p = Pacer(idle=50)
    p.due()
    assert p.events() == []
    pygame.event.post(pygame.event.Event(pygame.USEREVENT))
    assert [e.type for e in p.events()] == [pygame.USEREVENT]


class FakeScreen:
    """A GPU screen that says 60 Hz but really refreshes at `real` Hz (the Brick measured 60.3): a frame ready at
    time r is shown at the first vsync after r."""

    mode, refresh = "gpu", 60

    def __init__(self, real=60.3):
        self.real = real
        self.shown_at = self.ready_at = self.hold_until = None

    def show(self, ready):
        ready = max(ready, self.hold_until or 0.0)  # Screen.show() sleeps until hold_until
        self.ready_at = ready
        self.shown_at = math.ceil(ready * self.real + 1e-9) / self.real
        return self.shown_at


@pytest.mark.parametrize("real", [59.7, 60.3])
@pytest.mark.parametrize("work_ms", [3, 9, 14, 20, 26])
def test_moving_frames_land_on_every_second_vsync(work_ms, real):
    """At 30 on a 60 Hz screen, frames taking 3 to 26 ms (give or take 3 ms) are shown exactly two vsyncs apart:
    evenly spaced, never faster than the cap."""
    rnd = random.Random(work_ms)
    now = [0.0]
    screen = FakeScreen(real)
    pacer = Pacer(fps=30, clock=lambda: now[0], screen=screen)
    shown = []
    while len(shown) < 200:
        if pacer.due(moving=True):
            work = max(0.5, work_ms + rnd.uniform(-3, 3)) / 1000
            shown.append(screen.show(now[0] + work))
            now[0] = screen.shown_at  # present() returns at the vsync
        else:
            now[0] += max(pacer.timeout(moving=True), 1e-4)
    gaps = {round((b - a) * real) for a, b in zip(shown[5:], shown[6:])}
    assert gaps == {2}, gaps


@pytest.mark.parametrize("real", [59.7, 60.0, 60.3])
@pytest.mark.parametrize("works", [(3, 26), (2, 30, 8), (26, 3, 3)])
def test_frames_of_very_different_lengths_still_land_two_vsyncs_apart(works, real):
    """Quick and slow frames mixed (each under 33 ms): a quick frame is held for its own vsync, so none shows early."""
    now = [0.0]
    screen = FakeScreen(real)
    pacer = Pacer(fps=30, clock=lambda: now[0], screen=screen)
    shown = []
    while len(shown) < 200:
        if pacer.due(moving=True):
            shown.append(screen.show(now[0] + works[len(shown) % len(works)] / 1000))
            now[0] = screen.shown_at
        else:
            now[0] += max(pacer.timeout(moving=True), 1e-4)
    gaps = [round((b - a) * real) for a, b in zip(shown[10:], shown[11:])]
    assert set(gaps) == {2}, gaps[:20]


class QueuingScreen(FakeScreen):
    """A present() that returns at once (the driver queues the frame), as the Brick's often does with ES paused:
    the frame still shows at a vsync, but shown_at is not that vsync."""

    def show(self, ready):
        ready = max(ready, self.hold_until or 0.0)
        self.ready_at = ready
        self.shown_at = ready + 0.0005
        return math.ceil(ready * self.real + 1e-9) / self.real


@pytest.mark.parametrize("work_ms", [3, 12, 20])
def test_a_present_that_does_not_wait_never_raises_the_rate(work_ms):
    now = [0.0]
    screen = QueuingScreen(60.0)
    pacer = Pacer(fps=30, clock=lambda: now[0], screen=screen)
    starts = []
    while len(starts) < 120:
        if pacer.due(moving=True):
            starts.append(now[0])
            screen.show(now[0] + work_ms / 1000)
            now[0] = screen.shown_at
        else:
            now[0] += max(pacer.timeout(moving=True), 1e-4)
    gaps = [b - a for a, b in zip(starts[5:], starts[6:])]
    assert min(gaps) >= 1 / 30 - 0.0016, min(gaps)  # never more than 1.5 ms early
    assert (len(gaps)) / (starts[-1] - starts[5]) <= 30 * 1.011  # and no more than 1% over the cap on average


def test_frame_rate_is_one_constant(monkeypatch):
    from brick_ui import style

    assert Pacer().fps == style.FRAME_RATE == 30
    monkeypatch.setattr(style, "FRAME_RATE", 60)
    assert Pacer().fps == 60
    assert Pacer(fps=24).fps == 24
