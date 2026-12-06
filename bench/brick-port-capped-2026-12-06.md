# brick-ui bench: the 30 fps cap, before and after (0.3.1 against 0.4.1)

KNULLI (TrimUI Brick), run as a Port (EmulationStation paused), SDL 2.32.8, pygame 2.5.2, 6 Dec 2026.
`python3 tools/bench.py --capped --render gpu|software --seconds 8 --fps 30` (and `--fps 60`), DIMMER 4. "Before"
is brick-ui 0.3.1 and "after" is `perf/frame-rate` (0.4.1), both run by the same `tools/bench.py`.

- Work: milliseconds a frame of draw, look and show, as the Pacer saw it (median and 95th percentile).
- CPU %: this process's CPU time over wall time (one core is 100).
- Frames/s and spacing: frames shown a second, and the time between them (median and 95th percentile).
- `list` is a still screen: the Pacer draws it only on its idle tick, so its frame rate is low on purpose.

## Before (0.3.1)

### GPU path

| Look | Screen | Work ms | Work p95 | CPU % | Frames/s | Spacing ms | Spacing p95 |
|---|---|---|---|---|---|---|---|
| plain | list | 31.9 | 45.4 | 30 | 9.1 | 110.1 | 126.3 |
| plain | home | 23.3 | 27.5 | 73 | 29.7 | 33.3 | 38.7 |
| plain | playing | 20.6 | 25.3 | 65 | 29.8 | 33.5 | 37.2 |
| vfd | list | 39.4 | 47.1 | 40 | 8.6 | 110.0 | 122.0 |
| vfd | home | 27.1 | 35.7 | 81 | 28.3 | 33.2 | 39.2 |
| vfd | playing | 23.1 | 28.1 | 70 | 28.5 | 33.2 | 37.8 |
| dotmatrix | list | 36.1 | 37.6 | 31 | 9.1 | 110.2 | 117.2 |
| dotmatrix | home | 23.9 | 29.1 | 75 | 29.5 | 33.5 | 37.5 |
| dotmatrix | playing | 23.2 | 26.3 | 72 | 29.6 | 33.5 | 37.3 |

### Software path

| Look | Screen | Work ms | Work p95 | CPU % | Frames/s | Spacing ms | Spacing p95 |
|---|---|---|---|---|---|---|---|
| plain | list | 32.0 | 36.8 | 29 | 9.1 | 110.2 | 127.8 |
| plain | home | 22.9 | 27.9 | 74 | 29.7 | 33.6 | 38.4 |
| plain | playing | 22.4 | 24.3 | 69 | 29.8 | 33.3 | 35.9 |
| vfd | list | 73.1 | 87.6 | 67 | 8.6 | 111.6 | 133.4 |
| vfd | home | 37.7 | 56.1 | 102 | 22.1 | 38.2 | 56.6 |
| vfd | playing | 33.1 | 51.8 | 100 | 24.6 | 34.0 | 52.6 |
| dotmatrix | list | 73.0 | 85.9 | 67 | 9.0 | 109.2 | 127.3 |
| dotmatrix | home | 59.2 | 61.6 | 100 | 16.6 | 59.5 | 62.1 |
| dotmatrix | playing | 54.7 | 55.8 | 102 | 18.0 | 55.1 | 56.4 |

## After (0.4.1)

### GPU path, 30 cap

With the Pacer's vsync pacing (run 2, the final code).

| Look | Screen | Work ms | Work p95 | CPU % | Frames/s | Spacing ms | Spacing p95 |
|---|---|---|---|---|---|---|---|
| plain | list | 32.3 | 51.6 | 32 | 9.1 | 110.1 | 120.4 |
| plain | home | 22.6 | 25.0 | 71 | 29.7 | 33.0 | 36.9 |
| plain | playing | 22.9 | 25.8 | 73 | 30.0 | 33.0 | 36.5 |
| vfd | list | 39.4 | 47.5 | 40 | 8.6 | 110.1 | 128.7 |
| vfd | home | 22.0 | 28.3 | 72 | 28.3 | 33.0 | 40.4 |
| vfd | playing | 22.7 | 27.4 | 73 | 28.7 | 32.6 | 39.2 |
| dotmatrix | list | 36.5 | 39.1 | 34 | 9.1 | 110.1 | 114.9 |
| dotmatrix | home | 23.4 | 25.7 | 73 | 29.8 | 33.0 | 36.6 |
| dotmatrix | playing | 23.2 | 26.8 | 74 | 29.9 | 33.4 | 36.4 |

### Software path, 30 cap

Run 1. The pacing fix that came after it changes only the GPU path (it follows the vsync when `present()` waits).

| Look | Screen | Work ms | Work p95 | CPU % | Frames/s | Spacing ms | Spacing p95 |
|---|---|---|---|---|---|---|---|
| plain | list | 32.9 | 39.0 | 31 | 9.1 | 109.9 | 119.7 |
| plain | home | 22.1 | 24.6 | 69 | 29.5 | 33.4 | 37.6 |
| plain | playing | 22.8 | 24.6 | 71 | 29.7 | 33.4 | 35.9 |
| vfd | list | 71.1 | 87.1 | 65 | 8.6 | 109.6 | 133.5 |
| vfd | home | 32.2 | 50.2 | 101 | 24.9 | 33.2 | 52.2 |
| vfd | playing | 32.3 | 50.3 | 101 | 25.1 | 33.0 | 51.2 |
| dotmatrix | list | 76.9 | 87.8 | 67 | 9.1 | 106.9 | 135.1 |
| dotmatrix | home | 45.9 | 48.8 | 101 | 21.4 | 46.5 | 49.4 |
| dotmatrix | playing | 46.3 | 48.0 | 101 | 21.4 | 46.7 | 48.6 |

### GPU path, 60 cap (`style.FRAME_RATE = 60`)

Run 1, before the pacing fix. VFD and dot-matrix draw 43 to 47 frames a second: their work is 20 to 22 ms, more
than a 16.7 ms refresh.

| Look | Screen | Work ms | Work p95 | CPU % | Frames/s | Spacing ms | Spacing p95 |
|---|---|---|---|---|---|---|---|
| plain | list | 32.3 | 38.0 | 31 | 9.1 | 110.1 | 123.8 |
| plain | home | 16.4 | 19.7 | 100 | 55.5 | 17.0 | 20.4 |
| plain | playing | 17.8 | 20.3 | 101 | 52.6 | 18.4 | 21.0 |
| vfd | list | 40.2 | 45.5 | 41 | 8.6 | 110.2 | 120.9 |
| vfd | home | 20.6 | 24.0 | 97 | 44.6 | 21.0 | 24.5 |
| vfd | playing | 21.7 | 25.1 | 98 | 43.5 | 22.0 | 25.4 |
| dotmatrix | list | 36.9 | 39.4 | 34 | 9.1 | 110.2 | 112.3 |
| dotmatrix | home | 20.0 | 23.1 | 100 | 47.2 | 20.3 | 23.4 |
| dotmatrix | playing | 21.6 | 24.5 | 100 | 44.0 | 21.8 | 24.7 |
