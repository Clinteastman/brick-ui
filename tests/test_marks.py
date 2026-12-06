"""The chosen thing in dot-matrix: no edge round it (on the Brick an edge covered letters), and no edge or rule is
ever drawn within one dot of text, on any gallery screen, with either mark."""

import sys
from pathlib import Path

import pygame
import pytest

from brick_ui import Painter, looks
from brick_ui.looks import dotmatrix as dm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gallery  # noqa: E402

W, H = 1024, 768


def sides(rect, width):
    """The four bands an edge of width px round rect lights (a rule is one band)."""
    if rect.w <= width or rect.h <= width:
        return [rect]
    return [pygame.Rect(rect.x, rect.y, rect.w, width), pygame.Rect(rect.x, rect.bottom - width, rect.w, width),
            pygame.Rect(rect.x, rect.y, width, rect.h), pygame.Rect(rect.right - width, rect.y, width, rect.h)]


def too_close(trace, n):
    """(text, edge) pairs where an edge comes within one dot (n px) of text: no whole unlit dot between them."""
    texts, edges = [], []
    for kind, rect, *rest in trace:
        if kind == "fill":  # a box over the screen hides what was drawn under it
            texts = [(r, t) for r, t in texts if not rect.colliderect(r)]
            edges = [e for e in edges if not rect.contains(e[0])]
        elif kind == "darken":
            continue
        elif kind == "text":
            texts.append((rect, rest[0]))
        else:
            edges.append((rect, rest[0]))
    out = []
    for rect, width in edges:
        w = max(n, -(-width // n) * n)
        for band in sides(rect, w):
            for r, t in texts:
                if band.colliderect(r.inflate(2 * n - 2, 2 * n - 2)):
                    out.append((t, tuple(rect)))
    return out


@pytest.mark.parametrize("mark", dm.MARKS)
@pytest.mark.parametrize("scene", sorted(gallery.SCENES))
def test_no_edge_within_a_dot_of_text(scene, mark):
    look = dm.DotMatrix(mark=mark)
    p = Painter(pygame.Surface((W, H)), look)
    p.trace = []
    p.fill()
    gallery.SCENES[scene](p)
    assert too_close(p.trace, look.snap) == []


def shown_level(s, rect):
    """The brightest grey in rect of a frame as drawn (dot-matrix draws grey levels)."""
    return max(s.get_at((x, y))[0] for x in range(rect.x, rect.right) for y in range(rect.y, rect.bottom))


def test_bright_lights_the_chosen_text_fully_and_draws_no_edge():
    s = pygame.Surface((W, H))
    p = Painter(s, dm.DotMatrix(mark="bright"))
    p.trace = []
    p.fill()
    p.chosen((40, 100, 400, 50), (255, 150, 30), 2)
    p.text(60, 110, "CHOSEN", 3, (242, 242, 242))
    p.text(60, 210, "OTHER", 3, (242, 242, 242))
    p.text(60, 310, "DIM", 3, (140, 140, 140))
    assert not [e for e in p.trace if e[0] == "edge"]
    chosen, other, dim = (shown_level(s, pygame.Rect(60, y, 200, 30)) for y in (110, 210, 310))
    assert chosen == 255 and dim < other < chosen


def test_inverse_is_a_lit_bar_with_dark_letters():
    s = pygame.Surface((W, H))
    p = Painter(s, dm.DotMatrix(mark="inverse"))
    p.fill()
    p.chosen((40, 100, 400, 50), (255, 150, 30), 2)
    w = p.text(60, 110, "CHOSEN", 3, (242, 242, 242))
    assert s.get_at((45, 105))[:3] == (255, 255, 255)  # the bar
    letters = [s.get_at((x, y))[0] for x in range(60, 60 + w) for y in range(110, 135)]
    assert 0 in letters and 255 in letters  # off letters on it


def test_inverse_is_the_default_and_its_letters_are_off_a_dot_inside_the_bar():
    s = pygame.Surface((W, H))
    look = dm.DotMatrix()
    assert look.mark == "inverse"
    p = Painter(s, look)
    p.fill()
    p.chosen((40, 100, 400, 40), (255, 150, 30), 0)  # too low for its two lines: the bar grows
    p.text(60, 100, "TITLE", 3)
    p.text(60, 130, "SECOND LINE", 2)
    bar = [y for y in range(90, 180) if s.get_at((45, y))[:3] == (255, 255, 255)]
    assert bar[0] <= 95 and bar[-1] >= 159  # a dot over the first line and under the second
    p.finish()
    lit, off = s.get_at((47, 117))[:3], s.get_at((62, 102))[:3]
    assert sum(off) <= sum(look.preset.gap) + 6 < sum(look.background()) < sum(lit)  # off: as dark as the gaps


def test_other_looks_keep_the_edge():
    for name in ("plain", "vfd"):
        p = Painter(pygame.Surface((W, H)), looks.make(name))
        p.trace = []
        p.chosen((40, 100, 400, 50), (255, 150, 30), 2)
        assert [e for e in p.trace if e[0] == "edge"]


def test_only_the_agreed_marks():
    with pytest.raises(ValueError):
        dm.DotMatrix(mark="box")


@pytest.mark.parametrize("mark", dm.MARKS)
def test_the_chosen_rows_right_hand_tag_stays_on_the_bar(mark):
    from brick_ui import parts
    from brick_ui.parts import Row

    p = Painter(pygame.Surface((W, H)), dm.DotMatrix(mark=mark))
    p.trace = []
    p.fill()
    parts.list_rows(p, [Row("One"), Row("Two", right="Open")], 1)
    trace = p.trace
    tag = [r for kind, r, *rest in trace if kind == "text" and rest[0] == "Open"][0]
    fills_after = [r for kind, r, *rest in trace[trace.index(("text", tag, "Open")) + 1:] if kind == "fill"]
    assert not [r for r in fills_after if r.colliderect(tag)]  # nothing covers it once drawn
    assert any(tag.colliderect(r) for r, _dark in p._marks)  # inside the mark: it gets the mark's text


@pytest.mark.parametrize("pitch", dm.PITCHES)
@pytest.mark.parametrize("count", (5, 6, 7, 8))
def test_settings_on_a_dot_grid_mark_only_the_chosen_row(pitch, count):
    """Settings at every pitch and up to eight rows (the tightest step): the inverse bar, grown round the chosen
    row's help, never reaches the rows next to it (they would turn inverse too), no two texts touch, and all of it
    stays above the hints."""
    from brick_ui import parts
    from brick_ui.style import BOTTOM

    rows = [("Name %d" % i, "On", "What setting %d does." % i) for i in range(count)]
    for cursor in range(count):
        s = pygame.Surface((W, H))
        p = Painter(s, dm.DotMatrix(pitch=pitch))
        p.fill()
        p.trace = []
        parts.settings(p, rows, cursor)
        (bar, dark), = p._marks
        assert dark
        texts = [(r, t) for kind, r, *rest in p.trace if kind == "text" for t in rest]
        mine = {">", rows[cursor][0], rows[cursor][1], rows[cursor][2]}
        for rect, text in texts:
            assert rect.bottom <= BOTTOM, (text, rect)
            if text not in mine:
                assert not bar.inflate(0, 2 * pitch).colliderect(rect), (cursor, text, rect, bar)
        for i, (a, ta) in enumerate(texts):
            for b, tb in texts[i + 1:]:
                assert not a.inflate(0, 2 * pitch).colliderect(b) or a.y == b.y, (cursor, ta, a, tb, b)


def test_gpu_frames_clear_the_chosen_marks():
    """The GPU path does not call Painter.finish(): show() must still forget this frame's marks, so a row drawn
    in the next frame without a fill is not taken for the old chosen one."""
    from brick_ui.screen import Screen

    screen = Screen.open(mode="gpu", fullscreen=False)
    try:
        p = Painter(screen.surface, looks.make("dotmatrix"))
        p.fill()
        p.chosen((40, 200, 600, 40), colour=(255, 170, 0), width=0)
        assert p._marks
        screen.show(p, [pygame.Rect(0, 0, W, H)])
        assert not p._marks
        shown = []
        for _ in range(4):  # the same frame with "auto": shown, then skipped once still
            p.fill()
            p.chosen((40, 200, 600, 40), colour=(255, 170, 0), width=0)
            shown.append(screen.show(p, "auto"))
            assert not p._marks
        assert shown[0] is True and shown[-1] is False
    finally:
        screen.close()


def overlapping_text(trace):
    """Pairs of texts drawn over each other (a box over the screen hides what was under it)."""
    texts, out = [], []
    for kind, rect, *rest in trace:
        if kind == "fill":
            texts = [(r, t) for r, t in texts if not rect.colliderect(r)]
        elif kind == "text":
            out += [(t, rest[0]) for r, t in texts if r.colliderect(rect)]
            texts.append((rect, rest[0]))
    return out


@pytest.mark.parametrize("pitch", dm.PITCHES)
@pytest.mark.parametrize("scene", sorted(gallery.SCENES))
def test_no_text_drawn_over_text_at_any_pitch(scene, pitch):
    p = Painter(pygame.Surface((W, H)), dm.DotMatrix(pitch=pitch))
    p.trace = []
    p.fill()
    gallery.SCENES[scene](p)
    assert overlapping_text(p.trace) == []


@pytest.mark.parametrize("pitch", dm.PITCHES)
def test_cell_map_on_a_dot_grid_has_even_cells_and_its_legend_fits(pitch):
    from brick_ui import parts
    from brick_ui.style import RIGHT

    p = Painter(pygame.Surface((W, H)), dm.DotMatrix(pitch=pitch))
    p.fill()
    p.trace = []
    parts.cell_map(p, [2] * 120 + [0] * 136)
    cells = [r for kind, r, *rest in p.trace if kind in ("fill", "edge")][:256]  # then the legend's swatches
    assert len({(r.w, r.h) for r in cells}) == 1, {(r.w, r.h) for r in cells}
    assert len({b.x - a.x for a, b in zip(cells, cells[1:]) if b.y == a.y}) == 1
    words = [r for kind, r, *rest in p.trace if kind == "text"]
    assert words and all(r.right <= RIGHT for r in words), words


def test_a_box_over_the_chosen_row_ends_its_mark():
    """A toast over settings with the first row chosen: the toast's lines are its own, not the row's (they went
    dark, off, as the inverse bar's letters do)."""
    from brick_ui import parts

    look = looks.make("dotmatrix")
    s = pygame.Surface((W, H))
    p = Painter(s, look)
    p.fill()
    p.trace = []
    parts.settings(p, [("Name %d" % i, "On", "What it does.") for i in range(8)], 0)
    box = parts.toast(p, "Saved the firmware to the Brick and the FM-1, checked it twice over, and kept a copy of "
                         "the old one.")
    assert not any(m[0].colliderect(box) for m in p._marks)
    lines = [r for kind, r, *rest in p.trace if kind == "text" and box.contains(r)]
    assert len(lines) >= 3
    unlit = sum(look.unlit_drawn())
    for r in lines:
        assert max(sum(s.get_at((x, y))[:3]) for x in range(r.x, r.right) for y in range(r.y, r.bottom)) > unlit


def fills_cutting_text(trace):
    """(fill, text) where a fill drawn after the text covers part of it (a box over the screen covers all of it)."""
    texts, out = [], []
    for kind, rect, *rest in trace:
        if kind == "darken":  # a box over the screen: what was drawn before is behind it
            texts = []
        elif kind == "text":
            texts.append((rect, rest[0]))
        elif kind == "fill":
            out += [(tuple(rect), t) for r, t in texts if rect.colliderect(r) and not rect.contains(r)]
            texts = [(r, t) for r, t in texts if not rect.contains(r)]
    return out


@pytest.mark.parametrize("pitch", dm.PITCHES)
@pytest.mark.parametrize("scene", sorted(gallery.SCENES))
def test_no_fill_cuts_into_text_at_any_pitch(scene, pitch):
    p = Painter(pygame.Surface((W, H)), dm.DotMatrix(pitch=pitch))
    p.trace = []
    p.fill()
    gallery.SCENES[scene](p)
    assert fills_cutting_text(p.trace) == []


@pytest.mark.parametrize("pitch", dm.PITCHES)
def test_item_rows_chips_clear_the_maker_line(pitch):
    from brick_ui import parts

    for sel in range(4):
        p = Painter(pygame.Surface((W, H)), dm.DotMatrix(pitch=pitch))
        p.trace = []
        p.fill()
        parts.item_rows(p, gallery.items(), sel)
        assert fills_cutting_text(p.trace) == []


@pytest.mark.parametrize("pitch", dm.PITCHES)
@pytest.mark.parametrize("top", range(90, 100))
def test_item_rows_keep_text_apart_wherever_they_start(pitch, top):
    """Rows at any y (snapping differs): no text over text and no fill into text, every row chosen in turn."""
    from brick_ui import parts

    for sel in range(4):
        p = Painter(pygame.Surface((W, H)), dm.DotMatrix(pitch=pitch))
        p.trace = []
        p.fill()
        parts.item_rows(p, gallery.items(), sel, top=top)
        assert overlapping_text(p.trace) == [] and fills_cutting_text(p.trace) == [], (sel,)


@pytest.mark.parametrize("mark", dm.MARKS)
def test_a_chosen_card_shows_even_with_nothing_to_light(mark):
    """Cards whose name is already fully lit and with nothing else on them: the chosen one still looks chosen."""
    from brick_ui import parts
    from brick_ui.parts import Item
    from brick_ui.style import BLUE

    def frame(sel):
        s = pygame.Surface((W, H))
        p = Painter(s, dm.DotMatrix(mark=mark))
        p.fill()
        parts.item_cards(p, [Item("One", colour=BLUE), Item("Two", colour=BLUE)], sel)
        p.finish()
        return pygame.image.tobytes(s, "RGB")

    assert frame(0) != frame(1)


@pytest.mark.parametrize("look", ["plain", "vfd", "dotmatrix"])
@pytest.mark.parametrize("step", [0, 1, 2])
def test_the_step_trail_has_a_mark_between_steps_only(look, step):
    p = Painter(pygame.Surface((W, H)), looks.make(look))
    p.trace = []
    p.header("Installing", step=step)
    assert [t for kind, r, *rest in p.trace if kind == "text" for t in rest].count(">") == 2


@pytest.mark.parametrize("mark", dm.MARKS)
def test_a_chosen_item_row_shows_even_with_nothing_to_light(mark):
    from brick_ui import parts
    from brick_ui.parts import Item
    from brick_ui.style import BLUE

    def frame(sel):
        s = pygame.Surface((W, H))
        p = Painter(s, dm.DotMatrix(mark=mark))
        p.fill()
        parts.item_rows(p, [Item("One", colour=BLUE), Item("Two", colour=BLUE)], sel)
        p.finish()
        return s

    a, b = frame(0), frame(1)
    # the first row, shut in b: its own area differs once it is chosen in a
    top = pygame.Rect(0, 96, W, 104)
    assert pygame.image.tobytes(a.subsurface(top), "RGB") != pygame.image.tobytes(b.subsurface(top), "RGB")


@pytest.mark.parametrize("look", looks.READY)
@pytest.mark.parametrize("scene", sorted(gallery.SCENES))
def test_no_text_past_the_screen_edge(scene, look):
    """Every line of text on every gallery screen stays on the screen, in every look (dot-matrix letters are
    wider: the settings help ran off the right edge in 0.5.0)."""
    p = Painter(pygame.Surface((W, H)), looks.make(look))
    p.trace = []
    p.fill()
    gallery.SCENES[scene](p)
    screen = pygame.Rect(0, 0, W, H)
    assert [t for kind, rect, *t in p.trace if kind == "text" and not screen.contains(rect)] == []


@pytest.mark.parametrize("look", looks.READY)
def test_settings_help_lines_fit_whole(look):
    """The shared settings rows' help lines fit without being cut, even in dot-matrix's wider letters."""
    from brick_ui import parts, settings

    p = Painter(pygame.Surface((W, H)), looks.make(look))
    s = settings.Settings("test", Path("/nonexistent/settings.json"))
    s.data = {"look": look}  # this look's rows (VFD has MESH)
    for _name, _value, what in settings.shown(s):
        assert p.width(what, p.small) <= parts.RIGHT - parts.LEFT - 44, what
