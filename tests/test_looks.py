import pygame
import pytest

from brick_ui import Painter, looks
from brick_ui.looks import vfd
from brick_ui.style import AMBER, BLUE, INK, LINE, RED


def test_make_and_names():
    assert looks.make("plain").name == "plain"
    assert looks.make("vfd").name == "vfd"
    assert looks.make("dotmatrix").name == "dotmatrix"
    assert looks.READY == ("plain", "vfd", "dotmatrix")
    with pytest.raises(ValueError):
        looks.make("neon")


def test_next_look_goes_round():
    assert looks.next_look("plain") == "vfd"
    assert looks.next_look("vfd") == "dotmatrix"
    assert looks.next_look("dotmatrix") == "plain"


def test_every_look_colour_and_dimmer_is_readable():
    bad = []
    for name, colour, step in looks.combinations():
        look = looks.make(name, step, colour)
        bad += [(name, colour, step, role, round(r, 2)) for role, r, need in look.readability() if r < need]
    assert bad == []


def test_colour_presets_first_is_agreed():
    assert looks.make("vfd").preset.name == "bluegreen"
    assert looks.make("dotmatrix").preset.lit == (170, 240, 255)
    assert looks.make("dotmatrix").preset.unlit == (6, 24, 74)
    assert looks.make("vfd", colour="nope").preset.name == "bluegreen"
    l = looks.make("plain")
    l.set_colour("blue")
    assert l.colour(AMBER) == (90, 170, 255)


def test_dimmer_steps_and_cycle():
    assert looks.DIMMER_STEPS[looks.DIMMER_TOP] == 1.0
    assert list(looks.DIMMER_STEPS.values()) == sorted(looks.DIMMER_STEPS.values())
    assert looks.next_dimmer(looks.DIMMER_TOP) == 1
    assert looks.next_dimmer(1) == 2
    assert looks.next_dimmer(99) == 1  # unknown counts as the top step
    assert looks.make("vfd", 99).dimmer == looks.DIMMER_TOP


def test_plain_top_step_is_unchanged_and_lower_steps_darker():
    assert looks.make("plain").colour(AMBER) == AMBER
    one = looks.make("plain", 1).colour(AMBER)
    assert all(a < b for a, b in zip(one[:2], AMBER[:2]))


def test_set_dimmer_clears_the_colour_cache():
    look = looks.make("vfd")
    bright = look.colour(INK)
    look.set_dimmer(1)
    assert sum(look.colour(INK)) < sum(bright)


def test_vfd_agreed_colours():
    level, warm = vfd.light_level(BLUE)
    assert not warm and level == pytest.approx(1.0, abs=0.05)  # the chosen one lights fully
    level, warm = vfd.light_level(INK)
    assert not warm and level <= vfd.OTHER_MAX  # white at 0.76 at most
    for c in (AMBER, RED):
        assert vfd.light_level(c)[1]  # warm colours go amber
    v = looks.make("vfd")
    r, g, b = v.colour(INK)
    assert g > r and b > r  # blue-green phosphor
    r, g, b = v.colour(AMBER)
    assert r > g > b  # amber
    assert v.colour((0, 0, 0)) == (0, 0, 0)
    assert sum(v.colour(LINE)) < sum(v.colour(INK))


def test_vfd_lower_dimmer_is_darker_at_every_step():
    sums = [sum(looks.make("vfd", n).colour(BLUE)) for n in sorted(looks.DIMMER_STEPS)]
    assert sums == sorted(sums) and len(set(sums)) == len(sums)


@pytest.mark.parametrize("mesh", list(vfd.MESHES))
def test_mesh_tile_repeats_in_whole_px_and_has_holes_and_wire(mesh):
    pitch, _wire = vfd.MESHES[mesh]
    tile = vfd.mesh_tile(mesh)
    assert tile.get_width() == round(pitch * vfd.mesh_across(mesh))  # 4.5 px: two holes, 9 px
    assert tile.get_height() == vfd.mesh_rows(mesh)
    values = {tile.get_at((x, y))[0] for x in range(tile.get_width()) for y in range(tile.get_height())}
    assert max(values) > 200  # holes let light through
    assert min(values) < 120  # the wire between holds it back (15%, softened by averaging)


