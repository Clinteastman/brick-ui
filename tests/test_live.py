"""LivePicture: a small picture changed in place every frame, shown scaled up by a whole number on top of the look,
on the software and GPU paths, with partial frames."""

import random

import numpy as np
import pygame
import pytest

from brick_ui import LivePicture, Painter, areas, live, looks, painter
from brick_ui.screen import Screen

W, H = 1024, 768
BOX = pygame.Rect(152, 24, 720, 720)


def arr(s):
    return pygame.surfarray.array3d(s).astype(int)


def reference(pic, k, light=1.0):
    """The picture scaled up k times by nearest pixels, dimmed as a backlight: numpy, not pygame's scale."""
    a = arr(pic)
    v = round(255 * light)
    if v < 255:
        a = (a * v + 255) >> 8  # pygame's BLEND_MULT
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)


def noisy(rng, size=(240, 240)):
    pic = pygame.Surface(size)
    a = pygame.surfarray.pixels3d(pic)
    a[:] = np.array([[[rng.randrange(256) for _ in range(3)] for _ in range(size[1])] for _ in range(size[0])])
    del a
    return pic


def scribble(pic, rng, n=4):
    """Change n small parts of the picture in place, as a streamed screen does. Returns the rects."""
    out = []
    for _ in range(n):
        r = pygame.Rect(rng.randrange(-10, 240), rng.randrange(-10, 240), rng.randrange(1, 40), rng.randrange(1, 40))
        r = r.clip(pic.get_rect())  # (fill moves a rect off the top or left edge, rather than cutting it)
        pic.fill((rng.randrange(256), rng.randrange(256), rng.randrange(256)), r)
        out.append(r)
    return out


def base(p):
    p.fill()
    p.header("Live screen", right="FM-1")
    p.rect((255, 150, 30), (40, 300, 80, 200))
    p.text(900, 400, "12:00", p.body)


def box_of(s, at):
    return arr(s)[at.x:at.right, at.y:at.bottom]


def test_fit_is_whole_number_and_centred():
    k, at = live.fit((240, 240), BOX)
    assert k == 3 and at == BOX
    k, at = live.fit((240, 240), pygame.Rect(0, 0, 500, 300))
    assert k == 1 and at == pygame.Rect(130, 30, 240, 240)
    k, at = live.fit((240, 240), pygame.Rect(0, 0, 100, 100))  # too small: still 1 to 1
    assert k == 1


def test_uploads_merge_into_few():
    bounds = pygame.Rect(0, 0, 240, 240)
    assert live.uploads(True, bounds) == [bounds]
    assert live.uploads([(0, 0, 10, 10), (5, 5, 10, 10)], bounds) == [pygame.Rect(0, 0, 15, 15)]
    two = live.uploads([(0, 0, 10, 10), (100, 100, 10, 10)], bounds)
    assert len(two) == 2
    many = [pygame.Rect(i * 30, i * 25, 8, 8) for i in range(8)] + [pygame.Rect(300, 0, 5, 5)]
    got = live.uploads(many, bounds)
    assert len(got) <= live.MAX_UPLOADS
    for r in areas.clipped(many, bounds):
        assert any(g.contains(r) for g in got)


def test_too_many_changes_become_all_of_it():
    lp = LivePicture(pygame.Surface((240, 240)))
    lp._soft = None
    lp.changed([(i, 0, 1, 1) for i in range(live.MAX_PENDING + 1)])
    assert lp._soft is True


@pytest.mark.parametrize("name", ["plain", "vfd", "dotmatrix"])
@pytest.mark.parametrize("dimmer", [looks.DIMMER_TOP, 1])
def test_software_partial_frames_match_reference(name, dimmer):
    rng = random.Random(3)
    pic = noisy(rng)
    s = pygame.Surface((W, H))
    look = looks.make(name, dimmer)
    p = Painter(s, look, partial=True)
    lp = LivePicture(pic)
    base(p)
    raw = s.copy()  # the frame as drawn
    at = lp.draw(p, BOX)
    p.finish()
    cache = len(painter._PICTURES)
    for f in range(6):
        lp.changed(scribble(pic, rng))
        ui = [pygame.Rect(40, 300, 80, 200)] if f % 2 else []
        for r in ui:
            p.rect((rng.randrange(256), 90, 40), r)
            raw.blit(s, r, r)
        lp.draw(p, BOX)
        p.finish(ui)
        assert all(not isinstance(u, pygame.Surface) for u, a in p._under if a == at)  # no copy of the box
    assert len(painter._PICTURES) == cache  # no picture cache entry
    # the box: the picture, pixel for pixel
    assert np.array_equal(box_of(s, at), reference(pic, 3, look.light))
    # outside it: the look over the frame as drawn, with the box dark under the picture
    want = raw.copy()
    want.fill((0, 0, 0), at)
    looks.make(name, dimmer).finish(want)
    want.blit(s, at, at)
    d = np.abs(arr(s) - arr(want))
    assert d.mean() < 1 and d.max() <= 8, (d.mean(), d.max())


