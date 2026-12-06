"""How much each look costs: time per frame, and power on the Brick's battery.

    python3 tools/bench.py [--frames 90] [--window | --headless] [--save]
    python3 tools/bench.py --power [--seconds 20] [--headless] [--save]

Time: for each look and DIMMER step, typical screens drawn frame after frame:
- list: a still list (the same frame drawn again; what a redraw on a button press costs),
- home: the home screen with its moving pictures,
- playing: a tape drawn in dots, reels turning, a time counting (the whole frame drawn each time),
- tape: Tape Deck's playing screen as it draws it: the still screen once, then only two 128 px reel windows, the
  counter and a readout, passed as changed= (only those are redone),
- tape-colour: the same with true-colour reel windows on top, redrawn in place (screen.changed() on the GPU path).
Gives the median and the 95th percentile (p95) of the whole frame and of the look's finish, in ms.

Power (--power, on the Brick): for each look at the top step, three ways an app runs, each for --seconds:
- idle: nothing changes; the Pacer draws nothing and sleeps,
- scrolling: a button press every 0.11 s (a held d-pad), each one redrawn,
- animating: the home screen moving at 30 frames a second.
Samples the battery (/sys/class/power_supply: power, or current x voltage), the CPU load (/proc/stat) and clock
(cpufreq) twice a second. Only meaningful on battery (unplugged); the status is printed.

Capped (--capped, the battery figure): each look and screen run for --seconds as an app runs them, with the Pacer
at the frame cap (--fps, default the library's FRAME_RATE or 30): list scrolled by a press every 0.11 s, home and
playing moving. Gives ms of work a frame (draw + show, median and p95), this process's CPU % (its CPU time over
the wall time: what the battery pays for), the frames a second reached, and the spacing between frames (median and
p95, in ms; even spacing is what stops judder).

On the Brick the real screen is used (full screen, as a Port does) unless --headless, which draws into a plain
surface with no display at all (the Brick's SDL has no dummy driver), so it runs while an app has the screen;
flip is then 0. --save writes the results as markdown to bench/<host>-<what>-<date>.md.
"""

from __future__ import annotations

import argparse
import math
import os
import socket
import statistics
import sys
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pygame  # noqa: E402

from brick_ui import Painter, dots, looks, ontop, parts, pictures  # noqa: E402
from brick_ui.pacer import Pacer  # noqa: E402
from brick_ui.parts import Row  # noqa: E402
from brick_ui.style import AMBER, BG, DIM, INK, LEFT, TOP, H, W  # noqa: E402
from gallery import TILES  # noqa: E402

ROWS = [Row("Mellow Pad", "v2.1 by audiomaker", "Now"), Row("Bass Station", "v1.0", "Play"), Row("Drum Kit"),
        Row("Lead Synth"), Row("Ambient Wash"), Row("Organ"), Row("Strings"), Row("Chip Tunes"), Row("Vocoder"),
        Row("Arp Machine"), Row("FM Bells"), Row("Noise")]


def screen_list(p: Painter, n: int, sel: int = 2) -> None:
    p.header("Saved", right="12 firmwares")
    parts.list_rows(p, ROWS, sel % len(ROWS))
    p.footer([("a", "Install"), ("b", "Back")])