def test_mesh_is_chosen_by_name_and_unknown_is_the_agreed_one():
    assert vfd.MESH == "bold" and looks.make("vfd").mesh_name == "bold"
    assert looks.make("vfd", mesh="fine").mesh_name == "fine"
    assert looks.make("vfd", mesh="huge").mesh_name == "bold"
    assert looks.make("plain", mesh="fine").mesh_name is None  # looks without a mesh ignore it
    assert vfd.MESH_TITLES.keys() == vfd.MESHES.keys()


def lit_block(look, dimmer_colour=INK):
    s = pygame.Surface((1024, 768))
    p = Painter(s, look)
    p.fill()
    p.rect(dimmer_colour, (300, 300, 200, 100))
    look.finish(s)
    return s


def test_finish_keeps_mesh_texture_at_every_dimmer_step():
    """Lower steps dim the light but keep the texture: inside a lit block the mesh still makes light and dark."""
    for step in looks.DIMMER_STEPS:
        s = lit_block(looks.make("vfd", step))
        row = [s.get_at((x, 350))[0] for x in range(380, 420)]  # red: green clips in a big lit block
        assert max(row) - min(row) > 8, step


def test_finish_glow_around_light_and_ghost_unchanged():
    s = lit_block(looks.make("vfd"))
    assert s.get_at((300 + 100, 300 - 6))[1] > s.get_at((300 + 100, 300 - 60))[1]  # glow just outside


def centroid(s, box, skip):
    """Where the light in box sits, leaving out the rect skip (the lit block itself), so only glow counts."""
    x0, y0, x1, y1 = box
    total = sx = sy = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if skip.collidepoint(x, y):
                continue
            v = s.get_at((x, y))[1]
            total, sx, sy = total + v, sx + v * x, sy + v * y
    return sx / total, sy / total


def test_glow_is_centred_on_the_light():
    """smoothscale stretches corner to corner; the glow must not drift towards the bottom right (it drifted
    25 px at the bottom of the screen before grow())."""
    look = looks.make("vfd")
    for x, y in ((60, 60), (500, 380), (880, 660)):
        s = pygame.Surface((1024, 768))
        s.fill((255, 255, 255), (x, y, 24, 24))
        look.finish(s)
        cx, cy = centroid(s, (x - 60, y - 60, x + 84, y + 84), pygame.Rect(x - 3, y - 3, 30, 30))
        assert abs(cx - (x + 11.5)) < 3 and abs(cy - (y + 11.5)) < 3, (x, y, cx, cy)


def test_finish_is_quick_enough(benchmark=None):
    import time

    look = looks.make("vfd")
    s = lit_block(look)
    t = time.perf_counter()
    for _ in range(20):
        look.finish(s)
    assert (time.perf_counter() - t) / 20 < 0.05  # generous on a PC; tools/bench.py measures the Brick


def test_surface_picture_in_each_look():
    pic = pygame.Surface((40, 20))
    pic.fill((200, 100, 50))
    for name in looks.READY:
        out = looks.make(name, 2).surface(pic)
        assert out.get_size() == (40, 20) and out is not pic
    assert pic.get_at((0, 0))[:3] == (200, 100, 50)


def test_pil_picture_in_each_look():
    Image = pytest.importorskip("PIL.Image")
    img = Image.new("RGB", (8, 8), (200, 200, 200))
    for name in looks.READY:
        for step in looks.DIMMER_STEPS:
            out = looks.make(name, step).picture(img)
            assert out.size == (8, 8)
    r, g, b = looks.make("vfd").picture(img).getpixel((0, 0))
    assert g > r


def test_glow_is_kept_between_frames_and_redone_on_change():
    look = looks.make("vfd")
    s = pygame.Surface((1024, 768))
    look.finish(s)
    first = look.glow
    look.finish(s)
    assert look.glow is first  # kept: worked out only every GLOW_EVERY frames
    look.changed()
    look.finish(s)
    assert look.glow is not first
    looks.make("plain").changed()  # every look has it
