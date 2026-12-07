import pygame
import pytest

import gallery
from brick_ui import Hold, KeyboardState, Painter, looks, parts, pictures, style
from brick_ui.keyboard import CANCEL, DONE
from brick_ui.parts import Chip, Row
from brick_ui.style import AMBER, FOOT_RULE, H, INK, LEFT, RIGHT, W


@pytest.mark.parametrize("look", looks.READY)
@pytest.mark.parametrize("scene", list(gallery.SCENES))
def test_every_scene_draws_in_every_look(look, scene):
    s = gallery.render(gallery.SCENES[scene], looks.make(look))
    assert s.get_size() == (1024, 768)


def test_every_scene_at_low_dimmer():
    for name in looks.READY:
        gallery.render(gallery.scene_home, looks.make(name, 1))


def test_style_helpers():
    assert style.dim((100, 200, 50), 0.5) == (50, 100, 25)
    assert max(style.lift((10, 20, 30))) >= 170
    assert style.lift((200, 0, 0)) == (200, 0, 0)
    assert style.item_colour("#ff0000") == (255, 0, 0)
    assert style.item_colour("bad", "x") == style.item_colour(None, "x") in style.MORE_COLOURS
    assert [style.setting_step(n) for n in (5, 7, 8, 9)] == [90, 78, 66, 60]


def test_fit_and_wrap_never_too_wide(screen):
    p = Painter(screen)
    text = "A long line of words that will not fit in the room it is given at all"
    for size in (2, 3, 4):
        cut = p.fit(text, 300, size)
        assert cut.endswith("...") and p.width(cut, size) <= 300
        assert all(p.width(line, size) <= 300 for line in p.wrap(text, 300, size))
    assert p.fit("short", 300) == "short"
    assert p.wrap("averyveryverylongwordwithnospaces", 100, 3)  # broken, not lost
    cut = p.lines_cut(text, 200, 2, 2)
    assert len(cut) == 2 and cut[-1].endswith("...")


def test_text_goes_through_the_look(screen):
    p = Painter(screen, looks.make("plain", 1))
    p.fill()
    p.rect(AMBER, (0, 0, 4, 4))
    assert screen.get_at((1, 1))[:3] == looks.make("plain", 1).colour(AMBER)
    assert p.text(0, 100, "HI", 3) == p.width("HI", 3)
    assert p.text(0, 100, "") == 0


def test_fallback_font_for_other_scripts(screen):
    p = Painter(screen)
    assert p.width("日本", 3) > 0


def test_list_window_keeps_cursor_in_view():
    for sel in range(30):
        first, last = parts.window(sel, 30, 8)
        assert first <= sel < last and last - first <= 9


def test_list_rows_returns_fits(screen):
    p = Painter(screen)
    fits = parts.list_rows(p, [Row(str(n)) for n in range(40)], 20)
    assert fits >= 8
    assert parts.list_rows(p, [], 0) == fits


def test_chips_stop_at_the_edge(screen):
    p = Painter(screen)
    chips = [Chip("chip%d" % n, INK, n % 2 == 0) for n in range(30)]
    n = parts.draw_chips(p, LEFT, 100, RIGHT, chips)
    assert 0 < n < 30
    assert parts.draw_chips(p, LEFT, 100, RIGHT, [("tuple", INK, True)]) == 1


def test_big_number_follows_the_look(screen):
    assert looks.make("plain").digits == "lines" and looks.make("vfd").digits == "segments"
    for name in looks.READY:
        p = Painter(screen, looks.make(name))
        assert pictures.big_number_width(p, "42", 84) > 0
        pictures.big_number(p, RIGHT, 100, "42", 84, AMBER, right=True)


def test_unknown_picture_draws_nothing(screen):
    screen.fill((0, 0, 0))
    pictures.pictogram(Painter(screen), "nope", 100, 100, 80)
    assert pygame.transform.average_color(screen)[:3] == (0, 0, 0)


