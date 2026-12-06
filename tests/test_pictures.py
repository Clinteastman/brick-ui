import pygame
import pytest

from brick_ui import Painter, looks, pictures
from brick_ui.style import H, W


@pytest.mark.parametrize("height", [48, 84, 160])
def test_vfd_counter_reads_back_1_to_5_digits(height):
    """Each lit segment's middle is clearly brighter than each unlit one, after the look's finish, for numbers of
    1 to 5 digits: the counter reads back as the number drawn."""
    from brick_ui import style
    from brick_ui.pictures import DIGIT_GAP, DIGIT_W, SEGMENT_T, SEGMENTS, counter_width, segment_shapes

    for text in ["7", "42", "142", "1142", "11420", "90385", "68"]:
        s = pygame.Surface((W, H))
        p = Painter(s, looks.make("vfd"))
        p.fill()
        x, y = 900, 300
        pictures.big_number(p, x, y, text, height, style.INK, right=True)
        p.finish()
        shown = text.rjust(3)
        h = height * 2 // 3
        x0 = x - counter_width(shown, height)
        read = ""
        for n in range(len(shown)):
            shapes = segment_shapes(x0 + n * h * (DIGIT_W + DIGIT_GAP), y + height // 6, h * DIGIT_W, h,
                                    max(3.0, h * SEGMENT_T))
            level = {}
            for name, poly in shapes.items():
                cx = sum(q[0] for q in poly) / len(poly)
                cy = sum(q[1] for q in poly) / len(poly)
                level[name] = max(s.get_at((round(cx) + dx, round(cy) + dy))[1]
                                  for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            lit = {k for k, v in level.items() if v > 120}
            unlit = set(level) - lit
            assert not lit or min(level[k] for k in lit) > 1.6 * max([level[k] for k in unlit] or [1])
            read += next((d for d, segs in SEGMENTS.items() if set(segs) == lit), "?")
        assert read == shown, (text, height, read)


@pytest.mark.parametrize("size", [2, 3, 4, 5, 6, 8])
def test_dot_matrix_text_lights_whole_dots(size):
    """On the dot grid every 4 x 4 dot is all letter or all background: no half-lit dots (they turned small text
    to mush), at every size, and Painter.width tells the true width."""
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("dotmatrix"))
    p.fill((0, 0, 0))
    words = "SONG 2:31 GHOST 1:30"
    w = p.text(41, 43, words, size, (255, 255, 255))
    assert w == p.width(words, size)
    grid = looks.make("dotmatrix").snap
    lit = 0
    for gy in range(40, 40 + 64, grid):
        for gx in range(40, 40 + w + grid, grid):
            cell = [s.get_at((gx + dx, gy + dy))[0] > 0 for dx in range(grid) for dy in range(grid)]
            assert all(cell) or not any(cell), (size, gx, gy)
            lit += all(cell)
    assert lit > 20


@pytest.mark.parametrize("name", ["plain", "vfd", "dotmatrix"])
def test_still_pictures_from_a_layer_match_drawing_them(name):
    """Off pictures come from a kept layer; they must look exactly as drawing them each frame did."""
    look = looks.make(name)
    a, b = pygame.Surface((400, 400)), pygame.Surface((400, 400))
    for surf in (a, b):  # on a pattern, so a see-through part that is not see-through would show
        for y in range(0, 400, 10):
            surf.fill((30, 60 + y % 50, 90), (0, y, 400, 10))
    pictures._STILL.clear()
    for pic in pictures.PICTURES:
        pictures.pictogram(Painter(a, look), pic, 200, 200, 120, (90, 170, 255), 0.5, on=False)
        pictures.PICTURES[pic](pictures.Pen(Painter(b, look), 200, 200, 120, (90, 170, 255), False, 0.0), 0.5)
    assert pygame.image.tostring(a, "RGB") == pygame.image.tostring(b, "RGB")
    assert pictures._STILL