@pytest.mark.parametrize("name", ["vfd", "dotmatrix"])
def test_written_covers_what_the_partial_finish_wrote(name):
    """Painter puts a live picture back only where look.written() says the look wrote: it must cover it all."""
    rng = random.Random(11)
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look, partial=True)
    base(p)
    p.finish()
    p.finish([s.get_rect()])  # layers kept
    for _ in range(5):
        rects = [pygame.Rect(rng.randrange(W), rng.randrange(H), rng.randrange(1, 90), rng.randrange(1, 90))]
        for r in rects:
            p.rect((rng.randrange(256), rng.randrange(256), rng.randrange(256)), r)
        before = s.copy()
        for r in areas.clipped(rects, s.get_rect()):
            before.fill((1, 2, 3), r)  # changed pixels always count as written
        look.finish(s, rects)
        written = look.written(s.get_rect())
        assert written is not None
        mask = np.zeros((W, H), bool)
        for r in written:
            mask[r.x:r.right, r.y:r.bottom] = True
        changed = np.any(arr(s) != arr(before), axis=2)
        assert not np.any(changed & ~mask)


def test_live_picture_gone_leaves_the_look():
    rng = random.Random(5)
    pic = noisy(rng)
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("vfd"), partial=True)
    lp = LivePicture(pic)
    base(p)
    raw = s.copy()
    lp.draw(p, BOX)
    p.finish()
    p.finish([])  # not drawn this frame, nothing else changed
    want = raw.copy()
    want.fill((0, 0, 0), BOX)
    looks.make("vfd").finish(want)
    d = np.abs(arr(s) - arr(want))
    assert d.mean() < 1 and d.max() <= 8


def test_dimmer_change_redoes_the_picture():
    rng = random.Random(9)
    pic = noisy(rng, (60, 40))
    s = pygame.Surface((W, H))
    look = looks.make("plain")
    p = Painter(s, look, partial=True)
    lp = LivePicture(pic)
    p.fill()
    at = lp.draw(p, pygame.Rect(100, 100, 300, 300))
    p.finish()
    look.set_dimmer(2)
    lp.draw(p, pygame.Rect(100, 100, 300, 300))
    p.finish([])
    assert np.array_equal(box_of(s, at), reference(pic, 5, look.light))


def test_darken_puts_it_into_the_frame():
    pic = noisy(random.Random(2), (24, 24))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"))
    p.fill()
    lp = LivePicture(pic)
    at = lp.draw(p, pygame.Rect(0, 0, 48, 48))
    p.darken()
    assert not p.over
    assert box_of(s, at).sum() > 0


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)  # SDL's software renderer under the dummy driver
    yield s
    s.close()


@pytest.mark.parametrize("dimmer", [looks.DIMMER_TOP, 1])
def test_gpu_one_texture_updated_by_parts(gpu_screen, dimmer):
    rng = random.Random(4)
    pic = noisy(rng)
    look = looks.make("plain", dimmer)
    p = Painter(gpu_screen.surface, look, partial=True)
    lp = LivePicture(pic)
    base(p)
    at = lp.draw(p, BOX)
    gpu_screen.compose(p)
    tex = lp._tex
    assert lp.uploads == 1
    for _ in range(4):
        before = lp.uploads
        lp.changed(scribble(pic, rng, n=9))
        lp.draw(p, BOX)
        gpu_screen.compose(p, changed=[])
        assert lp._tex is tex  # the same texture
        assert lp.uploads - before <= live.MAX_UPLOADS
    lp.draw(p, BOX)
    gpu_screen.compose(p, changed=[])
    got = box_of(gpu_screen.grab(), at)
    d = np.abs(got - reference(pic, 3, look.light))
    assert d.max() <= 1  # the colour mod rounds (c * v / 255) a little differently from BLEND_MULT


