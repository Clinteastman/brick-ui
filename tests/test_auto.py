"""changed="auto": the Painter finds what changed by comparing the frame with the last one. It must come out as a
whole finish of the same frame would, skip frames where nothing changed, and finish whole after a new look,
COLOUR or DIMMER."""

import random

import pygame
import pytest

from brick_ui import Painter, areas, looks, style
from brick_ui.screen import Screen

W, H = 1024, 768


def diff(a, b):
    import numpy as np

    d = np.abs(pygame.surfarray.array3d(a).astype(int) - pygame.surfarray.array3d(b).astype(int))
    return float(d.mean()), int(d.max())


def screen(p, f, picture=None):
    """An FM-1-like screen, all of it drawn each frame: a still list, a progress bar that grows, a counter, and a
    marker that moves down the list (scrolling). f: the frame number; frames 3 to 5 are the same (still)."""
    f = min(f, 3) if f < 6 else f - 2
    p.fill()
    p.header("Auto", right="12:00")
    for i in range(8):
        y = 140 + i * 60
        if i == f % 8:
            p.rect((255, 150, 30), (30, y - 6, 520, 50))
        p.text(40, y, "Station %d" % i, p.body, (242, 242, 242) if i % 2 else (140, 140, 140))
    p.rect((70, 70, 70), (600, 640, 380, 20))
    p.rect((255, 150, 30), (600, 640, 20 + 30 * f, 20))
    p.text(600, 580, "%02d:%02d" % (f // 60, f % 60), p.small, (242, 242, 242))
    if picture is not None:
        p.picture(picture, (700 + 4 * f, 200, 60, 40))


def whole(look, f, picture=None, draw=screen):
    """The same frame drawn and finished whole by a new Painter and look."""
    want = pygame.Surface((W, H))
    p = Painter(want, looks.make(look.name, look.dimmer, look.preset.name))
    draw(p, f, picture)
    p.finish()
    return want


NAMES = ("plain", "vfd", "dotmatrix")


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("dimmer", (looks.DIMMER_TOP, 1))
def test_auto_equals_a_whole_finish(name, dimmer):
    s = pygame.Surface((W, H))
    look = looks.make(name, dimmer)
    p = Painter(s, look)
    pic = pygame.Surface((60, 40))
    pic.fill((20, 200, 90))
    moving = False
    for f in range(10):
        screen(p, f, pic)
        shown = p.finish("auto")
        # frames 4 and 5 are the same as 3; after a frame that changed most of the frame, the first still frame is
        # shown once more (finished whole, keeping layers again)
        assert shown is (name == "plain" or f not in (4, 5) or (f == 4 and moving)), f  # plain: always whole
        moving = p.moving
        if shown and not moving:
            assert diff(s, whole(look, f, pic))[1] == 0, f  # pixel for pixel


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_a_still_frame_is_not_finished(name):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name))
    screen(p, 0)
    assert p.finish("auto") is True
    screen(p, 3)
    assert p.finish("auto") is True
    moving = p.moving
    screen(p, 4)  # the same as frame 3: shown only to finish it whole again after a frame that changed most of it
    assert p.finish("auto") is moving
    screen(p, 4)
    assert p.finish("auto") is False
    screen(p, 4)
    p.changed_on_top()  # a picture on top redrawn in place
    assert p.finish("auto") is True


def test_plain_on_the_cpu_finishes_whole_without_a_compare(monkeypatch):
    """Plain on the CPU path: its finish does nothing, so "auto" finishes the frame as without it (no checksums,
    which would cost more than the flip they could save) and every frame is shown."""
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"))
    monkeypatch.setattr(areas, "sums", lambda *_a: pytest.fail("compared"))
    for f in (0, 3, 4, 4):
        screen(p, f)
        assert p.finish("auto") is True
        assert diff(s, whole(p.look, f))[1] == 0


