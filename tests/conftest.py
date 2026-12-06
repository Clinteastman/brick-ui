import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import pygame  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def display():
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1024, 768))
    yield
    pygame.quit()


@pytest.fixture
def screen():
    return pygame.Surface((1024, 768))


@pytest.fixture(params=["c", "python"])
def native_path(request, monkeypatch):
    """Runs a test once with the native core (when this machine has a library) and once in pure Python."""
    from brick_ui import native

    old = os.environ.get("BRICK_UI_NATIVE")
    native.reset("none" if request.param == "python" else (old if old and old.lower() != "none" else ""))
    if request.param == "c" and native.lib() is None:
        pytest.skip("no native library for this machine")
    yield request.param
    if old is None:
        os.environ.pop("BRICK_UI_NATIVE", None)
    native.reset(old)


@pytest.fixture
def no_native():
    """Pure Python for one test (for tests of the pygame code itself)."""
    from brick_ui import native

    old = os.environ.get("BRICK_UI_NATIVE")
    native.reset("none")
    yield
    if old is None:
        os.environ.pop("BRICK_UI_NATIVE", None)
    native.reset(old)
