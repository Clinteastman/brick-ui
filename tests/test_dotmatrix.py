"""The dot-matrix look reads as dots: a hard gap round every dot, everything drawn on whole dots, the edge past the
last dot is gap, and any of the pitches works."""

import math

import pygame
import pytest

from brick_ui import Painter, looks
from brick_ui.looks import dotmatrix as dm

W, H = 1024, 768


def lit_cells(s, n, box):
    """(column, row) of the dots in box (px) drawn lit, checking each dot is all one colour."""
    out = set()
    background = s.get_at((0, H - 1))[:3]  # the frame as drawn: dot-matrix draws unlit a little above 0
    x0, y0, x1, y1 = box
    for cy in range(y0 // n, y1 // n):
        for cx in range(x0 // n, x1 // n):
            px = {s.get_at((cx * n + dx, cy * n + dy))[:3] for dx in range(n) for dy in range(n)}
            assert len(px) == 1, ("half a dot drawn", cx, cy, px)
            if px.pop() != background:
                out.add((cx, cy))
    return out


def test_the_agreed_pitch_is_5_px_with_a_1_px_gap():
    look = looks.make("dotmatrix")
    assert look.pitch == look.snap == dm.PITCH == 5
    assert look.grid((W, H)) == (204, 153)
    cover = dm.dot_cover(5)
    assert [row[0] for row in cover] == [0.0] * 5 and cover[0] == [0.0] * 5  # the gap: first row and column
    assert cover[2][1:] == [1.0] * 4  # a hard 4 px dot
    assert cover[1][1] == dm.CORNER


def test_lit_dots_have_a_hard_dark_gap_and_unlit_dots_show():
    look = looks.make("dotmatrix")
    s = pygame.Surface((W, H))
    p = Painter(s, look)
    p.fill()
    p.rect((242, 242, 242), (100, 100, 200, 100))
    p.finish()
    gap, dot = s.get_at((150, 150))[:3], s.get_at((152, 152))[:3]  # 150 is a dot's first px: the gap
    assert gap == look.preset.gap
    assert sum(dot) > 3 * sum(gap) + 300  # lit, far brighter than the gap
    unlit = s.get_at((502, 502))[:3]
    assert sum(gap) < sum(unlit) < sum(dot)  # unlit dots stay faintly visible


@pytest.mark.parametrize("pitch", dm.PITCHES)
def test_lines_boxes_and_rings_light_whole_dots(pitch):
    look = dm.DotMatrix(pitch=pitch)
    s = pygame.Surface((W, H))
    p = Painter(s, look)
    p.fill((0, 0, 0))
    p.line((242, 242, 242), (103, 101), (397, 243), 2)  # a slope that misses dot middles as a thin line
    p.rect((242, 242, 242), (452, 103, 151, 97), 2)
    p.circle((242, 242, 242), (800, 400), 90, 2)
    p.polygon((242, 242, 242), [(100, 400), (300, 600), (120, 640)], 2)
    cells = lit_cells(s, pitch, (0, 0, W - W % pitch, H - H % pitch))
    # the line: one dot in every column it crosses, joined up (each dot touches the next, corners count)
    line = sorted(c for c in cells if c[0] * pitch < 420 and c[1] * pitch < 300)
    xs = [c[0] for c in line]
    assert xs == list(range(xs[0], xs[-1] + 1))
    assert all(abs(a[1] - b[1]) <= 1 for a, b in zip(line, line[1:]))
    # the ring: every dot on it about the radius from the middle
    cx, cy = 800 // pitch, 400 // pitch
    ring = [c for c in cells if abs(c[0] - cx) <= 25 and abs(c[1] - cy) <= 25 and c[0] * pitch > 650]
    r = round(90 / pitch)
    assert ring and all(abs(math.hypot(x - cx, y - cy) - r) < 1 for x, y in ring)


def test_the_edge_past_the_last_dot_is_gap():
    look = looks.make("dotmatrix")
    s = pygame.Surface((W, H))
    p = Painter(s, look)
    p.fill((242, 242, 242))
    p.finish()
    assert s.get_at((W - 1, 302))[:3] == look.preset.gap  # 1020..1023: past dot 203
    assert s.get_at((300, H - 1))[:3] == look.preset.gap  # 765..767: past dot 152
    assert s.get_at((1017, 302))[:3] != look.preset.gap  # inside the last dot


def test_only_the_agreed_pitches():
    with pytest.raises(ValueError):
        dm.DotMatrix(pitch=3)
    with pytest.raises(ValueError):
        dm.DotMatrix(pitch=6)  # tried in the mock-ups; its taller letters run into each other


@pytest.mark.parametrize("pitch", dm.PITCHES)
def test_partial_finish_equals_whole_at_every_pitch(pitch):
    s = pygame.Surface((W, H))
    look = dm.DotMatrix(pitch=pitch)
    p = Painter(s, look, partial=True)
    p.fill()
    p.text(41, 41, "STILL TEXT", 3)
    p.finish()
    raw = s.copy()
    raw.blit(look.raw(), (0, 0))
    for i, x in enumerate((97, 503, 1003)):
        r = pygame.Rect(x, 203 + 31 * i, 60, 40)
        p.rect((242, 242, 242), r)
        raw.blit(s, r, r)
        p.finish([r])
    want = raw.copy()
    dm.DotMatrix(pitch=pitch).finish(want)
    import numpy as np

    d = np.abs(pygame.surfarray.array3d(s).astype(int) - pygame.surfarray.array3d(want).astype(int))
    assert d.max() <= 8, d.max()


def test_an_empty_rect_draws_nothing_on_the_grid():
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("dotmatrix"))
    p.fill((0, 0, 0))
    before = s.copy()
    p.rect((242, 242, 242), (100, 100, 0, 26))  # parts.progress() at 0%
    p.rect((242, 242, 242), (100, 200, 300, 0))
    assert pygame.image.tobytes(s, "RGB") == pygame.image.tobytes(before, "RGB")


@pytest.mark.parametrize("pitch", dm.PITCHES)
def test_every_whole_dot_is_used_up_to_the_screen_edge(pitch):
    """At 4 px the dots fill the Brick's screen exactly (256 x 192): a box round the whole screen lights the last
    dot column and row, on the CPU, whole and partial."""
    look = dm.DotMatrix(pitch=pitch)
    assert look.grid((W, H)) == (W // pitch, H // pitch)
    for partial in (False, True):
        s = pygame.Surface((W, H))
        p = Painter(s, look, partial=partial)
        p.fill((0, 0, 0))
        n = pitch
        p.rect((242, 242, 242), (0, 0, W // n * n, H // n * n), 2)
        p.finish() if not partial else p.finish([pygame.Rect(0, 0, W, H)])
        last_x, last_y = (W // n - 1) * n + n // 2 + 1, (H // n - 1) * n + n // 2 + 1
        assert s.get_at((last_x, 302))[:3] != look.preset.gap, partial  # right edge lit (302: inside a dot)
        assert s.get_at((302, last_y))[:3] != look.preset.gap, partial  # bottom edge lit
