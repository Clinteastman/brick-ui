import gallery
from brick_ui import looks


def test_gallery_writes_everything_and_nothing_is_low(tmp_path):
    written, low = gallery.main(tmp_path)
    for name in looks.READY:
        for scene in gallery.SCENES:
            assert (tmp_path / name / (scene + ".png")).stat().st_size > 1000
        for step in looks.DIMMER_STEPS:
            assert (tmp_path / name / ("dimmer-%d.png" % step)).stat().st_size > 1000
        assert (tmp_path / name / "colours.png").is_file()
    assert len(written) == len(looks.READY) * (len(gallery.SCENES) + len(looks.DIMMER_STEPS) + 1) + 1
    report = (tmp_path / "contrast.md").read_text()
    assert report.count("\n| ") == len(list(looks.combinations())) + 1
    assert low == [] and "LOW: 0" in report
