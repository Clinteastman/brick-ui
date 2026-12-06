import pygame
import pytest

from brick_ui import Painter, looks
from brick_ui.ontop import spans
from brick_ui.screen import Screen


def card():
    c = pygame.Surface((200, 100))
    c.fill((200, 40, 40))
    c.fill((40, 40, 200), (0, 50, 200, 50))  # top red, bottom blue
    return c


def tilted_rows(n=20):
    """The card leaning back: the top narrower and squashed."""
    rows = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        inset = lambda t: 40 * (1 - t)  # noqa: E731
        rows.append((t0 * 100, t1 * 100, 300 + inset(t0), 500 - inset(t0), 200 + t0 * 60, 200 + t1 * 60))
    return rows


def draw(p):
    p.fill()
    p.shadow([(300, 260), (500, 260), (500, 280), (300, 280)], 16, 0.6)
    p.warp(card(), tilted_rows(), 1.0)
    p.quad([(300, 260), (500, 260), (505, 266), (295, 266)], (90, 90, 90))


def test_spans_of_a_square():
    s = spans([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert len(s) == 10 and all(x0 == 0 and x1 == 10 for _y, x0, x1 in s)


def test_warp_soft_path(screen):
    p = Painter(screen, looks.make("vfd"))
    draw(p)
    p.finish()
    assert screen.get_at((400, 205))[:3] == (200, 40, 40)  # top of the card, red
    assert screen.get_at((400, 255))[:3] == (40, 40, 200)  # bottom, blue
    assert screen.get_at((305, 202))[:3] != (200, 40, 40)  # the top is narrower than the bottom
    assert screen.get_at((400, 263))[:3] == (90, 90, 90)  # the edge


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)
    yield s
    s.close()


def test_warp_gpu_matches_soft(gpu_screen):
    p = Painter(gpu_screen.surface, looks.make("plain"))
    draw(p)
    gpu_screen.compose(p)
    g = gpu_screen.grab()
    s = pygame.Surface((1024, 768))
    q = Painter(s, looks.make("plain"))
    draw(q)
    q.finish()
    for xy in ((400, 205), (400, 255), (400, 263), (305, 202), (290, 285), (400, 400)):
        a, b = g.get_at(xy)[:3], s.get_at(xy)[:3]
        assert max(abs(x - y) for x, y in zip(a, b)) <= 12, (xy, a, b)


def test_brightness_and_dimmer(screen):
    p = Painter(screen, looks.make("plain", 1))
    p.fill()
    p.warp(card(), tilted_rows(), 0.5)
    p.finish()
    r = screen.get_at((400, 205))[0]
    assert 30 < r < 70  # 200 x 0.5 x the DIMMER's 0.45
