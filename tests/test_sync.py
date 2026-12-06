import json

import pytest

import sync


def test_sync_check_and_resync(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    stamp = sync.sync(app)
    dest = app / "brick_ui"
    assert (dest / "__init__.py").is_file() and (dest / "looks" / "vfd.py").is_file()
    assert stamp["version"] == json.loads((dest / sync.STAMP).read_text())["version"]
    assert sync.edits(dest) == []
    assert sync.main([str(app), "--check"]) == 0
    assert b"\r\n" not in (dest / "painter.py").read_bytes()  # LF on the Brick
    sync.sync(app)  # again, over a clean copy: fine


def test_edited_copy_is_not_overwritten(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    dest = app / "brick_ui"
    (dest / "style.py").write_text("# edited\n")
    (dest / "extra.py").write_text("")
    found = sync.edits(dest)
    assert "changed: style.py" in found and "added: extra.py" in found
    assert sync.main([str(app), "--check"]) == 1
    with pytest.raises(SystemExit):
        sync.sync(app)
    assert (dest / "style.py").read_text() == "# edited\n"
    sync.sync(app, force=True)
    assert "changed: style.py" not in sync.edits(dest)


def test_files_dropped_from_brick_ui_are_removed(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    dest = app / "brick_ui"
    stamp = json.loads((dest / sync.STAMP).read_text())
    (dest / "old.py").write_text("")
    stamp["files"]["old.py"] = sync.sha(b"")
    (dest / sync.STAMP).write_text(json.dumps(stamp))
    sync.sync(app)
    assert not (dest / "old.py").exists()


def test_will_not_replace_a_folder_that_is_not_a_copy(tmp_path):  # not even with force
    app = tmp_path / "app"
    (app / "brick_ui").mkdir(parents=True)
    (app / "brick_ui" / "mine.py").write_text("")
    with pytest.raises(SystemExit):
        sync.sync(app)
    with pytest.raises(SystemExit):
        sync.sync(app, force=True)
    assert (app / "brick_ui" / "mine.py").exists()


def test_into_must_stay_inside_the_app(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    with pytest.raises(SystemExit):
        sync.sync(app, into="../elsewhere")
    sync.sync(app, into="vendor/brick_ui")
    assert (app / "vendor" / "brick_ui" / "__init__.py").is_file()


def test_two_apps_have_separate_copies(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    sync.sync(a)
    sync.sync(b)
    (a / "brick_ui" / "style.py").write_text("# a's own\n")
    sync.sync(b)  # updating b is not stopped by, and does not touch, a
    assert (a / "brick_ui" / "style.py").read_text() == "# a's own\n"


def test_vendored_copy_imports_and_draws(tmp_path):
    """A copy works on its own, as it will inside a Port."""
    import subprocess
    import sys

    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    code = ("import os; os.environ['SDL_VIDEODRIVER']='dummy'; import pygame; pygame.display.init(); "
            "pygame.display.set_mode((1024,768)); import brick_ui; from brick_ui import Painter, looks, parts; "
            "s=pygame.Surface((1024,768)); l=looks.make('vfd'); p=Painter(s,l); p.header('x'); p.finish(); "
            "print(brick_ui.__file__)")
    out = subprocess.run([sys.executable, "-c", code], cwd=app, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert str(app) in out.stdout


def test_crlf_checkout_is_not_an_edit(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    path = app / "brick_ui" / "style.py"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert sync.edits(app / "brick_ui") == []


def test_stamp_names_cannot_reach_outside(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    victim = tmp_path / "victim.py"
    victim.write_text("keep")
    dest = app / "brick_ui"
    stamp = json.loads((dest / sync.STAMP).read_text())
    stamp["files"]["../../victim.py"] = "x"
    (dest / sync.STAMP).write_text(json.dumps(stamp))
    assert any("bad name" in e for e in sync.edits(dest))
    sync.sync(app, force=True)
    assert victim.read_text() == "keep"
    (dest / sync.STAMP).write_text("[]")
    assert sync.read_stamp(dest) is None


def test_native_libraries_are_copied_byte_for_byte(tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    sync.sync(app)
    for lib in (sync.SOURCE / "native").glob("_bui_native-*"):
        assert (app / "brick_ui" / "native" / lib.name).read_bytes() == lib.read_bytes(), lib.name
    assert (app / "brick_ui" / "native" / "_bui_native.c").is_file()
    assert sync.edits(app / "brick_ui") == []
