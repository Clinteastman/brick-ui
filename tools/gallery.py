"""Draws every part in every look, COLOUR and DIMMER step to PNGs, and checks they stay readable.

    python tools/gallery.py [out_dir]          default: gallery/

Writes:
- <look>/<scene>.png: every scene, full size, in the agreed COLOUR at the top DIMMER step.
- <look>/dimmer-<n>.png: a contact sheet of every scene at DIMMER step n (half size).
- <look>/colours.png: the home screen in every COLOUR (rows) at every DIMMER step (columns).
- contrast.md: the contrast of text, dim text and accent against the background for every look x COLOUR x
  DIMMER, with any below the bar marked LOW. main() returns the LOW ones too; the tests fail on any.
Runs headless (SDL_VIDEODRIVER=dummy).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

if __name__ == "__main__":  # run as a script: no window (imported, e.g. by bench.py, it leaves the driver alone)
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame  # noqa: E402

from brick_ui import (Hold, KeyboardState, Painter, dots, draw_keyboard, glass, looks, parts,  # noqa: E402
                      pictures, settings)
from brick_ui.parts import Chip, Item, Row, Tile  # noqa: E402
from brick_ui.style import (AMBER, BLUE, BOTTOM, DIM, GREEN, H, INK, LEFT, RED, RIGHT, TOP, W,  # noqa: E402
                            item_colour)

T = 1.3  # the moment the moving pictures are caught at

TILES = [
    Tile("Discover", "lens", BLUE, "Find firmware for your FM-1 from The Firmware Hub.", "201", "firmwares"),
    Tile("Saved", "box", GREEN, "Firmware you have downloaded, ready to install.", "9", "saved"),
    Tile("My FM-1", "synth", INK, "What is on your FM-1 now.", "Connected"),
    Tile("Back up", "reels", AMBER, "Copy your FM-1's firmware to the Brick.", ""),
    Tile("Backups", "shelf", AMBER, "Copies you have made, to put back.", "3", "backups"),
    Tile("Refresh", "refresh", BLUE, "Get the newest list.", "Today"),
    Tile("Storage", "card", RED, "How full the Brick's card is.", "62", "percent full", data=0.62),
    Tile("History", "gauge", GREEN, "What was installed and when.", "14", "installs"),
    Tile("Quit", "power", RED, "Back to KNULLI.", ""),
]


def sample_picture(colour) -> pygame.Surface:
    """A stand-in picture: bands of the colour, as a firmware's own picture would be."""
    s = pygame.Surface((272, 176))
    for y in range(176):
        k = 0.25 + 0.75 * y / 176
        s.fill(tuple(round(c * k) for c in colour), (0, y, 272, 1))
    pygame.draw.circle(s, (242, 242, 242), (200, 60), 30, 4)
    pygame.draw.line(s, (242, 242, 242), (20, 150), (150, 40), 4)
    return s


def items() -> list[Item]:
    return [
        Item("Mellow Pad", item_colour("#3a8f6e"), "v2.1", "audiomaker",
             [Chip("new", GREEN, True), Chip("on 1.4", GREEN), Chip("pads", DIM)],
             "Soft pads and slow strings, tuned for the FM-1's four knobs.", "github.com/audiomaker/mellow",
             "18,333", trend="+2,425 this week", picture=sample_picture((58, 143, 110)), starred=True),
        Item("Bass Station", item_colour(None, "bass"), "v1.0", "lowend",
             [Chip("beta", AMBER, True), Chip("bass", DIM)], "Big mono bass.", "github.com/lowend/bass",
             "2,104"),
        Item("Old Chip Pack", item_colour("#202020", "old"), "v0.9", "retro",
             [Chip("link only", RED, True), Chip("chip", DIM)], "Needs the older FM-1.", "", "512", faded=True),
        Item("Drum Kit", item_colour(None, "drums"), "v3", "kits", [Chip("saved", INK, True)], "Drums.", "", "77"),
    ]


def scene_home(p: Painter) -> None:
    p.header("FM-1 Manager", right="v0.4.0")
    parts.home(p, TILES, 3, T)
    p.footer([("a", "Open"), ("start", "Settings"), ("", "Start + Select quits")])


