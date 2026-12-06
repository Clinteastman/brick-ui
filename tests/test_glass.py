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


def test_frost_blurs_and_hazes_only_where_it_is_set():
    behind = stripes()
    flat = pygame.Surface(SIZE)
    flat.fill((0, 0, 0))
    frost = pygame.Surface(SIZE)
    frost.fill((0, 0, 0))
    frost.fill((255, 255, 255), (120, 0, 120, 160))
    out = glass.Glass(flat, bend=0, frost=frost, frost_blur=16, frost_haze=0.5,
                      frost_colour=(255, 255, 255)).bent(behind)
    assert same(out, behind, (0, 0, 100, 160))  # no frost: as it was
    # frosted: the stripes are smeared and lifted toward white
    row = [out.get_at((x, 50))[:3] for x in range(160, 200)]
    assert max(c[0] for c in row) - min(c[0] for c in row) < 60
    assert min(c[2] for c in row) > 100


def test_sheen_adds_its_colour_by_the_map():
    behind = pygame.Surface(SIZE)
    behind.fill((40, 40, 40))
    flat = pygame.Surface(SIZE)
    flat.fill((0, 0, 0))
    sheen = pygame.Surface(SIZE)
    sheen.fill((0, 0, 0))
    sheen.fill((255, 255, 255), (0, 0, 60, 160))
    out = glass.Glass(flat, bend=0, sheen=sheen, sheen_amount=0.5).bent(behind)
    assert abs(out.get_at((10, 10))[0] - (40 + 128)) <= 2
    assert out.get_at((100, 10))[:3] == (40, 40, 40)


def test_bands_make_soft_diagonal_light():
    b = glass.bands((200, 120), angle=-30, width=20, gap=50)
    assert b.get_size() == (200, 120)
    values = {b.get_at((x, 60))[0] for x in range(200)}
    assert max(values) > 100 and min(values) == 0 and len(values) > 10  # bands, with soft edges


@pytest.mark.parametrize("rect, blurs", [((0, 0, 8, 8), (3, 4)), ((37, 91, 61, 13), (3, 4)),
                                         ((200, 30, 30, 30), (3, 4)), ((37, 91, 61, 13), (7, 5)),
                                         ((0, 120, 40, 40), (15, 16))])
def test_a_part_rebaked_matches_a_whole_bake_with_frost(rect, blurs):
    behind = stripes()
    frost = glass.slab(SIZE, edge=10, top=255)
    opts = dict(ALL, blur=blurs[0])
    g = glass.Glass(glass.slab(SIZE, edge=30), frost=frost, frost_blur=blurs[1], sheen=glass.bands(SIZE), **opts)
    assert g.halo == 3 * sum(blurs)  # each blur's own reach, not a common multiple of the two
    b = g.bake(behind)
    b.finish()
    behind.fill((0, 255, 0), rect)
    b.dirty(rect)
    b.finish()
    assert same(b.surface, g.bent(behind))


def test_glass_maps_bend_by_thickness_frost_and_dimples():
    np = pytest.importorskip("numpy")
    import glass_maps

    t = np.array([[0, 64, 255]], np.float64)
    w = glass_maps.by_thickness(t, thin=0.1, power=1.0)
    assert np.allclose(w, [[0.1, 0.1 + 0.9 * 64 / 255, 1.0]])
    h = np.tile(np.linspace(0, 1, 40), (10, 1))
    thick = np.zeros((10, 40))
    thick[:, 20:] = 255
    s = glass_maps.shift_map(h, per_slope=200, most=14, smooth=0, weight=glass_maps.by_thickness(thick))
    assert s[5, 10, 0] == 128 and s[5, 30, 0] > 128  # thin: no bend; thick: bent
    f = glass_maps.frost_map(thick, start=180)
    assert f[:, :20].max() == 0 and f[:, 24:].min() > 0
    tx = glass_maps.textured(np.full((10, 10), 1.0), stipple=0.5, cell=5)
    assert tx.max() > tx.min() > 0  # the dimples vary it, and never take it away
    dx, dy = glass_maps.dimples(np.ones((10, 10)), cell=5, depth=2)
    assert dx[2, 0] > 0 and dx[2, 4] < 0 and abs(dx).max() <= 2
    lit = glass_maps.facets(np.ones((10, 10)), cell=5, light=(-1, 0))
    assert lit[2, 0] > lit[2, 4]  # the left side rises away from a light on the left: it faces it
    step = np.zeros((10, 20))
    step[:, 10:] = 1.0
    g = glass_maps.glints(step, smooth=0, gain=400)
    assert g[5, 9] > 100 and g[5, 2] == 0 and g[5, 17] == 0  # bright at the step only


@pytest.mark.parametrize("haze_colour", [(128, 128, 128), None])
def test_frost_haze_comes_after_the_haze(haze_colour):
    """Full frost haze toward a colour ends at that colour, whatever the ordinary haze added first."""
    behind = pygame.Surface(SIZE)
    behind.fill((200, 200, 200))
    full = pygame.Surface(SIZE)
    full.fill((255, 255, 255))
    flat = pygame.Surface(SIZE)
    flat.fill((0, 0, 0))
    out = glass.Glass(flat, bend=0, thickness=full, haze=0.5, haze_colour=haze_colour, frost=full, frost_blur=0,
                      frost_haze=1.0, frost_colour=(100, 100, 100)).bent(behind)
    assert all(abs(v - 100) <= 3 for v in out.get_at((120, 80))[:3])


def busy_shift():
    """A shift map with a run every pixel or two (fine stipple): far more runs a line than a step takes."""
    shift = pygame.Surface(SIZE)
    shift.fill((128, 128, 128))
    for x in range(0, SIZE[0], 2):
        shift.fill((131, 128, 128), (x, 0, 1, SIZE[1]))
    for y in range(0, SIZE[1], 4):
        shift.fill((131, 131, 128), (0, y, SIZE[0], 2))
    return shift


def test_a_line_with_many_runs_is_split_over_steps():
    g = glass.Glass(shift=busy_shift(), numpy=False)
    b = g.bake(stripes())
    steps = list(b._steps(g.row_runs, 0, SIZE[1], SIZE[0]))
    assert len(g.row_runs[2]) // 3 > glass.RUNS_A_STEP  # the case: one line (between the bands) is more than a step
    assert all((i1 - i0) // 3 <= glass.RUNS_A_STEP for _, _, i0, i1 in steps if i1 is not None)
    assert {(a, b_) for a, b_, _, _ in steps} >= {(2, 3)}  # line 2 is done over several steps, alone
    assert sum(1 for a, _, _, _ in steps if a == 2) > 1


def test_many_runs_bake_the_same_plain_numpy_and_by_parts():
    pytest.importorskip("numpy")
    behind = stripes()
    plain = glass.Glass(shift=busy_shift(), numpy=False, blur=2, ghost=0.2)
    want = glass.Glass(shift=busy_shift(), numpy=True, blur=2, ghost=0.2).bent(behind)
    assert same(plain.bent(behind), want)
    b = plain.bake(behind)
    b.finish()
    behind.fill((0, 255, 0), (50, 40, 30, 30))
    b.dirty((50, 40, 30, 30))
    b.finish()
    assert same(b.surface, plain.bent(behind))