def test_gpu_frame_under_it_is_dark(gpu_screen):
    pic = noisy(random.Random(6), (20, 20))
    p = Painter(gpu_screen.surface, looks.make("plain"))
    p.fill((255, 255, 255))
    lp = LivePicture(pic)
    at = lp.draw(p, pygame.Rect(100, 100, 40, 40))
    gpu_screen.compose(p)
    assert gpu_screen.surface.get_at(at.center)[:3] == (0, 0, 0)


@pytest.mark.parametrize("name", ["plain", "vfd"])
def test_appears_and_moves_on_partial_frames(name):
    rng = random.Random(8)
    pic = noisy(rng, (80, 60))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name), partial=True)
    lp = LivePicture(pic)
    base(p)
    raw = s.copy()
    p.finish()
    p.finish([])
    for box in (pygame.Rect(400, 300, 240, 180), pygame.Rect(100, 120, 160, 120)):  # appears, then moves
        lp.changed(scribble(pic, rng))
        at = lp.draw(p, box)
        p.finish([])
        assert np.array_equal(box_of(s, at), reference(pic, at.w // 80))
    want = raw.copy()
    want.fill((0, 0, 0), at)
    want.fill((0, 0, 0), pygame.Rect(400, 300, 240, 180))  # drawn dark under it while it was there
    looks.make(name).finish(want)
    want.blit(s, at, at)
    d = np.abs(arr(s) - arr(want))
    assert d.mean() < 1 and d.max() <= 8, (d.mean(), d.max())


def test_gpu_appears_on_a_partial_frame(gpu_screen):
    pic = noisy(random.Random(12), (40, 40))
    p = Painter(gpu_screen.surface, looks.make("plain"), partial=True)
    p.fill((90, 90, 90))
    gpu_screen.compose(p)
    lp = LivePicture(pic)
    at = lp.draw(p, pygame.Rect(300, 300, 80, 80))
    gpu_screen.compose(p, changed=[])
    assert np.abs(box_of(gpu_screen.grab(), at) - reference(pic, 2)).max() <= 1
    assert gpu_screen.surface.get_at(at.center)[:3] == (0, 0, 0)


@pytest.mark.parametrize("name", ["plain", "vfd"])
def test_app_drawing_over_the_box_is_covered_again(name):
    """A changed rect overlapping the box (the app redrew there) is drawn dark under it, then covered again."""
    rng = random.Random(14)
    pic = noisy(rng)
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name), partial=True)
    lp = LivePicture(pic)
    base(p)
    at = lp.draw(p, BOX)
    p.finish()
    over = pygame.Rect(100, 300, 200, 100)  # half on the box, the picture itself unchanged there
    p.rect((200, 200, 200), over)
    lp.draw(p, BOX)
    p.finish([over, BOX])  # the box in changed too: no harm
    assert np.array_equal(box_of(s, at), reference(pic, 3))


@pytest.mark.parametrize("kind", ["perpixel", "surface", "colorkey"])
def test_shown_opaque_whatever_the_alpha(kind, gpu_screen):
    flags = pygame.SRCALPHA if kind == "perpixel" else 0
    pic = pygame.Surface((10, 10), flags, 32)
    pic.fill((255, 0, 0, 0) if kind == "perpixel" else (255, 0, 0))
    if kind == "surface":
        pic.set_alpha(0)
    elif kind == "colorkey":
        pic.set_colorkey((255, 0, 0))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"))
    p.fill()
    at = LivePicture(pic).draw(p, pygame.Rect(0, 0, 20, 20))
    p.finish()
    assert s.get_at(at.center)[:3] == (255, 0, 0)
    q = Painter(gpu_screen.surface, looks.make("plain"))
    q.fill()
    LivePicture(pic).draw(q, pygame.Rect(0, 0, 20, 20))
    gpu_screen.compose(q)
    assert gpu_screen.grab().get_at(at.center)[:3] == (255, 0, 0)


