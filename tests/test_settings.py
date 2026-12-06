import json

from brick_ui import looks, settings


def make(tmp_path, app="fm1"):
    return settings.Settings(app, tmp_path / "s" / "settings.json")


def test_defaults_without_a_file(tmp_path):
    s = make(tmp_path)
    assert (s.look_name, s.dimmer, s.colour()) == ("plain", looks.DIMMER_TOP, "amber")
    assert s.look().name == "plain"


def test_choice_is_shared_between_apps_and_saved(tmp_path):
    a = make(tmp_path, "fm1")
    settings.press(a, 0, "right")  # LOOK: plain -> vfd
    settings.press(a, 2, "left")  # DIMMER: 4 -> 3
    b = make(tmp_path, "tapedeck")
    assert (b.look_name, b.dimmer, b.colour()) == ("vfd", 3, "bluegreen")
    data = json.loads((tmp_path / "s" / "settings.json").read_text())
    assert data["look"] == "vfd" and data["dimmer"] == 3


def test_colour_is_kept_per_look(tmp_path):
    s = make(tmp_path)
    s.set("look", "vfd")
    settings.press(s, 1, "right")
    assert s.colour() == "green"
    s.set("look", "dotmatrix")
    assert s.colour() == "blue"
    s.set("look", "vfd")
    assert s.colour() == "green"


def test_this_app_only(tmp_path):
    a, b = make(tmp_path, "fm1"), make(tmp_path, "tapedeck")
    settings.press(b, 3, "a")  # tapedeck keeps its own
    settings.press(b, 0, "right")
    a = make(tmp_path, "fm1")
    assert a.look_name == "plain" and make(tmp_path, "tapedeck").look_name == "vfd"
    settings.press(a, 0, "right")
    settings.press(a, 0, "right")
    assert make(tmp_path, "tapedeck").look_name == "vfd"  # shared change does not reach it
    b = make(tmp_path, "tapedeck")
    settings.press(b, 3, "a")  # back to shared
    assert make(tmp_path, "tapedeck").look_name == "dotmatrix"


def test_unknown_look_shows_plain_and_is_kept(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"look": "neon", "dimmer": 2}))
    s = settings.Settings("fm1", f)
    assert s.look_name == "plain" and s.look().dimmer == 2
    settings.press(s, 2, "right")
    assert json.loads(f.read_text())["look"] == "neon"


