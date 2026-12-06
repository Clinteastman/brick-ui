import pygame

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