def test_overlapping_live_pictures_keep_their_order():
    """Two live pictures overlapping, only the lower one changing: the upper one still covers it (software)."""
    rng = random.Random(21)
    low, high = noisy(rng, (100, 100)), noisy(rng, (100, 100))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"), partial=True)
    a, b = LivePicture(low), LivePicture(high)
    p.fill()
    a.draw(p, pygame.Rect(100, 100, 200, 200))
    top = b.draw(p, pygame.Rect(200, 200, 200, 200))
    p.finish()
    for _ in range(3):
        a.changed(scribble(low, rng, n=8))  # the lower one changes under the upper one
        a.draw(p, pygame.Rect(100, 100, 200, 200))
        b.draw(p, pygame.Rect(200, 200, 200, 200))
        p.finish([])
    assert np.array_equal(box_of(s, top), reference(high, 2))


def test_live_picture_covers_a_thing_on_top_drawn_before_it():
    rng = random.Random(22)
    pic = noisy(rng, (100, 100))
    card = pygame.Surface((60, 60))
    card.fill((250, 250, 0))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"), partial=True)
    lp = LivePicture(pic)
    p.fill()
    p.picture(card, pygame.Rect(80, 80, 60, 60))  # on top, before the live picture: under it where they overlap
    at = lp.draw(p, pygame.Rect(100, 100, 200, 200))
    p.finish()
    for _ in range(2):
        p.picture(card, pygame.Rect(80, 80, 60, 60))
        lp.draw(p, pygame.Rect(100, 100, 200, 200))
        p.finish([])
    assert np.array_equal(box_of(s, at), reference(pic, 2))


def test_one_live_picture_in_two_places():
    rng = random.Random(23)
    pic = noisy(rng, (100, 100))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"), partial=True)
    lp = LivePicture(pic)
    p.fill()
    boxes = (pygame.Rect(0, 100, 200, 200), pygame.Rect(500, 100, 200, 200))
    for box in boxes:
        lp.draw(p, box)
    p.finish()
    for _ in range(3):
        lp.changed(scribble(pic, rng))
        ats = [lp.draw(p, box) for box in boxes]
        p.finish([])
    for at in ats:
        assert np.array_equal(box_of(s, at), reference(pic, 2))


def test_live_pictures_restacked():
    rng = random.Random(24)
    one, two = noisy(rng, (100, 100)), noisy(rng, (100, 100))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"), partial=True)
    a, b = LivePicture(one), LivePicture(two)
    p.fill()
    a.draw(p, pygame.Rect(100, 100, 200, 200))
    b.draw(p, pygame.Rect(200, 200, 200, 200))
    p.finish()
    at = b.draw(p, pygame.Rect(200, 200, 200, 200))  # the other order: a now on top
    top = a.draw(p, pygame.Rect(100, 100, 200, 200))
    p.finish([])
    assert np.array_equal(box_of(s, top), reference(one, 2))
    assert at.colliderect(top)


def test_changed_takes_a_generator_for_both_paths():
    lp = LivePicture(pygame.Surface((50, 50)))
    lp._soft = lp._gpu = None
    lp.changed(pygame.Rect(i, 0, 1, 1) for i in range(3))
    assert len(lp._soft) == 3 and len(lp._gpu) == 3


def test_new_look_on_a_partial_frame_gets_no_glow_from_the_picture():
    rng = random.Random(25)
    pic = noisy(rng, (100, 100))
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"), partial=True)
    lp = LivePicture(pic)
    p.fill()
    at = lp.draw(p, pygame.Rect(400, 300, 200, 200))
    p.finish()
    p.look = looks.make("vfd")  # a new look, still partial frames
    lp.draw(p, pygame.Rect(400, 300, 200, 200))
    p.finish([])
    want = pygame.Surface((W, H))
    looks.make("vfd").finish(want)  # all dark as drawn: no glow round the box
    want.blit(s, at, at)
    d = np.abs(arr(s) - arr(want))
    assert d.max() <= 8, d.max()


def test_screen_close_lets_go_of_live_textures():
    s = Screen.open(mode="gpu", fullscreen=False)
    try:
        p = Painter(s.surface, looks.make("plain"))
        p.fill()
        lp = LivePicture(noisy(random.Random(30), (20, 20)))
        lp.draw(p, pygame.Rect(0, 0, 40, 40))
        s.compose(p)
        assert lp._tex is not None
    finally:
        s.close()
    assert lp._tex is None and lp._renderer is None and lp._gpu is True
