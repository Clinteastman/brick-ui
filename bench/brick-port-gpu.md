# brick-ui bench: frame times

KNULLI, display mali via Screen (gpu), SDL (2, 32, 8), pygame 2.5.2, 2026-12-06 11:30

Milliseconds per frame (draw + finish + show), median and p95; finish is everything after drawing
(the look and the flip or present). CPU is this process's CPU time a frame (mean).

| Look | Dimmer | Screen | Median | p95 | Finish | Finish p95 | CPU | fps (median) |
|---|---|---|---|---|---|---|---|---|
| plain | 4 | list | 16.5 | 16.6 | 11.0 | 11.2 | 14.4 | 61 |
| plain | 4 | home | 20.8 | 24.2 | 8.8 | 11.4 | 21.7 | 48 |
| plain | 4 | playing | 17.8 | 20.1 | 8.8 | 11.0 | 18.4 | 56 |
| plain | 3 | list | 16.5 | 16.9 | 11.0 | 11.3 | 14.4 | 61 |
| plain | 3 | home | 20.7 | 23.3 | 8.7 | 10.6 | 21.7 | 48 |
| plain | 3 | playing | 17.6 | 20.6 | 8.7 | 11.6 | 18.4 | 57 |
| plain | 2 | list | 16.5 | 16.9 | 10.9 | 11.3 | 14.6 | 61 |
| plain | 2 | home | 20.7 | 24.0 | 8.7 | 11.8 | 21.5 | 48 |
| plain | 2 | playing | 17.8 | 20.1 | 8.8 | 10.9 | 18.4 | 56 |
| plain | 1 | list | 16.5 | 16.8 | 11.0 | 11.2 | 14.5 | 61 |
| plain | 1 | home | 20.7 | 24.2 | 8.7 | 11.5 | 21.6 | 48 |
| plain | 1 | playing | 17.8 | 20.4 | 8.8 | 11.0 | 18.4 | 56 |
| vfd | 4 | list | 17.4 | 20.8 | 11.9 | 14.8 | 17.9 | 57 |
| vfd | 4 | home | 25.5 | 28.7 | 12.1 | 13.8 | 25.9 | 39 |
| vfd | 4 | playing | 21.4 | 24.0 | 11.8 | 13.6 | 22.0 | 47 |
| vfd | 3 | list | 17.5 | 20.9 | 11.8 | 14.8 | 17.9 | 57 |
| vfd | 3 | home | 25.3 | 28.1 | 12.1 | 14.7 | 25.9 | 40 |
| vfd | 3 | playing | 21.4 | 24.0 | 11.8 | 14.0 | 22.0 | 47 |
| vfd | 2 | list | 17.4 | 20.6 | 11.7 | 14.5 | 18.0 | 58 |
| vfd | 2 | home | 25.1 | 28.5 | 12.0 | 14.2 | 26.0 | 40 |
| vfd | 2 | playing | 21.5 | 24.4 | 12.0 | 14.2 | 22.1 | 46 |
| vfd | 1 | list | 17.4 | 20.2 | 11.8 | 14.4 | 17.7 | 57 |
| vfd | 1 | home | 25.1 | 28.2 | 11.9 | 14.4 | 25.9 | 40 |
| vfd | 1 | playing | 21.4 | 24.5 | 11.8 | 14.5 | 22.0 | 47 |
| dotmatrix | 4 | list | 17.0 | 19.8 | 11.3 | 14.1 | 17.4 | 59 |
| dotmatrix | 4 | home | 24.8 | 28.4 | 11.7 | 13.9 | 25.2 | 40 |
| dotmatrix | 4 | playing | 21.1 | 23.9 | 11.5 | 12.9 | 21.4 | 47 |
| dotmatrix | 3 | list | 17.4 | 20.1 | 11.8 | 14.1 | 17.9 | 57 |
| dotmatrix | 3 | home | 24.0 | 27.2 | 11.4 | 13.3 | 24.7 | 42 |
| dotmatrix | 3 | playing | 20.9 | 23.3 | 11.4 | 13.4 | 21.4 | 48 |
| dotmatrix | 2 | list | 17.3 | 19.8 | 11.6 | 13.4 | 17.7 | 58 |
| dotmatrix | 2 | home | 24.1 | 26.8 | 11.4 | 13.3 | 24.8 | 42 |
| dotmatrix | 2 | playing | 21.4 | 24.1 | 11.8 | 14.1 | 21.8 | 47 |
| dotmatrix | 1 | list | 17.0 | 19.8 | 11.4 | 13.7 | 17.4 | 59 |
| dotmatrix | 1 | home | 23.9 | 26.9 | 11.3 | 12.8 | 24.6 | 42 |
| dotmatrix | 1 | playing | 20.9 | 23.2 | 11.4 | 13.1 | 21.5 | 48 |