def scene_list(p: Painter) -> None:
    p.header("Saved", right="9 firmwares")
    rows = [Row("Mellow Pad", "v2.1 by audiomaker, saved today", "Now"), Row("Bass Station", "v1.0", "Play"),
            Row("Drum Kit", "", "Open"), Row("Lead Synth"), Row("Ambient Wash"), Row("Organ"), Row("Strings"),
            Row("Chip Tunes"), Row("Vocoder"), Row("Arp Machine"), Row("FM Bells"), Row("Noise")]
    parts.list_rows(p, rows, 2)
    p.footer([("a", "Install"), ("b", "Back"), ("logo", "Menu")])


def scene_settings(p: Painter) -> None:
    p.header("Options")
    parts.settings(p, [("Look", "VFD", "How the screen is drawn."), ("Dimmer", "4", "How bright the light is."),
                       ("Sleep", "Never", "When the screen goes dark."), ("Sounds", "Off", "Clicks when you move."),
                       ("Speaker", "UGREEN", "Where the sound goes.")], 1)
    p.footer([("a", "Change"), ("b", "Back")])


def scene_menu(p: Painter) -> None:
    scene_list(p)
    parts.menu(p, "Settings", [("Look", "VFD"), ("Dimmer", "4 of 4"), ("Sounds", "off")], 1)


def scene_question(p: Painter) -> None:
    scene_list(p)
    parts.question(p, "Delete Mellow Pad from the Brick? You can download it again later.")


def scene_toast(p: Painter) -> None:
    scene_list(p)
    parts.toast(p, "Saved Mellow Pad.")


def scene_items(p: Painter) -> None:
    p.header("Discover", right="201 firmwares")
    parts.item_rows(p, items(), 0)
    p.footer([("a", "Open"), ("x", "Cards"), ("b", "Back")])


def scene_cards(p: Painter) -> None:
    p.header("Discover", right="201 firmwares")
    parts.item_cards(p, items(), 0)
    p.footer([("a", "Open"), ("x", "List"), ("b", "Back")])


def scene_keyboard(p: Painter) -> None:
    p.header("Search")
    kb = KeyboardState("mellow")
    kb.row, kb.col = 2, 3
    draw_keyboard(p, kb, ["Mellow Pad by audiomaker", "Mellow Keys by keys", "2 more"])
    p.footer(kb.hints())


def scene_confirm(p: Painter) -> None:
    p.header("Install Mellow Pad", step=2)
    parts.sections(p, [("This writes Mellow Pad v2.1 to your FM-1.", INK),
                       ("Firmware\tMellow Pad v2.1\nFrom\tgithub.com/audiomaker/mellow", INK),
                       ("Keep the cable in until it is done.", AMBER)], LEFT, TOP + 4, RIGHT - LEFT, BOTTOM - 140)
    hold = Hold()
    hold.press("a", 0.0)
    parts.hold_bar(p, hold.held(1.1), "install")
    p.footer([("hold:a", "Install"), ("b", "Cancel")])


def scene_work(p: Painter) -> None:
    p.header("Installing", step=2)
    states = [2] * 150 + [3] * 30 + [1] * 20 + [5] * 2 + [0] * 54
    parts.work(p, "Writing Mellow Pad to the FM-1", 182, 256, "Keep the FM-1 on and the cable in.",
               "182 of 256 sectors", RIGHT - LEFT - 460)
    parts.cell_map(p, states)


def scene_pictures(p: Painter) -> None:
    p.header("Line pictures", right="on, then off")
    names = list(pictures.PICTURES)
    colours = [BLUE, GREEN, INK, AMBER, AMBER, BLUE, RED, GREEN, RED]
    for n, name in enumerate(names):
        c = colours[n % len(colours)]
        x = LEFT + 50 + n * 104
        pictures.pictogram(p, name, x, TOP + 90, 88, c, 0.62, True, T)
        pictures.pictogram(p, name, x, TOP + 220, 88, c, 0.62, False, T)
        # on a dot grid the letters are wider than the gap between pictures: every other name a line lower
        down = parts.line_step(p, p.small, 0) if p.look.snap > 1 and n % 2 else 0
        p.text(x, TOP + 290 + down, name, p.small, DIM, centre=True)
    p.rule(TOP + 320 + (parts.line_step(p, p.small, 0) if p.look.snap > 1 else 0))
    pictures.dial(p, 110, 560, 50, 70)
    pictures.reel(p, 260, 560, 40, 35)
    pictures.tick_gauge(p, 400, 570, 60, 0.6, GREEN)
    pictures.line_number(p, 520, 500, "1984", 84, BLUE)
    pictures.seven_segments(p, RIGHT, 500, "42", 84, AMBER, right=True)
    grid = p.look.snap > 1  # wider letters: the short names, or the two would run into each other
    p.text(520, 600, "thin-line" if grid else "thin-line number", p.small, DIM)
    p.text(RIGHT, 600, "7-segment" if grid else "7-segment counter", p.small, DIM, right=True)
    parts.draw_chips(p, LEFT, 640, RIGHT, [Chip("new", GREEN, True), Chip("new version", BLUE, True),
                                           Chip("link only", RED, True), Chip("beta", AMBER, True),
                                           Chip("saved", INK, True), Chip("on 1.4", GREEN), Chip("pads", DIM)])


