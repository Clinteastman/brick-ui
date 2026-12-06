"""Partial finishes: look.finish(s, changed) redoes only what the changed rects affect, and must come out as the
whole-frame finish of the same final frame would."""

import random

import pygame
import pytest

from brick_ui import Painter, areas, looks
from brick_ui.screen import Screen

W, H = 1024, 768


def diff(a, b):
    import numpy as np

    d = np.abs(pygame.surfarray.array3d(a).astype(int) - pygame.surfarray.array3d(b).astype(int))
    return float(d.mean()), int(d.max())


def base(p):
    """A still screen: text, rules and blocks in the house colours."""
    p.fill()
    p.header("Partial finish", right="12:00")
    for i in range(8):
        p.text(40, 140 + i * 60, "Line %d of the list" % i, p.body, (242, 242, 242) if i % 2 else (140, 140, 140))
    p.rect((255, 150, 30), (600, 200, 300, 120))
    p.rect((90, 170, 255), (640, 420, 200, 200))


def moving(p, rng):
    """Small parts that change: two windows and a counter, somewhere new each frame. Returns the rects drawn."""
    out = []
    for _ in range(3):
        r = pygame.Rect(rng.randrange(-30, W), rng.randrange(-30, H), rng.randrange(8, 140), rng.randrange(8, 140))
        p.rect((rng.randrange(256), rng.randrange(256), rng.randrange(256)), r)
        if rng.random() < 0.5:
            wide = p.text(r.x + 4, r.y + 4, "%04d" % rng.randrange(9999), p.small, (242, 242, 242))
            r = r.union((r.x, r.y, wide + 8, 48))  # all that was drawn is in the rect
        out.append(r)
    return out


def whole_of(raw, name, dimmer, colour):
    want = raw.copy()
    looks.make(name, dimmer, colour).finish(want)
    return want


def run(name, dimmer, colour, frames=5, between=None):
    """Draw a screen, then frames of small changes with changed=; returns (shown, whole finish of the same frame)."""
    rng = random.Random(7)
    s = pygame.Surface((W, H))
    look = looks.make(name, dimmer, colour)
    p = Painter(s, look, partial=True)
    base(p)
    raw = s.copy()  # the frame as drawn, never finished
    p.finish()
    for f in range(frames):
        if between:
            between(f, look)
        rects = moving(p, rng)
        for r in areas.clipped(rects, s.get_rect()):
            raw.blit(s, r, r)
        p.finish(rects)
    return s, whole_of(raw, name, look.dimmer, look.preset.name)


CASES = [(name, step, colour) for name in ("vfd", "dotmatrix") for colour in looks.LOOKS[name].colours()
         for step in (looks.DIMMER_TOP, 1)]


@pytest.mark.parametrize("name,dimmer,colour", CASES)
def test_partial_equals_whole(name, dimmer, colour, native_path):
    shown, want = run(name, dimmer, colour)
    mean, top = diff(shown, want)
    assert mean < 1 and top <= 8, (mean, top)


@pytest.mark.parametrize("name", ["vfd", "dotmatrix"])
def test_colour_and_dimmer_changes_fall_back_to_whole(name):
    def between(f, look):
        if f == 1:
            look.set_dimmer(2)
        if f == 3:
            look.set_colour(look.colours()[1])

    shown, want = run(name, looks.DIMMER_TOP, None, frames=5, between=between)
    mean, top = diff(shown, want)
    assert mean < 1 and top <= 8, (mean, top)


@pytest.mark.parametrize("name", ["vfd", "dotmatrix"])
def test_first_frame_with_changed_is_whole(name):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name), partial=True)
    base(p)
    raw = s.copy()
    p.finish([pygame.Rect(0, 0, 10, 10)])  # nothing kept yet: the whole frame, as drawn
    mean, top = diff(s, whole_of(raw, name, looks.DIMMER_TOP, None))
    assert mean == 0 and top == 0