def test_bad_file_is_ignored(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text("{not json")
    assert settings.Settings("fm1", f).look_name == "plain"
    f.write_text(json.dumps({"look": 5, "dimmer": "x", "colour": [], "apps": {"fm1": 3}}))
    s = settings.Settings("fm1", f)
    assert (s.look_name, s.dimmer, s.colour(), s.app_only) == ("plain", looks.DIMMER_TOP, "amber", False)
    settings.press(s, 1, "right")  # colour was a list: replaced
    assert settings.Settings("fm1", f).colour() == "blue"


def test_apply_keeps_the_look_object_when_only_dimmer_or_colour_change(tmp_path):
    s = make(tmp_path)
    s.set("look", "vfd")
    look = s.look()
    settings.press(s, 2, "left")
    settings.press(s, 1, "right")
    same = s.apply(look)
    assert same is look and look.dimmer == 3 and look.preset.name == "green"
    settings.press(s, 0, "right")
    assert s.apply(look).name == "dotmatrix"


def test_env_path(tmp_path, monkeypatch):
    monkeypatch.setenv("BRICK_UI_SETTINGS", str(tmp_path / "x.json"))
    assert settings.path() == tmp_path / "x.json"


def test_rows_and_other_buttons(tmp_path):
    s = make(tmp_path)
    r = settings.rows(s)
    assert [n for n, _v, _w in r] == list(settings.ROWS)
    assert r[0][1] == "Plain" and r[3][1] == "Off"
    assert not settings.press(s, 0, "b") and not settings.press(s, 9, "right")
    assert not (tmp_path / "s").exists()  # nothing written for nothing changed


def test_two_apps_do_not_lose_each_others_changes(tmp_path):
    a, b = make(tmp_path, "fm1"), make(tmp_path, "tapedeck")
    settings.press(a, 3, "a")  # fm1: this app only
    settings.press(b, 2, "left")  # tapedeck, holding an old copy, changes DIMMER
    fresh = make(tmp_path, "fm1")
    assert fresh.app_only and make(tmp_path, "tapedeck").dimmer == 3


def test_bad_dimmer_types(tmp_path):
    f = tmp_path / "settings.json"
    for bad in ([4], {}, True, 4.0, "4"):
        f.write_text(json.dumps({"dimmer": bad}))
        assert settings.Settings("fm1", f).dimmer == looks.DIMMER_TOP


def test_app_only_keeps_every_looks_colour(tmp_path):
    s = make(tmp_path)
    s.set("look", "dotmatrix")
    s.set("colour", "red")
    s.set("look", "vfd")
    settings.press(s, 3, "a")
    s.set("look", "dotmatrix")
    assert s.app_only and s.colour() == "red"
    assert not list((tmp_path / "s").glob("*.tmp"))


def test_unwritable_file_keeps_choices_in_memory(tmp_path, monkeypatch):
    s = make(tmp_path)

    def fail(*a, **k):
        raise OSError("read-only")

    monkeypatch.setattr(settings.os, "replace", fail)
    s.set("look", "vfd")
    s.set("dimmer", 2)
    s.set("colour", "amber")
    assert (s.look_name, s.dimmer, s.colour()) == ("vfd", 2, "amber")
    settings.press(s, 3, "a")
    assert s.app_only and s.look_name == "vfd"


def names(rows):
    return [n for n, _v, _w in rows]


def test_mesh_row_only_for_vfd_and_shared(tmp_path):
    a = make(tmp_path, "fm1")
    assert "MESH" not in names(settings.shown(a))
    a.set("look", "vfd")
    r = settings.shown(a)
    assert names(r) == ["LOOK", "COLOUR", "DIMMER", "MESH", "This app only"]
    assert r[3][:2] == ("MESH", "Bold") and a.mesh == "bold" and a.look().mesh_name == "bold"
    assert settings.press_row(a, "MESH", "right")  # Bold -> Fine
    b = make(tmp_path, "tapedeck")
    assert b.mesh == "fine" and b.look().mesh_name == "fine"
    assert json.loads((tmp_path / "s" / "settings.json").read_text())["mesh"] == "fine"
    a.set("look", "dotmatrix")
    assert "MESH" not in names(settings.shown(a)) and a.mesh == "fine"  # kept for when VFD is back
    assert not settings.press_row(a, "MESH", "right")  # not shown: nothing to change


def test_the_four_fixed_rows_still_work_by_index_on_vfd(tmp_path):
    """Apps that count len(settings.ROWS) and press by index (FM-1) keep working: rows() is the four of before."""
    s = make(tmp_path)
    s.set("look", "vfd")
    assert names(settings.rows(s)) == list(settings.ROWS) == ["LOOK", "COLOUR", "DIMMER", "This app only"]
    settings.press(s, 1, "right")  # COLOUR
    settings.press(s, 2, "left")  # DIMMER
    settings.press(s, 3, "a")  # This app only
    assert (s.colour(), s.dimmer, s.app_only, s.mesh) == ("green", 3, True, "bold")
    assert not settings.press(s, 4, "right")


def test_mesh_change_makes_a_new_look(tmp_path):
    s = make(tmp_path)
    s.set("look", "vfd")
    look = s.look()
    settings.press_row(s, "COLOUR", "right")
    assert s.apply(look) is look
    settings.press_row(s, "MESH", "left")  # a new look: the mesh is made once for a look
    new = s.apply(look)
    assert new is not look and new.mesh_name == "fine" and new.preset.name == look.preset.name


def test_bad_mesh_is_the_agreed_one(tmp_path):
    f = tmp_path / "settings.json"
    for bad in ("huge", 5, None, []):
        f.write_text(json.dumps({"look": "vfd", "mesh": bad}))
        s = settings.Settings("fm1", f)
        assert s.mesh == "bold" and s.look().mesh_name == "bold"


def test_app_only_keeps_its_mesh(tmp_path):
    a = make(tmp_path, "fm1")
    a.set("look", "vfd")
    settings.press_row(a, "This app only", "a")
    settings.press_row(a, "MESH", "right")  # its own mesh: Fine
    assert make(tmp_path, "fm1").mesh == "fine" and make(tmp_path, "tapedeck").mesh == "bold"


def test_fm1_settings_loop_unchanged_on_vfd(tmp_path):
    """FM-1's screen as written before MESH: draws settings.rows(display), wraps the cursor with
    % len(settings.ROWS) and presses that index. On VFD every index reaches the row drawn there, nothing else."""
    s = make(tmp_path)
    s.set("look", "vfd")
    sel = 0
    for step in range(2 * len(settings.ROWS)):
        drawn = settings.rows(s)
        assert len(drawn) == len(settings.ROWS)
        name = drawn[sel][0]

        def state():
            return {"COLOUR": s.colour(), "DIMMER": s.dimmer, "This app only": s.app_only, "MESH": s.mesh}

        before = state()
        if name != "LOOK":  # stay on VFD
            assert settings.press(s, sel, "right")
            after = state()
            if name == "This app only":  # back to shared brings the shared COLOUR and DIMMER back, as always
                assert after[name] != before[name] and after["MESH"] == before["MESH"]
            else:
                assert {k for k in before if before[k] != after[k]} == {name}, name  # that row's value only
        sel = (sel + 1) % len(settings.ROWS)
    assert s.look_name == "vfd" and s.mesh == "bold"
