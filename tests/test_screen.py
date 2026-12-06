import pygame
import pytest

import gallery
from brick_ui import Painter, looks
from brick_ui.screen import Screen


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)  # SDL's software renderer under the dummy driver
    yield s
    s.close()


def mean_diff(a, b):
    import numpy as np

    return float(np.abs(pygame.surfarray.array3d(a).astype(int) - pygame.surfarray.array3d(b).astype(int)).mean())


@pytest.mark.parametrize("name", looks.READY)
def test_gpu_finish_matches_the_cpu_look(gpu_screen, name):
    p = Painter(gpu_screen.surface, looks.make(name))
    p.fill()
    gallery.scene_home(p)
    cpu = gpu_screen.surface.copy()
    gpu_screen.compose(p)
    q = Painter(cpu, looks.make(name))
    q.finish()
    assert mean_diff(gpu_screen.grab(), cpu) < 4


def test_gpu_colour_pictures_on_top_and_look_changes(gpu_screen):
    pic = pygame.Surface((20, 20))
    pic.fill((200, 40, 40))
    look = looks.make("dotmatrix")
    p = Painter(gpu_screen.surface, look)
    p.fill()
    p.picture(pic, pygame.Rect(100, 100, 20, 20))
    gpu_screen.compose(p)
    assert gpu_screen.grab().get_at((110, 110))[:3] == (200, 40, 40)
    first = gpu_screen.finish
    look.set_colour("red")
    p.fill()
    gpu_screen.compose(p)
    assert gpu_screen.finish is not first  # remade for the new COLOUR


def test_software_screen_and_env_override(monkeypatch):
    monkeypatch.setenv("BRICK_UI_RENDER", "software")
    s = Screen.open(fullscreen=False)
    assert s.mode == "software" and s.surface.get_size() == (1024, 768)
    p = Painter(s.surface, looks.make("vfd"))
    p.fill()
    s.show(p)


def test_gpu_sends_only_what_changed(gpu_screen):
    p = Painter(gpu_screen.surface, looks.make("plain"))
    p.fill()
    gpu_screen.compose(p)
    p.rect((200, 0, 0), (0, 0, 50, 50))
    p.rect((0, 200, 0), (100, 0, 50, 50))
    gpu_screen.compose(p, changed=[(0, 0, 50, 50)])
    shot = gpu_screen.grab()
    assert shot.get_at((10, 10))[:3] == (200, 0, 0)
    assert shot.get_at((110, 10))[:3] == (0, 0, 0)  # not sent yet
    gpu_screen.compose(p)
    assert gpu_screen.grab().get_at((110, 10))[:3] == (0, 200, 0)


def test_a_look_of_the_apps_own_keeps_its_finish_on_the_gpu(gpu_screen):
    class Stripes(looks.Look):
        name = "stripes"

        def finish(self, s):
            for y in range(0, s.get_height(), 4):
                s.fill((0, 0, 0), (0, y, s.get_width(), 1))

    p = Painter(gpu_screen.surface, Stripes())
    p.fill((200, 200, 200))
    gpu_screen.compose(p)
    shot = gpu_screen.grab()
    assert shot.get_at((50, 0))[:3] == (0, 0, 0)
    assert shot.get_at((50, 1))[:3] != (0, 0, 0)


def test_power_bench_runs_through_a_screen(gpu_screen, monkeypatch):
    import bench

    r = bench.run_way(gpu_screen, "vfd", "animating", 0.3, True)
    assert r["frames"] > 0


def test_pictures_with_alpha_work_on_the_gpu_path(gpu_screen):
    """There is no display mode on the GPU path, so convert_alpha() fails; p.picture() and screen.ready() cope."""
    img = pygame.Surface((300, 200), pygame.SRCALPHA, 32)
    img.fill((200, 40, 40, 255))
    got = gpu_screen.ready(img)
    assert got.get_bitsize() == 32 and got.get_flags() & pygame.SRCALPHA
    p = Painter(gpu_screen.surface, looks.make("plain"))
    p.picture(img, pygame.Rect(10, 10, 150, 100))
    gpu_screen.compose(p)
    assert gpu_screen.grab().get_at((80, 50))[:3] == (200, 40, 40)
