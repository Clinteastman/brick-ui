"""smoothscale with pictures 1 pixel wide or high (on the Brick, smoothscale read past the end of a 1-pixel-high
picture and a 1 x 1 cover crashed Tape Deck)."""
import re
from pathlib import Path

import pygame
import pytest

from brick_ui import Painter, looks
from brick_ui.smooth import smoothscale

ROOT = Path(__file__).resolve().parent.parent
REAL = pygame.transform.smoothscale


@pytest.fixture
def sources(monkeypatch):
    """The sizes pygame's own smoothscale is given."""
    got = []

    def watch(surface, size, *dest):
        got.append(surface.get_size())
        return REAL(surface, size, *dest)

    monkeypatch.setattr(pygame.transform, "smoothscale", watch)
    return got


def test_no_direct_smoothscale_calls():
    """Every smoothscale goes through brick_ui.smooth.smoothscale."""
    bad = []
    for path in [*(ROOT / "brick_ui").rglob("*.py"), *(ROOT / "tools").rglob("*.py"), *(ROOT / "examples").rglob("*.py")]:
        if path == ROOT / "brick_ui" / "smooth.py":
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"transform\.smoothscale\s*\(|from pygame\.transform import .*smoothscale", line):
                bad.append("%s:%d" % (path.relative_to(ROOT), n))
    assert bad == []


def near(colour, want=(200, 40, 10)):
    return all(abs(a - b) <= 2 for a, b in zip(colour[:3], want))


@pytest.mark.parametrize("size", [(1, 1), (5, 1), (1, 5), (2, 2), (40, 90)])
def test_one_pixel_pictures_are_stretched_first(sources, size):
    src = pygame.Surface(size)
    src.fill((200, 40, 10))
    out = smoothscale(src, (50, 30))
    assert out.get_size() == (50, 30) and near(out.get_at((25, 15)))
    assert min(sources[-1]) >= 2
    dest = pygame.Surface((20, 10))
    assert smoothscale(src, (20, 10), dest) is dest and near(dest.get_at((10, 5)))
    assert min(sources[-1]) >= 2


@pytest.mark.parametrize("look", looks.READY)
@pytest.mark.parametrize("size", [(1, 1), (5, 1), (1, 5)])
def test_a_one_pixel_cover_draws_in_every_look(sources, look, size):
    """Tape Deck's case: a 1 x 1 cover shown with p.picture, in the look and on top of it."""
    s = pygame.Surface((1024, 768))
    p = Painter(s, looks.make(look))
    p.fill()
    cover = pygame.Surface(size)
    cover.fill((90, 160, 220))
    p.picture(cover, pygame.Rect(100, 100, 200, 200))
    p.picture(cover, pygame.Rect(400, 100, 200, 200), in_look=True)
    p.finish()
    assert all(min(got) >= 2 for got in sources)
