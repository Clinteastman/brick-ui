"""Every example runs headless for a few turns and quits cleanly, so the docs that point at them cannot go stale."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from brick_ui import looks

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = sorted((ROOT / "examples").glob("*.py"))


def test_the_examples_are_there():
    names = {path.stem for path in EXAMPLES}
    assert {"hello", "list_app", "settings_screen", "playing_screen", "custom_look", "glass_shell"} <= names


@pytest.mark.parametrize("look", ["plain", "vfd", "dotmatrix"])
@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: path.name)
def test_example_runs_headless_and_quits(path, look, tmp_path):
    shared = tmp_path / "settings.json"
    shared.write_text('{"look": "%s"}' % look)
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1",
               BRICK_UI_FRAMES="5", BRICK_UI_SETTINGS=str(shared))
    done = subprocess.run([sys.executable, str(path)], env=env, cwd=tmp_path, capture_output=True, text=True,
                          timeout=120)
    assert done.returncode == 0, done.stderr
    assert "Traceback" not in done.stderr


def load(name):
    spec = importlib.util.spec_from_file_location("example_" + name, ROOT / "examples" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_custom_look_is_readable_at_every_colour_and_step(screen):
    mono = load("custom_look").Mono
    for colour in mono.colours():
        for step in looks.DIMMER_STEPS:
            look = mono(step, colour)
            assert look.readable(), (colour, step, look.readability())
            look.finish(screen)  # makes the scan lines once, then only blits
            assert look.lines is not None


@pytest.mark.parametrize("look", ["plain", "vfd", "dotmatrix"])
def test_glass_shell_redraws_everything_after_a_dimmer_change(look, tmp_path, monkeypatch):
    """Partial frames draw only the counter, but a new DIMMER must reach the header and footer drawn before."""
    import pygame
    from brick_ui import screen as screens

    def run(dimmer, press):
        shared = tmp_path / ("settings-%d-%s.json" % (dimmer, press))
        shared.write_text('{"look": "%s", "dimmer": %d}' % (look, dimmer))
        monkeypatch.setenv("BRICK_UI_SETTINGS", str(shared))
        monkeypatch.setenv("BRICK_UI_FRAMES", "0")  # run until quit: stop by frames shown, not loop turns
        monkeypatch.setenv("BRICK_UI_RENDER", "software")
        example = load("glass_shell")
        shown, grabbed = [0], []
        real_show, real_close = screens.Screen.show, screens.Screen.close

        def show(self, p, changed=None):
            real_show(self, p, changed)
            shown[0] += 1
            if press and shown[0] == 2:  # after two frames, press Y
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_y, mod=0, unicode="y"))
                pygame.event.post(pygame.event.Event(pygame.KEYUP, key=pygame.K_y, mod=0))
            if shown[0] == 6:  # four frames shown after the press, however many loop turns that took: quit
                pygame.event.post(pygame.event.Event(pygame.QUIT))
            assert shown[0] < 100, "the example did not quit"

        def close(self):
            grabbed.append(self.grab())
            real_close(self)

        monkeypatch.setattr(screens.Screen, "show", show)
        monkeypatch.setattr(screens.Screen, "close", close)
        example.main()
        monkeypatch.undo()
        return grabbed[0]

    after = looks.next_dimmer(4)
    pressed, fresh = run(4, True), run(after, False)
    for part in (pygame.Rect(0, 0, 600, 90), pygame.Rect(0, 700, 1024, 68)):  # the header and the footer
        assert pygame.image.tobytes(pressed.subsurface(part), "RGB") == pygame.image.tobytes(
            fresh.subsurface(part), "RGB"), part
