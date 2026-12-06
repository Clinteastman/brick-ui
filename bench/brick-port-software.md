# brick-ui bench: frame times

KNULLI, display mali via Screen (software), SDL (2, 32, 8), pygame 2.5.2, 2026-12-06 11:28

Milliseconds per frame (draw + finish + show), median and p95; finish is everything after drawing
(the look and the flip or present). CPU is this process's CPU time a frame (mean).

| Look | Dimmer | Screen | Median | p95 | Finish | Finish p95 | CPU | fps (median) |
|---|---|---|---|---|---|---|---|---|
| plain | 4 | list | 16.4 | 17.2 | 11.1 | 11.4 | 14.7 | 61 |
| plain | 4 | home | 20.6 | 23.7 | 8.3 | 10.0 | 22.1 | 49 |
| plain | 4 | playing | 16.0 | 18.1 | 8.6 | 10.7 | 17.0 | 62 |
| plain | 3 | list | 16.4 | 16.6 | 11.1 | 11.3 | 14.7 | 61 |
| plain | 3 | home | 20.6 | 23.2 | 8.3 | 10.7 | 22.1 | 48 |
| plain | 3 | playing | 15.9 | 18.6 | 8.3 | 10.9 | 17.1 | 63 |
| plain | 2 | list | 16.4 | 16.8 | 11.1 | 11.4 | 14.7 | 61 |
| plain | 2 | home | 20.5 | 23.7 | 8.4 | 11.3 | 22.0 | 49 |
| plain | 2 | playing | 15.9 | 18.6 | 8.3 | 10.9 | 17.3 | 63 |
| plain | 1 | list | 16.4 | 17.0 | 11.1 | 11.3 | 14.7 | 61 |
| plain | 1 | home | 20.9 | 24.3 | 8.3 | 10.7 | 22.3 | 48 |
| plain | 1 | playing | 16.0 | 18.3 | 8.5 | 10.8 | 17.1 | 62 |
| vfd | 4 | list | 31.1 | 49.6 | 24.5 | 43.8 | 36.7 | 32 |
| vfd | 4 | home | 39.0 | 57.2 | 26.3 | 44.6 | 43.9 | 26 |
| vfd | 4 | playing | 33.4 | 51.7 | 24.8 | 44.0 | 39.1 | 30 |
| vfd | 3 | list | 31.3 | 49.5 | 25.1 | 44.1 | 36.7 | 32 |
| vfd | 3 | home | 38.6 | 56.6 | 25.9 | 44.0 | 44.4 | 26 |
| vfd | 3 | playing | 32.4 | 51.3 | 24.8 | 43.9 | 38.8 | 31 |
| vfd | 2 | list | 31.6 | 50.1 | 25.5 | 44.7 | 36.4 | 32 |
| vfd | 2 | home | 39.5 | 57.4 | 26.9 | 44.4 | 44.2 | 25 |
| vfd | 2 | playing | 34.2 | 52.2 | 25.3 | 44.7 | 38.7 | 29 |
| vfd | 1 | list | 30.7 | 49.5 | 25.0 | 44.0 | 36.7 | 33 |
| vfd | 1 | home | 39.6 | 57.2 | 26.8 | 44.5 | 44.4 | 25 |
| vfd | 1 | playing | 33.8 | 51.4 | 25.9 | 43.7 | 39.1 | 30 |
| dotmatrix | 4 | list | 46.4 | 47.7 | 40.4 | 42.3 | 46.4 | 22 |
| dotmatrix | 4 | home | 53.4 | 55.3 | 41.2 | 43.0 | 53.5 | 19 |
| dotmatrix | 4 | playing | 48.7 | 49.4 | 40.5 | 42.0 | 48.9 | 21 |
| dotmatrix | 3 | list | 49.3 | 50.2 | 43.4 | 44.9 | 49.8 | 20 |
| dotmatrix | 3 | home | 56.9 | 58.4 | 44.6 | 45.9 | 56.9 | 18 |
| dotmatrix | 3 | playing | 52.6 | 54.2 | 44.9 | 46.6 | 52.2 | 19 |
| dotmatrix | 2 | list | 49.6 | 51.2 | 43.4 | 45.8 | 49.7 | 20 |
| dotmatrix | 2 | home | 56.9 | 60.4 | 44.1 | 46.2 | 57.0 | 18 |
| dotmatrix | 2 | playing | 52.3 | 53.8 | 43.4 | 46.0 | 52.1 | 19 |
| dotmatrix | 1 | list | 49.6 | 50.5 | 43.5 | 44.9 | 49.9 | 20 |
| dotmatrix | 1 | home | 56.8 | 59.1 | 44.3 | 46.5 | 57.2 | 18 |
| dotmatrix | 1 | playing | 51.3 | 53.3 | 42.4 | 45.6 | 52.0 | 20 |