def test_add_a_picture(screen):
    @pictures.picture("test-dot")
    def _dot(pen, data):
        pen.ring(0, 0, .5, pen.tint, 0)

    screen.fill((0, 0, 0))
    pictures.pictogram(Painter(screen), "test-dot", 100, 100, 80, AMBER)
    assert screen.get_at((100, 100))[:3] == AMBER
    del pictures.PICTURES["test-dot"]


def test_keyboard_state():
    kb = KeyboardState()
    assert kb.chosen() == "q"
    for b in ("a", "right", "a", "y", "x"):
        kb.press(b)
    assert kb.text == "qw"
    kb.row = 4
    kb.col = 0
    assert kb.chosen() == "Space"
    kb.press("right")
    assert kb.chosen() == "Delete"  # wide keys are one step
    kb.press("right")
    kb.press("right")
    assert kb.chosen() == "Search"
    assert kb.press("a") == DONE
    assert kb.press("start") == DONE
    kb.press("left")
    assert kb.chosen() == "Clear"
    kb.press("a")
    assert kb.text == ""
    assert kb.press("b") == CANCEL
    kb.text = "x" * 40
    kb.type("y")
    assert len(kb.text) == 40


def test_hold():
    h = Hold(2.0)
    assert not h.press("b", 0)
    assert h.press("a", 0)
    assert h.held(1) == pytest.approx(0.5)
    assert not h.done(1.9)
    h.release("a")
    assert h.held(2) == 0 and not h.done(5)
    h.press("a", 10)
    h.press("a", 11)  # a repeat does not restart it
    assert h.done(12) and not h.done(12.1)


def test_picture_cache_is_per_look(screen):
    pic = pygame.Surface((50, 50))
    pic.fill((200, 200, 200))
    a = Painter(screen, looks.make("plain")).picture(pic, pygame.Rect(0, 0, 50, 50))
    b = Painter(screen, looks.make("vfd")).picture(pic, pygame.Rect(0, 0, 50, 50))
    assert a.size == b.size == (50, 50)


def test_colour_picture_sits_on_top_of_the_look(screen):
    pic = pygame.Surface((20, 20))
    pic.fill((200, 40, 40))
    for name in looks.READY:
        p = Painter(screen, looks.make(name))
        p.fill()
        p.picture(pic, pygame.Rect(100, 100, 20, 20))
        assert screen.get_at((110, 110))[:3] == (0, 0, 0)  # dark under it until finish
        p.finish()
        assert screen.get_at((110, 110))[:3] == (200, 40, 40), name
        assert not p.over
    p = Painter(screen, looks.make("vfd", 1))
    p.picture(pic, pygame.Rect(0, 0, 20, 20))
    p.finish()
    assert screen.get_at((10, 10))[:3] == tuple(round(v * looks.DIMMER_STEPS[1]) for v in (200, 40, 40))


def test_picture_in_look_goes_through_the_look(screen):
    pic = pygame.Surface((20, 20))
    pic.fill((200, 40, 40))
    p = Painter(screen, looks.make("dotmatrix"))
    p.picture(pic, pygame.Rect(0, 0, 20, 20), in_look=True)
    shown = screen.get_at((10, 10))[:3]
    grey = [(c - u) * 255 / (255 - u) for c, u in zip(shown, p.look.unlit_drawn())]
    assert max(grey) - min(grey) < 2  # grey: the dot-matrix shows pictures in its own shades (black as unlit)
    assert not p.over


def test_keep_puts_a_part_back_as_drawn(screen):
    p = Painter(screen, looks.make("vfd"))
    p.fill()
    p.rect((10, 200, 30), (50, 50, 40, 40))
    p.keep((50, 50, 40, 40))
    p.finish()
    assert screen.get_at((70, 70))[:3] == p.c((10, 200, 30))


def test_text_lands_on_the_dot_grid(screen):
    look = looks.make("dotmatrix")
    p = Painter(screen, look)
    p.fill()
    p.text(41, 30, "I", 4)
    xs = [x for x in range(30, 70) if screen.get_at((x, 32))[0]]
    assert xs and xs[0] % look.snap == 0