@pytest.mark.parametrize("old,new", [("vfd", "dotmatrix"), ("dotmatrix", "plain"), ("plain", "vfd")])
def test_a_new_look_between_partial_frames_starts_whole(old, new):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(old), partial=True)
    base(p)
    raw = s.copy()
    p.finish()
    p.finish([])  # partial frames in use
    p.look = looks.make(new)
    p.finish([])
    r = pygame.Rect(600, 200, 300, 120)  # one rect drawn, in the new look's colours
    p.rect((255, 150, 30), r)
    raw.blit(s, r, r)
    p.finish([r])
    mean, top = diff(s, whole_of(raw, new, looks.DIMMER_TOP, None))
    assert mean < 1 and top <= 8, (mean, top)


def test_pictures_on_top_are_added_each_frame():
    pic = pygame.Surface((60, 60))
    pic.fill((200, 40, 40))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("vfd"), partial=True)
    base(p)
    raw = s.copy()
    box = pygame.Rect(300, 300, 60, 60)
    p.picture(pic, box)
    raw.fill((0, 0, 0), box)
    p.finish()
    for x in (100, 140):  # a window moving next to the picture: its glow reaches under the picture
        r = pygame.Rect(x, 310, 60, 40)
        p.rect((255, 255, 255), r)
        raw.fill(p.look.colour((255, 255, 255)), r)
        p.picture(pic, box)
        p.finish([r])
    want = whole_of(raw, "vfd", looks.DIMMER_TOP, None)
    want.blit(pic, box)
    mean, top = diff(s, want)
    assert mean < 1 and top <= 8, (mean, top)
    assert s.get_at(box.center)[:3] == (200, 40, 40)
    p.finish([])  # not added again: gone, as on the GPU path
    assert s.get_at(box.center)[:3] != (200, 40, 40)


def test_kept_parts_outside_the_changed_rects_stay_as_drawn():
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("dotmatrix"), partial=True)
    base(p)
    keep = pygame.Rect(600, 200, 100, 50)
    drawn = s.subsurface(keep).copy()
    p.keep(keep)
    p.finish()
    p.keep(keep)
    p.finish([pygame.Rect(620, 260, 40, 40)])
    assert diff(s.subsurface(keep), drawn) == (0.0, 0)


def test_a_look_of_the_apps_own_gets_the_whole_frame():
    class Bars(looks.Look):
        name = "bars"

        def finish(self, s):
            s.fill((0, 0, 0), (0, 0, s.get_width(), 2))

    s = pygame.Surface((64, 48))
    s.fill((255, 255, 255))
    p = Painter(s, Bars(), partial=True)
    p.finish([pygame.Rect(0, 10, 4, 4)])
    assert s.get_at((5, 0))[:3] == (0, 0, 0)


def test_an_apps_own_look_is_not_laid_over_finished_pixels_again():
    class Lines(looks.Look):
        name = "lines"

        def finish(self, s):
            for y in range(0, s.get_height(), 3):
                s.fill((179, 179, 179), (0, y, s.get_width(), 1), special_flags=pygame.BLEND_MULT)

    s = pygame.Surface((64, 48))
    s.fill((200, 200, 200))
    p = Painter(s, Lines(), partial=True)
    p.finish()
    once = s.copy()
    p.finish([])
    s.fill((200, 200, 200), (0, 30, 10, 10))  # drawn again, as the changed rect says
    p.finish([pygame.Rect(0, 30, 10, 10)])
    assert diff(s, once) == (0.0, 0)


def test_leaving_an_apps_own_look_starts_from_the_frame_as_drawn():
    class Lines(looks.Look):
        name = "lines"

        def finish(self, s):
            for y in range(0, s.get_height(), 3):
                s.fill((0, 0, 0), (0, y, s.get_width(), 1))

    s = pygame.Surface((64, 48))
    s.fill((255, 255, 255))
    p = Painter(s, Lines(), partial=True)
    p.finish()
    p.look = looks.Look()
    p.finish([])
    assert s.get_at((5, 0))[:3] == (255, 255, 255)


def test_vfd_make_glow_is_the_glow_the_finish_adds(no_native):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("vfd"), partial=True)
    base(p)
    look = p.look
    meshed = s.copy()
    meshed.blit(looks.vfd.mesh_for(W, H)[0], (0, 0), special_flags=pygame.BLEND_MULT)
    look.finish(s)
    assert diff(look.make_glow(meshed), look._big) == (0.0, 0)


