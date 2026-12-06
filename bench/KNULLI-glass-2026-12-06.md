 12:11:19  up  16:07,  0 users,  load average: 2.99, 2.90, 2.80
# brick-ui bench: glass

KNULLI, display none (headless), SDL (2, 32, 8), pygame 2.5.2, 2026-12-06 12:11

Glass at 992 x 584, baked at most 3.0 ms a frame. Make: Glass() once per shell. Frames: how many
frames the bake is spread over; CPU: its CPU time in all; frame p95 and longest: what one frame's
work() took (95th percentile, and the most). Pack re-bake: the deck changed in a tape pack's
220 x 220 rect. Show: p.glass() and the frame's finish or GPU compose for the baked view (median of
30; the whole frame on the GPU path).

| Shell | numpy | Make ms | Whole bake: frames | CPU ms | Frame p95 ms | Longest | Pack re-bake: frames | CPU ms | Frame p95 ms | Longest | Show ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear | no | 674 | 731 | 1529 | 2.9 | 10.9 | 79 | 211 | 3.0 | 3.0 | 3.14 |
| clear | yes | 673 | 175 | 406 | 2.9 | 3.7 | 27 | 61 | 2.9 | 3.1 | 3.17 |
| smoked | no | 611 | 732 | 1521 | 2.9 | 4.5 | 79 | 214 | 3.0 | 3.0 | 3.22 |
| smoked | yes | 659 | 174 | 416 | 3.0 | 3.9 | 30 | 65 | 2.8 | 2.8 | 3.21 |