def test_forget_picture_shows_new_content(screen):
    from brick_ui.painter import forget_picture

    buf = pygame.Surface((20, 20))
    buf.fill((200, 0, 0))
    p = Painter(screen)
    p.picture(buf, pygame.Rect(0, 0, 20, 20))
    buf.fill((0, 200, 0))
    forget_picture(buf)
    p.picture(buf, pygame.Rect(0, 0, 20, 20))
    p.finish()
    assert screen.get_at((5, 5))[:3] == (0, 200, 0)


def test_a_box_over_the_screen_covers_pictures(screen):
    pic = pygame.Surface((20, 20))
    pic.fill((200, 40, 40))
    p = Painter(screen, looks.make("vfd"))
    p.fill()
    p.picture(pic, pygame.Rect(W // 2 - 10, H // 2 - 10, 20, 20))
    parts.menu(p, "Menu", [("One", "On")], 0)
    p.finish()
    assert screen.get_at((W // 2, H // 2))[:3] != (200, 40, 40)


def test_item_rows_keep_the_chosen_one_in_a_short_list(screen, monkeypatch):
    drawn = []
    real = parts.item_row
    monkeypatch.setattr(parts, "item_row", lambda p, item, y, on: drawn.append((item.name, on)) or real(p, item, y, on))
    its = gallery.items()[:3]
    p = Painter(screen)
    for sel in range(3):
        drawn.clear()
        parts.item_rows(p, its, sel, top=96, bottom=346)
        assert (its[sel].name, True) in drawn


def test_item_rows_count_the_whole_list_from_a_window(screen, monkeypatch):
    drawn, notes = [], []
    real = parts.item_row
    monkeypatch.setattr(parts, "item_row", lambda p, item, y, on: drawn.append((item.name, on)) or real(p, item, y, on))
    monkeypatch.setattr(parts, "more_note", lambda p, above, below, *a, **k: notes.append((above, below)))
    its = gallery.items()
    p = Painter(screen)
    whole = [its[i % len(its)] for i in range(1144)]
    fits = parts.item_rows(p, whole, 500)
    full_drawn, full_note = list(drawn), notes[-1]
    drawn.clear()
    first = 500 - fits
    parts.item_rows(p, whole[first:500 + fits], 500, first=first, total=1144)
    assert drawn == full_drawn  # the same rows as from the whole list
    assert notes[-1] == full_note and sum(full_note) == 1144 - len(full_drawn)


def test_item_cards_page_the_whole_list_from_a_window(screen, monkeypatch):
    drawn, pages = [], []
    real = parts.item_card
    monkeypatch.setattr(parts, "item_card",
                        lambda p, item, box, on: drawn.append((item.name, on)) or real(p, item, box, on))
    its = gallery.items()
    p = Painter(screen)
    real_text = p.text

    def text(x, y, words, *a, **k):
        if " of " in words:
            pages.append(words)
        return real_text(x, y, words, *a, **k)

    monkeypatch.setattr(p, "text", text)
    whole = [its[i % len(its)] for i in range(1144)]
    parts.item_cards(p, whole[500:504], 501, cols=2, rows=2, first=500, total=1144)
    assert len(drawn) == 4 and drawn[1][1] and pages[-1] == "126 of 286"


@pytest.mark.parametrize("look", ["plain", "dotmatrix"])
def test_item_card_lines_never_touch(screen, monkeypatch, look):
    """Name, maker, chips, what it does, count and link: each line a dot clear of the next (FM-1's Discover cards
    ran together on the dot grid, whose letters are taller than the plain steps)."""
    p = Painter(screen, looks.make(look))
    boxes, real_text = [], p.text

    def text(x, y, words, font=None, *a, **k):
        w = real_text(x, y, words, font, *a, **k)
        boxes.append(pygame.Rect(x, y, max(1, w), p.letters(font).get_height()))
        return w

    monkeypatch.setattr(p, "text", text)
    item = parts.Item("Sloop", version="2.1", by="isodb9", chips=[Chip("new version", AMBER, True)],
                      what="A live groovebox: tracks, layers, a step sequencer, song mode, punch-in effects and more "
                           "than fits on a card.", link="github.com/isodb9/sloop", count="18,333", trend="+12")
    parts.item_card(p, item, pygame.Rect(LEFT, 96, 440, 560), True)
    gap = max(1, p.look.snap)
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a.left < b.right and b.left < a.right:  # one above the other
                assert a.bottom + gap <= b.top or b.bottom + gap <= a.top, (a, b)


def test_grid_move():
    m = parts.grid_move
    assert [m(0, 18, 6, b) for b in ("left", "right", "up", "down", "a")] == [0, 1, 0, 6, 0]
    assert m(5, 18, 6, "right") == 6 and m(6, 18, 6, "left") == 5  # on round the end of a row
    assert m(17, 18, 6, "right") == 17 and m(14, 18, 6, "down") == 14  # no further than the last tile
    assert m(9, 14, 6, "down") == 13  # the last row is short: down goes to its last tile
    assert m(13, 14, 6, "down") == 13 and m(12, 14, 6, "up") == 6
    assert m(30, 18, 6, "left") == 16 and m(0, 0, 6, "down") == 0


@pytest.mark.parametrize("look", looks.READY)
def test_picture_grid_pages_and_names_fit(screen, monkeypatch, look):
    """Tape Deck's tape picker: 18 tiles, 8 a page. Names fit their tile, pictures sit above them, and the page
    count shows only with more than one page."""
    p = Painter(screen, looks.make(look))
    shell = pygame.Surface((300, 190))
    shell.fill((180, 120, 40))
    pics = [parts.Pic("Random", picture="refresh"), parts.Pic("Original", picture="reels")]
    pics += [parts.Pic("Shell number %d with a long name" % i, image=shell) for i in range(16)]
    texts, real_text = [], p.text

    def text(x, y, words, font=None, *a, **k):
        w = real_text(x, y, words, font, *a, **k)
        texts.append((words, pygame.Rect(x - (w // 2 if k.get("centre") else 0), y, w,
                                         p.letters(font).get_height())))
        return w

    monkeypatch.setattr(p, "text", text)
    parts.picture_grid(p, pics, 9, cols=4, rows=2)
    names = texts[:-1]
    assert len(names) == 8 * 2 and texts[-1][0] == "2 of 3"  # long names on two lines
    cw = (RIGHT - LEFT - 16 * 3) // 4
    for words, box in names:
        assert box.w <= cw and LEFT <= box.left and box.right <= RIGHT
    assert all(box.bottom <= style.BOTTOM - 30 for _w, box in names)  # clear of the page count
    texts.clear()
    parts.picture_grid(p, pics[:6], 2, cols=6, rows=3)
    assert len(texts) == 2 + 4 * 2 and not any(" of " in w for w, _b in texts)
    parts.picture_grid(p, [], 0)


@pytest.mark.parametrize("look", looks.READY)
def test_picture_grid_names_whole_on_two_lines(screen, monkeypatch, look):
    """Tape Deck at 5 x 4: a name too wide for one line goes on two, broken at spaces, never cut while its words
    fit; every tile keeps the same room, so the pictures stay one size. Only a word too wide gets "..."."""
    p = Painter(screen, looks.make(look))
    labels = ["Random", "Original", "Smoked label", "Tinted oval", "Metal window", "Clear", "White", "Red"]
    pics = [parts.Pic(label, picture="reels") for label in labels] + [parts.Pic("Overwhelmingly")]
    texts, pictures, real_text = [], [], p.text
    real_pictogram = parts.pictogram

    def text(x, y, words, font=None, *a, **k):
        w = real_text(x, y, words, font, *a, **k)
        texts.append((words, pygame.Rect(x - w // 2, y, w, p.letters(font).get_height())))
        return w

    monkeypatch.setattr(p, "text", text)
    monkeypatch.setattr(parts, "pictogram", lambda p_, name, cx, cy, size, *a, **k: (
        pictures.append((cy, size)), real_pictogram(p_, name, cx, cy, size, *a, **k)))
    parts.picture_grid(p, pics, 0, cols=5, rows=4)
    words = [w for w, _b in texts]
    for label in labels:
        assert label in words or any(a + " " + b == label for a, b in zip(words, words[1:])), (label, words)
    assert not any(w.endswith("...") for w in words[:-1]) and words[-1].endswith("...")
    assert len({size for _cy, size in pictures}) == 1  # every picture one size
    for i, (_w, a) in enumerate(texts):
        for _w2, b in texts[i + 1:]:
            if a.left < b.right and b.left < a.right:
                assert a.bottom + max(1, p.look.snap) <= b.top or b.bottom <= a.top, (a, b)
    pictures.clear()
    parts.picture_grid(p, pics + [parts.Pic("Shell", image=pygame.Surface((30, 20)))], 1, cols=5, rows=6)
    assert all(size > 0 for _cy, size in pictures)  # tiles too short for a picture draw only their names


def test_vfd_set_colour_keeps_the_glass_when_the_colour_is_the_same():
    look = looks.make("vfd")
    look.prepare((W, H))
    glass = look.glass
    look.set_colour(look.preset.name)
    assert look.glass is glass
    other = [n for n in look.colours() if n != look.preset.name][0]
    look.set_colour(other)
    assert look.glass is not glass


@pytest.mark.parametrize("name", ["plain", "vfd", "dotmatrix"])
def test_footer_never_cuts_a_hint(name):
    """A row of hints too long for the screen keeps each hint whole: a tighter gap first, then drop from the end."""
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name))
    hints = [("a", "Pause"), ("l", "Back"), ("r", "Next"), ("b", "Tapes"), ("y", "Search"), ("x", "Speakers"),
             ("start", "Options"), ("", "Like")]
    p.footer(hints)
    band = s.subsurface((0, FOOT_RULE + 4, W, H - FOOT_RULE - 4))
    bg = band.get_at((W - 1, 10))
    drawn_to = max(x for x in range(W) for y in range(0, band.get_height(), 2) if band.get_at((x, y)) != bg)
    assert drawn_to <= RIGHT


@pytest.mark.parametrize("name", ["plain", "dotmatrix"])
def test_row_placeholder_lines_do_not_overlap(name):
    s = pygame.Surface((W, H))
    p = Painter(s, looks.make(name))
    seen = []
    p.text = lambda x, y, text, font=None, *a, **k: seen.append((y, p.letters(font).get_height())) or 0
    parts.thumb(p, parts.Item(name="SAMPLE SYNTH"), pygame.Rect(40, 100, parts.THUMB_W, parts.THUMB_H))
    for (y0, h0), (y1, _h1) in zip(seen, seen[1:]):
        assert y1 >= y0 + h0 + 4  # a gap between the lines, not just touching


@pytest.mark.parametrize("look", ["plain", "vfd", "dotmatrix"])
def test_keyboard_long_input_fits_the_screen(look):
    """A long input shows "..." and its end, cursor included, inside the screen in every look (dot letters are
    wider)."""
    from brick_ui.keyboard import draw_keyboard

    p = Painter(pygame.Surface((W, H)), looks.make(look))
    p.fill()
    p.trace = []
    draw_keyboard(p, KeyboardState("x" * 40, max_text=60))
    (rect, text), = [(r, t) for kind, r, *rest in p.trace if kind == "text" for t in rest if t.endswith("x_")]
    assert text.startswith("...") and text.endswith("x_") and rect.right <= RIGHT, (text, rect)


@pytest.mark.parametrize("count, bottom", [(8, 636), (6, 550)])
@pytest.mark.parametrize("look", ["plain", "dotmatrix"])
def test_settings_rows_end_above_bottom(screen, look, count, bottom):
    """An app with something under its settings rows (Tape Deck's mini bar at 644) passes bottom=; in dot-matrix
    the rows then close up, or show only the chosen row's help, and nothing is drawn past it (6 rows at 550: the
    rows fit only closer than the usual spacing)."""
    rows = [("Row %d" % i, "On", "What row %d does." % i) for i in range(count)]
    for cursor in (0, count - 1):
        p = Painter(screen, looks.make(look))
        p.trace = []
        parts.settings(p, rows, cursor, bottom=bottom)
        texts = [r for kind, r, *_ in p.trace if kind == "text"]
        assert len(texts) >= 2 * count and max(r.bottom for r in texts) <= bottom
