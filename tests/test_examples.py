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
