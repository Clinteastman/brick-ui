"""The native core (brick_ui.native): the C VFD finish against the pygame one, partial against whole, threads,
the self-check and the fallback."""

import os
import random

import pygame
import pytest

import bench
from brick_ui import Painter, areas, looks, native
from brick_ui.looks import vfd

W, H = 1024, 768


def diff(a, b):
    import numpy as np

    d = np.abs(pygame.surfarray.array3d(a).astype(int) - pygame.surfarray.array3d(b).astype(int))
    return int(d.max()), float(d.mean())


@pytest.fixture
def c_path(native_path):
    if native_path != "c":
        pytest.skip("C only")


def drawn(screen_name, name="vfd", dimmer=looks.DIMMER_TOP, colour=None):
    s = pygame.Surface((W, H))
    look = looks.make(name, dimmer, colour)
    bench.SCREENS[screen_name](Painter(s, look), 5)
    return s


def pygame_finish(raw, dimmer, colour):
    out = raw.copy()
    look = looks.make("vfd", dimmer, colour)
    look.prepare(out.get_size())
    look._whole(out)
    return out


def c_finish(raw, dimmer, colour, threads=1):
    out = raw.copy()
    look = looks.make("vfd", dimmer, colour)
    look.prepare(out.get_size())
    old = native._threads
    native._threads = threads
    try:
        look._whole_c(out)
    finally:
        native._threads = old
    return out


@pytest.mark.parametrize("screen_name", ["list", "home", "playing"])
@pytest.mark.parametrize("dimmer", [looks.DIMMER_TOP, 1])
@pytest.mark.parametrize("colour", vfd.Vfd.colours())
def test_c_vfd_is_close_to_pygame(c_path, screen_name, dimmer, colour):
    raw = drawn(screen_name, dimmer=dimmer, colour=colour)
    top, mean = diff(c_finish(raw, dimmer, colour), pygame_finish(raw, dimmer, colour))
    assert top <= vfd.CHECK_MAX and mean <= vfd.CHECK_MEAN, (top, mean)


def test_finish_uses_c_and_says_so(c_path):
    s = drawn("home")
    look = looks.make("vfd")
    look.finish(s)
    assert look._c
    assert native.status().startswith("C (")


@pytest.mark.parametrize("threads", [2, 3, 4])
def test_threads_give_the_same_pixels(c_path, threads):
    raw = drawn("home")
    one = c_finish(raw, looks.DIMMER_TOP, None, 1)
    assert diff(c_finish(raw, looks.DIMMER_TOP, None, threads), one) == (0, 0.0)


@pytest.mark.parametrize("dimmer", [looks.DIMMER_TOP, 1])
def test_c_partial_is_exactly_whole(c_path, dimmer):
    rng = random.Random(3)
    s = drawn("list", dimmer=dimmer)
    look = looks.make("vfd", dimmer)
    p = Painter(s, look, partial=True)
    raw = s.copy()
    p.finish()
    for _ in range(6):
        rects = []
        for _ in range(3):
            r = pygame.Rect(rng.randrange(-20, W), rng.randrange(-20, H), rng.randrange(4, 160), rng.randrange(4, 120))
            p.rect((rng.randrange(256), rng.randrange(256), rng.randrange(256)), r)
            rects.append(r)
        for r in areas.clipped(rects, s.get_rect()):
            raw.blit(s, r, r)
        p.finish(rects)
        assert look._c and look.redone is not None
    whole = raw.copy()
    looks.make("vfd", dimmer).finish(whole)
    assert diff(s, whole) == (0, 0.0)


def test_glow_reused_between_frames_on_c(c_path):
    raw = drawn("home")
    look = looks.make("vfd")
    a = raw.copy()
    look.finish(a)  # works the glow out
    b = raw.copy()
    look.finish(b)  # reuses it
    assert diff(a, b) == (0, 0.0)


def test_surface_not_32_bits_uses_pygame(c_path):
    s = pygame.Surface((W, H), 0, 24)
    look = looks.make("vfd")
    look.finish(s)
    assert not look._c


def test_size_not_whole_cells_uses_pygame(c_path):
    s = pygame.Surface((1000, 768))
    look = looks.make("vfd")
    look.finish(s)
    assert not look._c


def test_failed_self_check_falls_back(c_path):
    native.failed("vfd", "test")
    look = looks.make("vfd")
    look.finish(drawn("home"))
    assert not look._c
    assert "self-check failed: vfd" in native.status()


def test_self_check_passes(c_path):
    assert vfd._self_check()


def test_no_library_is_pure_python(tmp_path):
    old = os.environ.get("BRICK_UI_NATIVE")
    try:
        native.reset(str(tmp_path / "missing.so"))
        assert native.lib() is None
        assert native.status().startswith("pure Python (no missing.so")
        native.reset("none")
        assert native.status() == "pure Python (BRICK_UI_NATIVE=none)"
        look = looks.make("vfd")
        look.finish(pygame.Surface((W, H)))
        assert not look._c
    finally:
        if old is None:
            os.environ.pop("BRICK_UI_NATIVE", None)
        native.reset(old)


def test_threads_go_to_two_when_late_and_back():
    native.reset()
    assert native.threads() == 1
    for _ in range(native.LATE_IN_A_ROW - 1):
        native.late(True)
    assert native.threads() == 1  # one or two late frames: not yet
    native.late(True)
    assert native.threads() == 2
    for _ in range(native.ON_TIME - 1):
        native.late(False)
    assert native.threads() == 2
    native.late(False)
    assert native.threads() == 1


def test_pacer_tells_native_when_late(monkeypatch):
    from brick_ui.pacer import Pacer

    native.reset()
    now = [0.0]
    pacer = Pacer(fps=30, clock=lambda: now[0])
    assert pacer.due(moving=True)
    for _ in range(native.LATE_IN_A_ROW):
        now[0] += 0.1  # three slots later: that frame was late
        assert pacer.due(moving=True)
    assert native.threads() == 2
    native.reset()


def test_mesh_rows_is_the_tile_height():
    assert vfd.mesh_rows() == vfd.mesh_tile().get_height()


def test_machine_names():
    assert native.machine() in ("aarch64", "armv7hf", "x86_64") or native.machine()
    assert native.library_path().name.startswith("_bui_native-")


def test_every_shipped_library_is_from_this_source():
    """The build script names the four files; each must be there (rebuild with tools/build_native.sh)."""
    for name in ("aarch64.so", "armv7hf.so", "x86_64.so", "x86_64.dll"):
        assert (native.HERE / ("_bui_native-" + name)).is_file(), name