def test_a_picture_that_moves_is_shown():
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("vfd"))
    pic = pygame.Surface((60, 40))
    pic.fill((20, 200, 90))
    def draw(p, x, _pic=None):
        screen(p, 3)
        p.picture(pic, (x, 200, 60, 40))

    for f in range(3):
        draw(p, 700)
        p.finish("auto")
    draw(p, 720)
    assert p.finish("auto") is True
    assert diff(s, whole(p.look, 720, draw=draw))[1] == 0


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
@pytest.mark.parametrize("change", ("colour", "dimmer", "look"))
def test_a_new_look_colour_or_dimmer_finishes_whole(name, change, monkeypatch):
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look)
    for f in range(3):
        screen(p, f)
        p.finish("auto")
    if change == "colour":
        look.set_colour(look.colours()[1])
    elif change == "dimmer":
        look.set_dimmer(1)
    else:
        p.look = look = looks.make("dotmatrix" if name == "vfd" else "vfd")
    seen = []
    real = type(look).finish

    def spy(self, surf, changed=None):
        seen.append(changed)
        return real(self, surf, changed)

    monkeypatch.setattr(type(look), "finish", spy)
    screen(p, 2)  # the same picture as drawn: only the look changed
    assert p.finish("auto") is True
    assert seen == [[s.get_rect()]], seen  # the whole frame
    monkeypatch.undo()
    assert diff(s, whole(look, 2))[1] == 0


def test_areas_diff_finds_every_changed_pixel():
    rng = random.Random(3)
    a = pygame.Surface((W, H))
    a.fill((10, 20, 30))
    b = a.copy()
    assert areas.diff(a, b) == []
    for _ in range(20):
        b.set_at((rng.randrange(W), rng.randrange(H)), (rng.randrange(256), 0, 0))
    b.fill((1, 2, 3), (W - 3, H - 5, 3, 5))  # the last pixels of the frame
    rects = areas.diff(a, b)
    import numpy as np

    d = np.any(pygame.surfarray.array3d(a) != pygame.surfarray.array3d(b), axis=2)
    covered = np.zeros_like(d)
    for r in rects:
        covered[r.left:r.right, r.top:r.bottom] = True
    assert not (d & ~covered).any()
    assert sum(r.w * r.h for r in rects) < W * H // 4  # bands, not the whole frame


def test_areas_diff_of_different_sizes_is_all_of_it():
    a, b = pygame.Surface((64, 64)), pygame.Surface((64, 32))
    assert areas.diff(a, b) == [a.get_rect()]


def test_software_screen_skips_a_still_frame(monkeypatch):
    flips = []
    monkeypatch.setattr(pygame.display, "flip", lambda: flips.append(1))
    sc = Screen.__new__(Screen)
    sc.mode, sc.real, sc.surface = "software", None, pygame.Surface((W, H))
    sc.shown_at = None
    p = Painter(sc.surface, looks.make("vfd"))
    for f in (0, 3, 4, 5):
        screen(p, f)
        sc.show(p, "auto")
    shown = len(flips)
    assert shown in (2, 3)  # frames 4 and 5 are the same as 3 (4 is shown once more after a frame that changed most)
    screen(p, 5)
    sc.show(p, "auto")
    assert len(flips) == shown


def test_auto_must_be_auto():
    p = Painter(pygame.Surface((64, 64)))
    with pytest.raises(ValueError):
        p.finish("whole")


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_kept_parts_with_auto(name):
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look)

    def draw(p, f, _pic=None):
        screen(p, f)
        p.s.fill((20, 200, 90), (700, 300, 50, 50))  # drawn in true colour and kept out of the look
        p.keep(pygame.Rect(700, 300, 50, 50))

    for f in (0, 1, 2, 6):
        draw(p, f)
        assert p.finish("auto") is True
        if not p.moving:
            assert diff(s, whole(look, f, draw=draw))[1] == 0, f


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)
    yield s
    s.close()