def screen_home(p: Painter, n: int) -> None:
    p.header("FM-1 Manager", right="bench")
    parts.home(p, TILES, n // 30 % len(TILES), n / 30)
    p.footer([("a", "Open"), ("b", "Back")])


_CASSETTE: dict = {}


def screen_playing(p: Painter, n: int) -> None:
    """The tape deck's playing screen, as an app would draw it: the still dots kept as a layer, the reels moving."""
    p.header("Now playing", right="Side A")
    key = (p.look.name, p.look.dimmer)
    if key not in _CASSETTE:
        _CASSETTE.clear()
        _CASSETTE[key] = dots.layer((620, 400), p.look, lambda q: (
            dots.fill(q, (16, 16, 588, 368)), dots.round_rect(q, (4, 4, 610, 390), 30)))
    p.s.blit(_CASSETTE[key], (LEFT, TOP))
    for cx in (LEFT + 180, LEFT + 440):
        pictures.reel(p, cx, TOP + 200, 56, n * 6)
    p.text(LEFT + 40, TOP + 320, "Song number 2", p.big, INK)
    s = n // 30
    p.text(LEFT + 700, TOP + 40, "%d:%02d" % (s // 60, s % 60), p.big, AMBER)
    p.text(LEFT + 700, TOP + 90, "Motorway Choir", p.small, DIM)
    p.footer([("a", "Pause"), ("b", "Back")])


TAPE_WINDOWS = (pygame.Rect(LEFT + 116, TOP + 136, 128, 128), pygame.Rect(LEFT + 376, TOP + 136, 128, 128))
COUNTER, READOUT = pygame.Rect(LEFT + 680, TOP + 30, 220, 56), pygame.Rect(LEFT + 680, TOP + 130, 220, 32)
SHOWN = None  # the Screen frames are shown on, when there is one (for screen.changed())
_WINDOWS: dict = {}


def screen_tape(p: Painter, n: int, colour: bool = False):
    """Tape Deck's playing screen as it draws it: a still screen drawn once, then each frame only two 128 px reel
    windows, the counter and a readout, passed as changed. colour: the windows are true-colour pictures on top,
    redrawn in place (on the GPU path their textures are updated with screen.changed(), not made again).
    Returns the changed rects, or None for the first frame (all of it)."""
    if n == 0:
        screen_playing(p, 0)
        for win in TAPE_WINDOWS:
            p.rect(BG, win)
    changed = [COUNTER, READOUT]
    for i, win in enumerate(TAPE_WINDOWS):
        if colour:
            surf = _WINDOWS.get(i)
            if surf is None:
                surf = _WINDOWS[i] = pygame.Surface(win.size)
            surf.fill((14, 14, 15))
            for k in range(3):
                a = math.radians(n * 6 * (1 if i else -1) + k * 120)
                pygame.draw.line(surf, (230, 200, 160), (64, 64), (64 + 56 * math.cos(a), 64 + 56 * math.sin(a)), 9)
            pygame.draw.circle(surf, (200, 60, 40), (64, 64), 18)
            if SHOWN is not None:
                SHOWN.changed(surf)
            p.over.append(ontop.Picture(surf, win))
        else:
            p.rect(BG, win)
            pictures.reel(p, win.centerx, win.centery, 56, n * 6 * (1 if i else -1))
            changed.append(win)
    p.rect(BG, COUNTER)
    p.text(COUNTER.x, COUNTER.y, "%04d" % (n % 10000), p.big, INK)
    p.rect(BG, READOUT)
    s = n // 30
    p.text(READOUT.x, READOUT.y, "%d:%02d left" % (s // 60, s % 60), p.small, DIM)
    return None if n == 0 else changed


def screen_tape_colour(p: Painter, n: int):
    return screen_tape(p, n, colour=True)


PARTIAL = (screen_tape, screen_tape_colour)  # screens that pass changed=: their Painter is made with partial=True


def draw_partial(screen_name: str) -> bool:
    return SCREENS[screen_name] in PARTIAL


SCREENS = {"list": screen_list, "home": screen_home, "playing": screen_playing, "tape": screen_tape,
           "tape-colour": screen_tape_colour}


def p95(values) -> float:
    v = sorted(values)
    return v[min(len(v) - 1, math.ceil(0.95 * len(v)) - 1)]


def time_frames(screen, name: str, dimmer: int, draw, frames: int, flip: bool) -> dict:
    """screen: a Surface (software or headless) or a brick_ui.screen.Screen (either path, shown for real).
    Whole: wall time a frame (with vsync on the GPU path, at least the refresh). cpu: this process's CPU time a
    frame, the part that costs battery."""
    shown = None if isinstance(screen, pygame.Surface) else screen
    surface = screen if shown is None else shown.surface
    look = looks.make(name, dimmer)
    p = Painter(surface, look, partial=draw in PARTIAL)
    t0 = time.perf_counter()
    look.prepare(surface.get_size())
    made = time.perf_counter() - t0
    whole, finish, cpu = [], [], []
    global SHOWN
    SHOWN = shown
    for n in range(frames + 3):
        t0, c0 = time.perf_counter(), time.process_time()
        changed = draw(p, n)
        t1 = time.perf_counter()
        if shown is not None:
            shown.show(p, changed)
        else:
            p.finish(changed)
            if flip:
                pygame.display.flip()
        t2 = time.perf_counter()
        if n >= 3:  # the first frames make caches
            whole.append((t2 - t0) * 1000)
            finish.append((t2 - t1) * 1000)
            cpu.append((time.process_time() - c0) * 1000)
        if shown is not None or flip:
            pygame.event.pump()
    med = statistics.median(whole)
    return {"median": med, "p95": p95(whole), "finish": statistics.median(finish), "finish_p95": p95(finish),
            "fps": 1000 / med, "made": made * 1000, "cpu": statistics.mean(cpu)}


# ---------------------------------------------------------------------- power ---
def supplies() -> list[Path]:
    root = Path("/sys/class/power_supply")
    return [d for d in sorted(root.glob("*")) if (d / "type").is_file() and
            (d / "type").read_text().strip() == "Battery"] if root.is_dir() else []


def _num(path: Path):
    try:
        return float(path.read_text().strip())
    except (OSError, ValueError):
        return None


def battery() -> dict:
    """Power drawn now in mW (power_now, or current_now x voltage_now; the kernel gives uW, uA and uV), and
    status."""
    for d in supplies():
        power = _num(d / "power_now")
        if power is None:
            cur, volt = _num(d / "current_now"), _num(d / "voltage_now")
            power = abs(cur) * volt / 1e6 if cur is not None and volt is not None else None
        status = (d / "status").read_text().strip() if (d / "status").is_file() else "?"
        return {"mw": abs(power) / 1000 if power is not None else None, "status": status,
                "capacity": _num(d / "capacity")}
    return {"mw": None, "status": "no battery", "capacity": None}


def cpu_times() -> tuple[float, float]:
    try:
        f = Path("/proc/stat").read_text().split("\n")[0].split()[1:]
    except OSError:
        return 0.0, 0.0
    v = [float(x) for x in f]
    return sum(v), v[3] + (v[4] if len(v) > 4 else 0)  # total, idle + iowait


def cpu_mhz() -> float | None:
    got = [_num(p) for p in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")]
    got = [g for g in got if g]
    return sum(got) / len(got) / 1000 if got else None


def run_way(screen, look_name: str, way: str, seconds: float, flip: bool) -> dict:
    """Run one way (idle, scrolling, animating) for seconds with the Pacer, sampling twice a second."""
    look = looks.make(look_name)
    shown = None if isinstance(screen, pygame.Surface) else screen
    p = Painter(screen if shown is None else shown.surface, look)
    pacer = Pacer(look)
    moving = way == "animating"
    sel, next_press = 0, 0.0
    samples, last = [], time.monotonic()
    t_end = time.monotonic() + seconds
    c0 = cpu_times()
    while time.monotonic() < t_end:
        now = time.monotonic()
        if way == "scrolling" and now >= next_press:
            sel, next_press = sel + 1, now + 0.11
            pacer.wake()
        if pacer.due(moving):
            if moving:
                screen_home(p, pacer.drawn)
            else:
                screen_list(p, pacer.drawn, sel)
            if shown is not None:
                shown.show(p)
            else:
                p.finish()
                if flip:
                    pygame.display.flip()
        if now - last >= 0.5:
            last = now
            samples.append((battery()["mw"], cpu_mhz()))
        wait = pacer.timeout(moving)
        if way == "scrolling":
            wait = min(wait, max(0.0, next_press - time.monotonic()))
        if flip:
            pygame.event.pump()
        if wait > 0:
            time.sleep(wait)
    c1 = cpu_times()
    busy = 1 - (c1[1] - c0[1]) / (c1[0] - c0[0]) if c1[0] > c0[0] else None
    mws = [s[0] for s in samples if s[0] is not None]
    mhz = [s[1] for s in samples if s[1] is not None]
    return {"mw": statistics.mean(mws) if mws else None, "cpu": busy * 100 if busy is not None else None,
            "mhz": statistics.mean(mhz) if mhz else None, "frames": pacer.drawn / seconds}


# ---------------------------------------------------------------------- output ---
def save(kind: str, lines: list[str]) -> Path:
    out = ROOT / "bench" / ("%s-%s-%s.md" % (socket.gethostname(), kind, time.strftime("%Y-%m-%d")))
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def make_pacer(look, fps, shown):
    """A Pacer at fps; paced to the screen's refresh when this brick-ui can (Pacer(screen=...))."""
    try:
        return Pacer(look, fps=fps, screen=shown)
    except TypeError:  # an older brick-ui
        return Pacer(look, fps=fps)


def run_capped(screen, look_name: str, screen_name: str, seconds: float, fps: float, flip: bool) -> dict:
    """One look and screen as an app runs them, capped at fps, for seconds."""
    look = looks.make(look_name)
    shown = None if isinstance(screen, pygame.Surface) else screen
    global SHOWN
    SHOWN = shown
    p = Painter(screen if shown is None else shown.surface, look, partial=draw_partial(screen_name))
    pacer = make_pacer(look, fps, shown)
    moving = screen_name != "list"
    draw = SCREENS[screen_name]
    sel, next_press = 0, 0.0
    work, starts = [], []
    t0, c0 = time.perf_counter(), time.process_time()
    t_end = time.monotonic() + seconds
    while time.monotonic() < t_end:
        now = time.monotonic()
        if not moving and now >= next_press:
            sel, next_press = sel + 1, now + 0.11
            pacer.wake()
        if pacer.due(moving):
            a = time.perf_counter()
            if screen_name == "list":
                changed = draw(p, pacer.drawn, sel)
            else:
                changed = draw(p, pacer.drawn)
            if shown is not None:
                shown.show(p, changed)
            else:
                p.finish(changed)
                if flip:
                    pygame.display.flip()
            b = time.perf_counter()
            work.append((b - a) * 1000)
            starts.append(b)
        if flip:
            pygame.event.pump()
        wait = pacer.timeout(moving)
        if not moving:
            wait = min(wait, max(0.0, next_press - time.monotonic()))
        if wait > 0:
            time.sleep(wait)
    wall, cpu = time.perf_counter() - t0, time.process_time() - c0
    gaps = [(b - a) * 1000 for a, b in zip(starts[3:], starts[4:])] or [0.0]
    work = work[3:] or [0.0]
    return {"median": statistics.median(work), "p95": p95(work), "cpu": cpu / wall * 100, "fps": len(starts) / wall,
            "gap": statistics.median(gaps), "gap_p95": p95(gaps)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=90)
    ap.add_argument("--window", action="store_true")
    ap.add_argument("--headless", action="store_true", help="no display: draw into a surface")
    ap.add_argument("--power", action="store_true")
    ap.add_argument("--capped", action="store_true", help="each look and screen at the frame cap: ms, CPU %%")
    ap.add_argument("--fps", type=float, default=None, help="the cap for --capped (default FRAME_RATE or 30)")
    ap.add_argument("--seconds", type=float, default=20)
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--render", choices=("software", "gpu"), help="show through brick_ui.screen.Screen this way")
    opts = ap.parse_args(argv)
    pygame.font.init()
    if opts.render:
        from brick_ui.screen import Screen

        screen = Screen.open(mode=opts.render)
        driver = "%s via Screen (%s)" % (pygame.display.get_driver(), screen.mode)
        flip = True
    elif opts.headless:
        screen = pygame.Surface((W, H))
        driver = "none (headless)"
    else:
        pygame.display.init()
        flags = 0 if opts.window or os.environ.get("SDL_VIDEODRIVER") == "dummy" else pygame.FULLSCREEN
        screen = pygame.display.set_mode((W, H), flags)
        pygame.mouse.set_visible(False)
        driver = pygame.display.get_driver()
    if not opts.render:
        flip = not opts.headless
    head = "%s, display %s, SDL %s, pygame %s, %s" % (socket.gethostname(), driver, pygame.get_sdl_version(),
                                                       pygame.version.ver, time.strftime("%Y-%m-%d %H:%M"))
    what = "capped" if opts.capped else "power" if opts.power else "frames"
    lines = ["# brick-ui bench: %s" % {"capped": "at the frame cap", "power": "power", "frames": "frame times"}[what],
             "", head, ""]
    print(head, flush=True)
    if opts.capped:
        from brick_ui import style

        fps = opts.fps or getattr(style, "FRAME_RATE", 30)
        lines += ["At a cap of %g frames a second, %g s each. Work: ms a frame (draw + show), median and p95. CPU: this"
                  % (fps, opts.seconds), "process's CPU time over wall time. Spacing: ms between frames, median and p95.",
                  "", "| Look | Screen | Work | Work p95 | CPU % | Frames/s | Spacing | Spacing p95 |",
                  "|---|---|---|---|---|---|---|---|"]
        for name in looks.READY:
            for screen_name in SCREENS:
                r = run_capped(screen, name, screen_name, opts.seconds, fps, flip)
                row = "| %s | %s | %.1f | %.1f | %.0f | %.1f | %.1f | %.1f |" % (
                    name, screen_name, r["median"], r["p95"], r["cpu"], r["fps"], r["gap"], r["gap_p95"])
                lines.append(row)
                print(row, flush=True)
    elif opts.power:
        b = battery()
        lines += ["Battery: %s, %s%%." % (b["status"], b["capacity"]), "",
                  "| Look | Way | Power mW | CPU % | CPU MHz | Frames/s |", "|---|---|---|---|---|---|"]
        print(lines[-4], flush=True)
        for name in looks.READY:
            for way in ("idle", "scrolling", "animating"):
                r = run_way(screen, name, way, opts.seconds, flip)
                row = "| %s | %s | %s | %s | %s | %.1f |" % (name, way, *(
                    "%.0f" % r[k] if r[k] is not None else "-" for k in ("mw", "cpu", "mhz")), r["frames"])
                lines.append(row)
                print(row, flush=True)
    else:
        lines += ["Milliseconds per frame (draw + finish + show), median and p95; finish is everything after drawing",
                  "(the look and the flip or present). CPU is this process's CPU time a frame (mean).",
                  "", "| Look | Dimmer | Screen | Median | p95 | Finish | Finish p95 | CPU | fps (median) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for name in looks.READY:
            for step in sorted(looks.DIMMER_STEPS, reverse=True):
                for screen_name, draw in SCREENS.items():
                    r = time_frames(screen, name, step, draw, opts.frames, flip)
                    row = "| %s | %d | %s | %.1f | %.1f | %.1f | %.1f | %.1f | %.0f |" % (
                        name, step, screen_name, r["median"], r["p95"], r["finish"], r["finish_p95"], r["cpu"],
                        r["fps"])
                    lines.append(row)
                    print(row, flush=True)
    if opts.save:
        print("saved", save(what, lines))
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