def test_dotmatrix_covers_a_size_that_is_not_whole_dots():
    s = pygame.Surface((1025, 769))
    s.fill((255, 255, 255))
    looks.make("dotmatrix").finish(s)
    assert s.get_at((1024, 768))[:3] != (255, 255, 255)


def test_software_screen_passes_changed(monkeypatch):
    monkeypatch.setenv("BRICK_UI_RENDER", "software")
    screen = Screen.open(fullscreen=False)
    look = looks.make("vfd")
    p = Painter(screen.surface, look, partial=True)
    base(p)
    screen.show(p)
    p.rect((255, 255, 255), (10, 10, 20, 20))
    screen.show(p, changed=[(10, 10, 20, 20)])
    assert look._partial and look._layers_ok


@pytest.mark.parametrize("name", ["vfd", "dotmatrix"])
def test_whole_frames_keep_nothing_until_partial_frames_are_used(name):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name))
    base(p)
    p.finish()
    assert p.look.raw() is None  # an app of whole frames pays no copy
    q = Painter(s, looks.make(name), partial=True)
    base(q)
    q.finish()
    assert q.look.raw() is not None


def test_grown_parts_match_the_whole():
    rng = random.Random(3)
    small = pygame.Surface((40, 30))
    for x in range(40):
        for y in range(30):
            small.set_at((x, y), (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    for n, at in ((4, 1), (2, 0)):
        whole = areas.up(small, n, at, pygame.Rect(0, 0, 40 * n, 30 * n))
        for _ in range(20):
            r = pygame.Rect(rng.randrange(40 * n), rng.randrange(30 * n), rng.randrange(1, 50), rng.randrange(1, 50))
            r = r.clip(whole.get_rect())
            assert diff(areas.up(small, n, at, r), whole.subsurface(r)) == (0.0, 0)


def test_merge_and_minus():
    got = areas.merge([(0, 0, 10, 10), (5, 5, 10, 10), (100, 100, 5, 5), (10, 0, 3, 3)])
    assert sorted(map(tuple, got)) == [(0, 0, 15, 15), (100, 100, 5, 5)]
    pieces = areas.minus(pygame.Rect(0, 0, 10, 10), [pygame.Rect(2, 2, 4, 4)])
    assert sum(r.w * r.h for r in pieces) == 100 - 16
    assert not any(r.colliderect((2, 2, 4, 4)) for r in pieces)
    assert all(a.clip(b).w * a.clip(b).h == 0 for i, a in enumerate(pieces) for b in pieces[i + 1:])


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)
    yield s
    s.close()


def test_gpu_changed_updates_the_kept_texture(gpu_screen):
    surf = pygame.Surface((128, 128))
    surf.fill((10, 20, 30))
    t = gpu_screen.texture_of(surf)
    surf.fill((200, 0, 0), (0, 0, 16, 16))
    surf.fill((0, 200, 0), (8, 8, 16, 16))
    gpu_screen.changed(surf, [(0, 0, 16, 16), (8, 8, 16, 16)])
    assert gpu_screen._pictures[id(surf)][2] == [pygame.Rect(0, 0, 24, 24)]  # merged into one upload
    assert gpu_screen.texture_of(surf) is t  # the same texture, its pixels sent again
    gpu_screen.renderer.target = None
    gpu_screen.renderer.draw_color = (0, 0, 0, 255)
    gpu_screen.renderer.clear()
    t.draw(dstrect=(0, 0, 128, 128))
    shot = gpu_screen.renderer.to_surface()
    assert shot.get_at((2, 2))[:3] == (200, 0, 0)
    assert shot.get_at((20, 20))[:3] == (0, 200, 0)
    assert shot.get_at((60, 60))[:3] == (10, 20, 30)
    surf.fill((0, 0, 255))
    gpu_screen.changed(surf)  # all of it
    assert gpu_screen.texture_of(surf) is t
    gpu_screen.forget(surf)
    assert gpu_screen.texture_of(surf) is not t
    gpu_screen.changed(pygame.Surface((4, 4)))  # not kept: nothing to do