def test_gpu_screen_sends_only_what_changed_and_skips_still_frames(gpu_screen, monkeypatch):
    sent = []
    real = gpu_screen.compose

    def compose(p, changed=None):
        sent.append(changed)
        return real(p, changed)

    monkeypatch.setattr(gpu_screen, "compose", compose)
    p = Painter(gpu_screen.surface, looks.make("vfd"))
    pic = pygame.Surface((60, 40))
    shown = []
    for f in (0, 1, 3, 4):
        screen(p, f, pic)
        shown.append(gpu_screen.show(p, "auto"))
    assert shown == [True, True, True, True] and len(sent) == 4  # frame 4: once more, for the glow
    assert sent[3] == []
    screen(p, 4, pic)
    assert gpu_screen.show(p, "auto") is False and len(sent) == 4  # then still
    assert sent[0] is None  # the first frame: all of it
    assert 0 < sum(r.w * r.h for r in sent[1]) < W * H // 3  # then the changed bands only
    screen(p, 4, pic)
    gpu_screen.changed(p.over[0].surf)  # the picture on top was redrawn in place
    assert gpu_screen.show(p, "auto") is True and sent[-1] == []
    screen(p, 4, pic)
    assert gpu_screen.show(p, "auto") is False


def test_a_whole_finish_between_auto_frames_is_not_forgotten():
    """Frame A with "auto", B finished the usual way, then A again with "auto": A must be shown again."""
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("vfd"))
    screen(p, 0)
    p.finish("auto")
    screen(p, 1)
    p.finish()
    screen(p, 0)
    assert p.finish("auto") is True
    assert diff(s, whole(p.look, 0))[1] == 0


@pytest.mark.parametrize("name", NAMES)
def test_auto_with_a_live_picture(name):
    from brick_ui import LivePicture

    dev = pygame.Surface((240, 240))
    dev.fill((12, 12, 16))
    box = pygame.Rect(260, 40, 720, 720)
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p, live = Painter(s, look), LivePicture(dev)
    for f in range(6):
        if f in (2, 4):
            dev.fill((200, 40 * f, 20), (10 * f, 10 * f, 30, 20))
            live.changed([(10 * f, 10 * f, 30, 20)])
        screen(p, min(f, 3))
        live.draw(p, box)
        assert p.finish("auto") is True  # a live picture always shows
        want = pygame.Surface((W, H))
        q = Painter(want, looks.make(name))
        screen(q, min(f, 3))
        LivePicture(dev).draw(q, box)
        q.finish()
        if not p.moving:
            assert diff(s, want)[1] == 0, f


@pytest.mark.parametrize("name", NAMES)
def test_a_live_picture_that_moves_or_goes_leaves_no_dark_box(name):
    from brick_ui import LivePicture

    dev = pygame.Surface((240, 240))
    dev.fill((200, 120, 20))
    s = pygame.Surface((W, H))
    p, live = Painter(s, looks.make(name)), LivePicture(dev)
    for f, box in enumerate([(260, 100, 240, 240), (260, 100, 240, 240), (500, 300, 240, 240), None, None]):
        screen(p, 3)
        if box:
            live.draw(p, pygame.Rect(box))
        if not p.finish("auto"):
            assert f == 4  # the same as frame 3: nothing to show
            continue
        want = pygame.Surface((W, H))
        q = Painter(want, looks.make(name))
        screen(q, 3)
        if box:
            LivePicture(dev).draw(q, pygame.Rect(box))
        q.finish()
        assert diff(s, want)[1] == 0, f