def scene_display(p: Painter) -> None:
    """The shared display settings rows (settings.rows), showing this look's own choice."""
    p.header("Display")
    s = settings.Settings("gallery", Path(os.devnull))
    s.data = {"look": p.look.name, "dimmer": p.look.dimmer, "colour": {p.look.name: p.look.preset.name}}
    parts.settings(p, settings.rows(s), 1)
    p.footer([("dpad", "Change"), ("b", "Back")])


def scene_dots(p: Painter) -> None:
    """A cassette drawn in dots inside a normal screen, a picture as dots, and a colour picture on top."""
    p.header("Now playing", right="Side A")
    body = pygame.Rect(LEFT + 10, TOP + 10, 600, 380)
    dots.fill(p, body.inflate(-16, -16), inside=lambda x, y: all(abs(x - cx) > 60 or abs(y - 260) > 60
                                                                   for cx in (body.x + 170, body.x + 430)))
    dots.round_rect(p, body, 30)
    for cx in (body.x + 170, body.x + 430):
        dots.ring(p, cx, body.y + 190, 56)
        dots.ring(p, cx, body.y + 190, 14, DIM, 7)
    dots.block(p, body.right - 110, body.y + 40, ["01100110", "11111111", "11111111", "01111110", "00111100",
                                                    "00011000"])
    p.text(body.x + 40, body.y + 300, "Song number 2", p.big, INK)
    face = sample_picture(GREEN)
    dots.picture(p, face, (700, TOP + 10, 280, 180))
    dots.picture(p, face, (700, TOP + 210, 280, 180), bits=1)
    p.picture(sample_picture(RED), pygame.Rect(700, TOP + 410, 120, 120))
    p.text(840, TOP + 450, "colour picture", p.small, DIM)
    p.text(840, TOP + 476, "on top", p.small, DIM)
    p.footer([("a", "Pause"), ("b", "Back")])


def scene_readouts(p: Painter) -> None:
    """Big numbers of 1 to 5 digits at three heights (a 7-segment counter in VFD), and text at sizes 2, 3, 4, 5
    and 8 (on whole dots in dot-matrix)."""
    p.header("Readouts")
    y = TOP + 4
    for height in (40, 64, 96):
        x = LEFT
        for n, number in enumerate(("7", "42", "142", "1142", "11420")):
            if height == 96 and n < 2:
                continue
            x += pictures.big_number_width(p, number, height)
            pictures.big_number(p, x, y, number, height, BLUE if n % 2 else INK, right=True)
            x += 36
        y += height + 12
    y += 6
    for size in (2, 3, 4, 5, 8):
        p.text(LEFT, y, "Size %d 1:30 2:31 Song" % size, size, INK)
        y += p.letters(size).get_height() + 8
    p.footer([("a", "Open"), ("b", "Back")])


_GLASS: dict = {}


def glass_behind(size) -> pygame.Surface:
    """What the glass is in front of: a grid of lines over a picture."""
    s = pygame.Surface(size)
    s.fill((18, 22, 30))
    s.blit(pygame.transform.smoothscale(sample_picture(GREEN), (size[0] - 40, size[1] - 60)), (20, 30))
    for x in range(0, size[0], 20):
        s.fill((90, 110, 140), (x, 0, 2, size[1]))
    for y in range(0, size[1], 20):
        s.fill((90, 110, 140), (0, y, size[0], 2))
    return s


def glass_bakes() -> list:
    """Two glasses, baked once: smoked cover glass with a bevel, and a clear lens (a dome) that magnifies."""
    if not _GLASS:
        size = (440, 300)
        cover = glass.Glass(glass.slab(size, edge=26, radius=28, top=230), bend=6, ghost=0.15, blur=3, fresnel=0.4,
                            shine=0.5, tint=(150, 140, 130), tint_amount=0.5, haze=0.2, haze_colour=(40, 36, 32),
                            soften=2)
        lens = glass.Glass(glass.dome(size), bend=36, ghost=0.1, blur=2, fresnel=0.5, shine=0.6,
                           tint=(225, 235, 245), tint_amount=0.2, soften=6)
        _GLASS["bakes"] = [g.bake(glass_behind(size)) for g in (cover, lens)]
        for b in _GLASS["bakes"]:
            b.finish()
    return _GLASS["bakes"]


