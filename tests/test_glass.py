import pygame
import pytest

from brick_ui import Painter, glass, looks
from brick_ui.screen import Screen

SIZE = (240, 160)
ALL = dict(bend=6, ghost=0.2, ghost_offset=(3, 2), blur=3, fresnel=0.4, shine=0.5, tint=(180, 200, 230),
           tint_amount=0.4, haze=0.2, soften=2)


def stripes(size=SIZE):
    s = pygame.Surface(size)
    for x in range(0, size[0], 8):
        s.fill((230, 60, 40) if x // 8 % 2 else (20, 40, 200), (x, 0, 8, size[1]))
    for y in range(0, size[1], 20):
        s.fill((250, 250, 250), (0, y, size[0], 2))
    return s


def same(a, b, rect=None):
    rect = pygame.Rect(rect or a.get_rect())
    return pygame.image.tobytes(a.subsurface(rect), "RGB") == pygame.image.tobytes(b.subsurface(rect), "RGB")


def test_flat_glass_changes_nothing():
    flat = pygame.Surface(SIZE)
    flat.fill((0, 0, 0))
    behind = stripes()
    assert same(glass.Glass(flat, **ALL).bent(behind), behind)


def test_a_dome_bends_and_leaves_the_outside_alone():
    behind = stripes()
    height = pygame.Surface(SIZE)
    height.fill((0, 0, 0))
    height.blit(glass.dome((120, 120)), (60, 20))
    out = glass.Glass(height, bend=8).bent(behind)
    assert same(out, behind, (0, 0, 50, 160))  # left of the dome: as it was
    assert not same(out, behind, (60, 20, 120, 120))


def test_thickness_tints_and_hazes():
    white = pygame.Surface(SIZE)
    white.fill((255, 255, 255))
    out = glass.Glass(glass.slab(SIZE, top=255), bend=0, tint=(255, 0, 0), tint_amount=1.0).bent(white)
    assert out.get_at((120, 80))[:3] == (255, 0, 0)
    out = glass.Glass(glass.slab(SIZE, top=255), bend=0, haze=0.5, haze_colour=(0, 0, 0)).bent(white)
    assert 120 < out.get_at((120, 80))[0] < 136


def test_numpy_and_plain_give_the_same_picture():
    pytest.importorskip("numpy")
    behind = stripes()
    height = glass.slab(SIZE, edge=20)
    height.blit(glass.dome((80, 80), 255, 200), (80, 40))
    a = glass.Glass(height, numpy=False, **ALL).bent(behind)
    b = glass.Glass(height, numpy=True, **ALL).bent(behind)
    assert same(a, b)


def test_the_work_is_spread_and_shown_only_when_done():
    behind = stripes()
    b = glass.Glass(glass.slab(SIZE), **ALL).bake(behind)
    calls = 0
    while b.busy:
        b.work(0)  # one small step a call
        calls += 1
        if b.busy:
            assert same(b.surface, behind)  # nothing half-baked is shown
    assert calls > 10 and b.done == 1
    assert not same(b.surface, behind)


def test_dirty_rebakes_only_round_the_change():
    behind = stripes()
    g = glass.Glass(glass.slab(SIZE), **ALL)
    b = g.bake(behind)
    b.finish()
    before = b.surface.copy()
    b.take_changes()
    behind.fill((0, 255, 0), (100, 60, 20, 20))
    b.dirty((100, 60, 20, 20))
    b.finish()
    assert b.done == 2
    assert not same(b.surface, before, (100, 60, 20, 20))
    assert same(b.surface, before, (0, 0, 40, 160))  # far from it: untouched
    (r,) = b.take_changes()
    assert r.contains(pygame.Rect(100, 60, 20, 20)) and r.w < SIZE[0]
    assert same(b.surface, g.bent(behind))  # the same as baking it all again


def test_dirty_rects_that_touch_are_joined():
    b = glass.Glass(glass.slab(SIZE), bend=2).bake(stripes())
    b.finish()
    b.dirty((10, 10, 10, 10))
    b.dirty((15, 15, 10, 10))
    b.dirty((200, 120, 5, 5))
    assert len(b.queue) == 2


def test_sizes_must_match():
    with pytest.raises(ValueError):
        glass.Glass(glass.slab(SIZE)).bake(pygame.Surface((10, 10)))
    with pytest.raises(ValueError):
        glass.Glass(glass.slab(SIZE), thickness=pygame.Surface((10, 10)))


def draw(p, bake):
    p.fill()
    p.glass(bake, (100, 200))


def test_painter_glass_soft_path_and_dimmer(screen):
    b = glass.Glass(glass.slab(SIZE), **ALL).bake(stripes())
    b.finish()
    p = Painter(screen, looks.make("plain"))
    draw(p, b)
    p.finish()
    assert screen.get_at((220, 280)) == b.surface.get_at((120, 80))
    p = Painter(screen, looks.make("plain", 1))
    draw(p, b)
    p.finish()
    dim = screen.get_at((220, 280))[:3]
    assert sum(dim) < sum(b.surface.get_at((120, 80))[:3])
    # a re-bake is shown dimmed too, not the old dimmed copy
    b.behind.fill((255, 255, 255))
    b.dirty(b.surface.get_rect())
    b.finish()
    draw(p, b)
    p.finish()
    assert screen.get_at((220, 280))[:3] != dim


def test_painter_glass_bakes_as_it_shows(screen):
    b = glass.Glass(glass.slab(SIZE), **ALL).bake(stripes())
    p = Painter(screen, looks.make("plain"))
    for _ in range(500):
        p.glass(b, (0, 0), ms=2)
        p.over.clear()
        if not b.busy:
            break
    assert not b.busy


@pytest.fixture(scope="module")
def gpu_screen():
    s = Screen.open(mode="gpu", fullscreen=False)
    yield s
    s.close()


def test_gpu_matches_soft_and_follows_a_rebake(gpu_screen):
    behind = stripes()
    b = glass.Glass(glass.slab(SIZE), **ALL).bake(behind)
    b.finish()
    soft = pygame.Surface((1024, 768))
    for _ in range(2):
        p = Painter(gpu_screen.surface, looks.make("plain"))
        draw(p, b)
        gpu_screen.compose(p)
        got = gpu_screen.grab()
        q = Painter(soft, looks.make("plain"))
        draw(q, b)
        q.finish()
        for xy in ((105, 205), (220, 280), (300, 340), (180, 230)):
            a, c = got.get_at(xy)[:3], soft.get_at(xy)[:3]
            assert max(abs(x - y) for x, y in zip(a, c)) <= 12, (xy, a, c)
        behind.fill((0, 255, 0), (100, 60, 40, 40))  # then a re-bake: the texture follows it
        b.dirty((100, 60, 40, 40))
        b.finish()


@pytest.mark.parametrize("rect", [(0, 0, 8, 8), (230, 150, 10, 10), (37, 91, 61, 13), (120, 0, 3, 160)])
def test_a_part_rebaked_matches_a_whole_bake(rect):
    behind = stripes()
    height = glass.slab(SIZE, edge=30)
    height.blit(glass.dome((90, 70), 255, 200), (70, 40))
    g = glass.Glass(height, **ALL)
    b = g.bake(behind)
    b.finish()
    behind.fill((0, 255, 0), rect)
    b.dirty(rect)
    b.finish()
    assert same(b.surface, g.bent(behind))


def test_shine_sums_both_axes_before_it_clamps():
    """A slope facing away along x and towards the light along y, more away than towards: no shine."""
    h = pygame.Surface(SIZE)
    for x in range(SIZE[0]):  # falls to the right fast (faces away from a top-left light along x)
        h.fill((max(0, 240 - x), 0, 0), (x, 0, 1, SIZE[1]))
    rise = pygame.Surface(SIZE)
    for y in range(SIZE[1]):  # rises downward slowly (faces the light along y)
        rise.fill((y // 4, 0, 0), (0, y, SIZE[0], 1))
    h.blit(rise, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    g = glass.Glass(h, bend=0, shine=1.0, light=(-1, -1))
    assert g.add is None or g.add.get_at((120, 80))[0] == 0


def test_shift_map_moves_by_its_own_numbers():
    behind = stripes()
    shift = pygame.Surface(SIZE)
    shift.fill((128, 128, 128))
    shift.fill((128 + 5, 128, 128), (100, 0, 40, 160))  # these columns read 5 px to the right
    out = glass.Glass(shift=shift).bent(behind)
    assert out.get_at((110, 50)) == behind.get_at((115, 50))
    assert out.get_at((10, 50)) == behind.get_at((10, 50))


def test_fresnel_map_darkens_and_reflects_and_haze_goes_to_the_mean():
    behind = pygame.Surface(SIZE)
    behind.fill((200, 100, 0))
    behind.fill((0, 100, 200), (0, 0, 120, 160))  # mean (100, 100, 100)
    edge = pygame.Surface(SIZE)
    edge.fill((0, 0, 0))
    edge.fill((255, 255, 255), (0, 0, 20, 160))
    flat = pygame.Surface(SIZE)
    flat.fill((0, 0, 0))
    out = glass.Glass(flat, bend=0, thickness=flat, fresnel=0.5, fresnel_map=edge, reflect=(40, 40, 40)).bent(behind)
    assert abs(out.get_at((5, 50))[2] - (100 + 20)) <= 2  # 200 x 0.5 + 40 x 0.5
    thick = pygame.Surface(SIZE)
    thick.fill((255, 255, 255))
    out = glass.Glass(flat, bend=0, thickness=thick, haze=0.5, haze_colour=None).bent(behind)
    assert abs(out.get_at((200, 50))[0] - 150) <= 2 and abs(out.get_at((200, 50))[2] - 50) <= 2


def test_glass_maps_tool(tmp_path):
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    import glass_maps

    h = np.zeros((40, 60), np.uint16)
    h[10:30, 10:50] = np.linspace(0, 65535, 40, dtype=np.uint16)[None, :]  # a ramp: rises to the right
    Image.fromarray(h).save(tmp_path / "h.png")
    assert glass_maps.main([str(tmp_path / "h.png"), str(tmp_path / "s.png"), "--scale", "1.6", "--smooth", "0"]) == 0
    s = np.asarray(Image.open(tmp_path / "s.png"))
    assert s[20, 30, 0] == 128 + round(1.6 / 39 * 110)  # slope 1.6 / 39 a pixel, 110 px a unit
    assert s[20, 30, 1] == 128 and s[0, 0, 0] == 128
    shift = pygame.image.load(str(tmp_path / "s.png"))
    assert glass.Glass(shift=shift).reach == 14  # the ramp's cliff edges reach the most
