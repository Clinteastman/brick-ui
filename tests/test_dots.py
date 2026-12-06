import time

import pygame
from PIL import Image

from brick_ui import Painter, dots, looks


def lit(s, rect):
    r = pygame.Rect(rect)
    bg = s.get_at((1010, 10))[:3]  # nothing is drawn there: the background as the look draws it
    return sum(1 for y in range(r.top, r.bottom) for x in range(r.left, r.right)
               if max(abs(a - b) for a, b in zip(s.get_at((x, y))[:3], bg)) > 12)


def test_line_is_dots_not_a_solid_line(screen):
    p = Painter(screen)
    p.fill()
    dots.line(p, (100, 100), (180, 100))
    row = [screen.get_at((x, 100))[0] > 100 for x in range(96, 186)]
    assert any(row) and not all(row)
    assert screen.get_at((100, 100))[0] > 150 and screen.get_at((180, 100))[0] > 150  # both ends


def test_shapes_draw_in_every_look(screen):
    for name in looks.READY:
        p = Painter(screen, looks.make(name))
        p.fill()
        dots.ring(p, 200, 200, 60)
        dots.round_rect(p, (300, 100, 200, 120), 20)
        dots.path(p, [(600, 100), (700, 220), (550, 220)])
        dots.fill(p, (100, 400, 200, 100), inside=lambda x, y: x < 200)
        dots.block(p, 600, 400, ["0110", "1111", "0110"])
        assert lit(screen, (130, 130, 140, 140)) and lit(screen, (100, 400, 100, 100))
        assert not lit(screen, (205, 405, 90, 90))  # inside() left that half out
        p.finish()


def test_picture_as_dots_shades_and_one_bit(screen):
    img = Image.linear_gradient("L").convert("RGB")  # 256 x 256, dark at the top
    p = Painter(screen)
    p.fill()
    dots.picture(p, img, (0, 0, 200, 200))
    assert lit(screen, (0, 150, 200, 50)) > lit(screen, (0, 0, 200, 50))
    p.fill()
    dots.picture(p, img, (0, 0, 200, 200), bits=1)
    colours = {screen.get_at((x, y))[:3] for x in range(5, 200, 10) for y in range(5, 200, 10)}
    assert colours <= {(0, 0, 0), (242, 242, 242)}  # one bit: lit or not
    surf = pygame.Surface((40, 40))
    surf.fill((255, 255, 255))
    p.fill()
    dots.picture(p, surf, (0, 0, 40, 40))
    assert lit(screen, (0, 0, 40, 40))


def test_layer_and_speed(screen):
    look = looks.make("vfd")
    cassette = dots.layer((400, 300), look, lambda p: (dots.round_rect(p, (4, 4, 390, 290), 30),
                                                       dots.ring(p, 120, 150, 60), dots.ring(p, 280, 150, 60)))
    assert cassette.get_at((4 + 30, 4))[3] > 0  # drawn, and see-through elsewhere
    assert cassette.get_at((200, 150))[3] == 0
    p = Painter(screen, look)
    t = time.perf_counter()
    for _ in range(10):
        dots.fill(p, (0, 0, 1000, 600))  # 6000 dots
    assert (time.perf_counter() - t) / 10 < 0.1


def test_empty_path_and_picture_cache_per_colour(screen):
    p = Painter(screen)
    dots.path(p, [])
    img = pygame.Surface((10, 10))
    img.fill((200, 200, 200))
    v = looks.make("vfd")
    a = Painter(screen, v)
    a.picture(img, pygame.Rect(0, 0, 10, 10), in_look=True)
    first = screen.get_at((5, 5))
    v.set_colour("amber")
    a.picture(img, pygame.Rect(0, 0, 10, 10), in_look=True)
    assert screen.get_at((5, 5)) != first


def test_surface_picture_needs_no_pillow(screen, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "PIL", None)
    surf = pygame.Surface((40, 40))
    surf.fill((255, 255, 255))
    p = Painter(screen)
    p.fill()
    dots.picture(p, surf, (0, 0, 40, 40))
    dots.picture(p, surf, (0, 0, 40, 40), bits=1)
    assert lit(screen, (0, 0, 40, 40))