def scene_glass(p: Painter) -> None:
    """Glass on top of the look: what is behind bent by smoked cover glass, and by a clear lens."""
    p.header("Glass", right="bent, baked once")
    for n, b in enumerate(glass_bakes()):
        x = LEFT + 10 + n * 470
        p.glass(b, (x, TOP + 30))
        p.text(x, TOP + 350, ("Smoked cover glass", "A clear lens")[n], p.small, DIM)
    p.footer([("a", "Open"), ("b", "Back")])


SCENES = {"home": scene_home, "list": scene_list, "settings": scene_settings, "display": scene_display,
          "menu": scene_menu, "question": scene_question, "toast": scene_toast, "items": scene_items,
          "cards": scene_cards, "keyboard": scene_keyboard, "confirm": scene_confirm, "work": scene_work,
          "pictures": scene_pictures, "dots": scene_dots, "readouts": scene_readouts,
          "glass": scene_glass}
SHEET_COLS = 4


def render(scene, look: looks.Look) -> pygame.Surface:
    s = pygame.Surface((W, H))
    p = Painter(s, look)
    p.fill()
    scene(p)
    p.finish()
    return s


def sheet(shots, cols: int, scale: float) -> pygame.Surface:
    """Pictures in a grid, shrunk by scale, 8 px apart on dark grey."""
    w, h = int(W * scale), int(H * scale)
    rows = (len(shots) + cols - 1) // cols
    out = pygame.Surface((cols * (w + 8) + 8, rows * (h + 8) + 8))
    out.fill((40, 40, 40))
    for i, shot in enumerate(shots):
        out.blit(pygame.transform.smoothscale(shot, (w, h)), (8 + i % cols * (w + 8), 8 + i // cols * (h + 8)))
    return out


def contrast_report() -> tuple[str, list]:
    """A markdown table of every look x COLOUR x DIMMER, and the LOW ones."""
    lines = ["# Contrast against the background", "",
             "Every look, COLOUR and DIMMER step. The bar is %.1f:1 (looks.READABLE). LOW marks any below it." %
             looks.READABLE, "Made by tools/gallery.py.", "",
             "| Look | Colour | Dimmer | Text | Dim text | Accent |", "|---|---|---|---|---|---|"]
    low = []
    for name, colour, step in looks.combinations():
        cells = []
        for role, ratio, need in looks.make(name, step, colour).readability():
            cells.append("%.1f%s" % (ratio, " LOW" if ratio < need else ""))
            if ratio < need:
                low.append((name, colour, step, role, round(ratio, 2)))
        lines.append("| %s | %s | %d | %s |" % (name, colour, step, " | ".join(cells)))
    lines += ["", "LOW: %d" % len(low), ""]
    return "\n".join(lines), low


def main(out: Path) -> tuple[list[Path], list]:
    pygame.display.init()
    pygame.display.set_mode((W, H))
    pygame.font.init()
    out.mkdir(parents=True, exist_ok=True)
    written = []

    def save(surf, path):
        pygame.image.save(surf, str(path))
        written.append(path)

    for name in looks.READY:
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        for step in looks.DIMMER_STEPS:
            shots = []
            for scene_name, scene in SCENES.items():
                shot = render(scene, looks.make(name, step))
                if step == looks.DIMMER_TOP:
                    save(shot, folder / (scene_name + ".png"))
                shots.append(shot)
            save(sheet(shots, SHEET_COLS, 0.5), folder / ("dimmer-%d.png" % step))
        colours = [render(scene_home, looks.make(name, step, colour))
                   for colour in looks.LOOKS[name].colours() for step in looks.DIMMER_STEPS]
        save(sheet(colours, len(looks.DIMMER_STEPS), 0.25), folder / "colours.png")
    report, low = contrast_report()
    (out / "contrast.md").write_text(report, encoding="utf-8", newline="\n")
    written.append(out / "contrast.md")
    return written, low


if __name__ == "__main__":
    done, low = main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "gallery")
    print("wrote %d files; LOW contrast: %d" % (len(done), len(low)))
    for row in low:
        print("  LOW", *row)
    sys.exit(1 if low else 0)