def test_gpu_show_without_auto_forgets_the_auto_frame(gpu_screen):
    p = Painter(gpu_screen.surface, looks.make("vfd"))
    screen(p, 0)
    gpu_screen.show(p, "auto")
    screen(p, 1)
    gpu_screen.show(p)  # an ordinary frame
    screen(p, 0)
    assert gpu_screen.show(p, "auto") is True  # frame 0 again: shown, not taken as unchanged


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_a_partial_frame_after_a_skipped_auto_frame_is_finished(name):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name))
    screen(p, 3)
    p.finish("auto")
    screen(p, 3)
    assert p.finish("auto") is False  # s is left as drawn
    p.rect((90, 170, 255), (600, 200, 64, 64))
    p.finish([pygame.Rect(600, 200, 64, 64)])

    def draw(q, f, _pic=None):
        screen(q, f)
        q.rect((90, 170, 255), (600, 200, 64, 64))

    assert diff(s, whole(p.look, 3, draw=draw))[1] == 0


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_a_frame_that_changes_most_is_finished_whole_keeping_nothing(name):
    """Most of the frame changed: finished whole straight away, as the look does without partial frames (no kept
    layers, no copies). The first frame after that which changes little is finished whole and exact again."""
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look)

    def draw(q, f, _pic=None):
        q.fill()
        for i in range(12):  # every row moves: most of the frame changes
            q.text(40, 40 + i * 56 + f % 3 * 8, "Row %d" % i, q.body, (242, 242, 242))

    draw(p, 0)
    p.finish("auto")
    draw(p, 1)
    assert p.finish("auto") is True and p.moving
    assert look._raw is None and p._shown is None and p._drawn is None  # nothing kept
    draw(p, 1)  # still again: finished whole once, with a fresh glow, keeping layers again
    assert p.finish("auto") is True and not p.moving
    assert diff(s, whole(look, 1, draw=draw))[1] == 0
    draw(p, 1)
    assert p.finish("auto") is False


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_a_whole_finish_after_auto_frames_keeps_nothing(name):
    """An app that finishes whole when most of the frame changes and with "auto" otherwise (FM-1): the whole
    finish drops the layers the "auto" frames kept, so it costs what it costs without "auto", and it comes out as
    a new look's whole finish of the same frame. The next "auto" frame is finished whole, then partial again."""
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look)
    for f in range(3):
        screen(p, f)
        p.finish("auto")
    assert look._partial and look._raw is not None  # a partial finish keeps layers
    screen(p, 8)
    look.changed()  # as FM-1 does when the chosen line moves
    assert p.finish() is True
    assert not look._partial and look._raw is None and not p.partial
    assert diff(s, whole(look, 8))[1] == 0
    screen(p, 9)
    assert p.finish("auto") is True  # starts again from a whole finish
    assert diff(s, whole(look, 9))[1] == 0
    screen(p, 10)
    assert p.finish("auto") is True and look.redone is not None  # partial again
    assert diff(s, whole(look, 10))[1] == 0


def test_partial_frames_asked_for_keep_their_layers_over_whole_finishes():
    """partial=True: the app passes changed= too, so a whole finish keeps the layers a partial frame needs."""
    s = pygame.Surface((W, H))
    look = looks.make("vfd")
    p = Painter(s, look, partial=True)
    screen(p, 0)
    p.finish("auto")
    screen(p, 1)
    p.finish()
    assert look._partial and look._raw is not None and p.partial


@pytest.mark.parametrize("name", ("vfd", "dotmatrix"))
def test_partial_true_keeps_layers_through_moving_auto_frames(name):
    """partial=True: an "auto" frame that changes most keeps the layers, so a finish(changed) after it is exact."""
    s = pygame.Surface((W, H))
    look = looks.make(name)
    p = Painter(s, look, partial=True)
    bar = pygame.Rect(600, 700, 400, 20)

    def draw(q, f, _pic=None):
        q.fill()
        for i in range(12):  # rows that all move while f < 2: most of the frame changes
            q.text(40, 40 + i * 56 + min(f, 2) % 3 * 8, "Row %d" % i, q.body, (242, 242, 242))
        q.rect((255, 150, 30), (bar.x, bar.y, 20 + f * 4, bar.h))

    draw(p, 0)
    p.finish("auto")
    draw(p, 1)
    assert p.finish("auto") is True and not p.moving and look._raw is not None
    draw(p, 2)
    p.finish("auto")
    p.rect(style.BG, bar)  # the app redraws only the bar, in its rect
    p.rect((255, 150, 30), (bar.x, bar.y, 20 + 3 * 4, bar.h))
    p.finish([bar])
    assert diff(s, whole(look, 3, draw=draw))[1] == 0


def test_exact_auto_on_plain_works():
    """auto(exact=True) on a look without a grid compares columns as before (no moving-frame shortcut)."""
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make("plain"))
    screen(p, 0)
    assert p.auto(exact=True) is None
    screen(p, 1)
    assert p.auto(exact=True)
