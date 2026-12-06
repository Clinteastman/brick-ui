import bench


def test_bench_runs_headless(capsys):
    assert bench.main(["--headless", "--frames", "2"]) == 0
    out = capsys.readouterr().out
    assert out.count("| list |") == len(bench.looks.READY) * len(bench.looks.DIMMER_STEPS)


def test_power_runs_and_the_pacer_sleeps_when_idle(capsys):
    import pygame

    r = bench.run_way(pygame.Surface((1024, 768)), "vfd", "idle", 0.5, False)
    assert r["frames"] <= 2 / 0.5  # one frame, then nothing
    r = bench.run_way(pygame.Surface((1024, 768)), "plain", "animating", 0.5, False)
    assert r["frames"] <= 31


def test_p95():
    assert bench.p95(range(1, 101)) == 95


def test_glass_bench_runs(capsys):
    assert bench.main(["--headless", "--glass", "--budget", "50"]) == 0
    out = capsys.readouterr().out
    assert out.count("| clear |") >= 1 and out.count("| smoked |") >= 1


def test_capped_screens_start_at_frame_zero(monkeypatch):
    """The tape screens set themselves up on frame 0, so the capped run must start there."""
    import pygame

    seen = []
    real = bench.SCREENS["tape"]
    monkeypatch.setitem(bench.SCREENS, "tape", lambda p, n: seen.append(n) or real(p, n))
    bench.run_capped(pygame.Surface((1024, 768)), "plain", "tape", 0.2, 30, False)
    assert seen[:3] == [0, 1, 2]
