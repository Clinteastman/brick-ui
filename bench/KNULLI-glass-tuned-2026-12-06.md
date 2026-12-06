# Glass, Tape Deck's tuned shells, on the Brick (KNULLI, 2026-12-06)

The clear and smoked-band shells as tuned against a real clear shell (thick parts bend more, stipple bumps,
frost haze, glints, facets and streaks as sheen; see docs/glass.md), 992 x 584, baking at most 3 ms a frame.
pygame 2.5.2, SDL 2.32.8, numpy 1.25.0. Packs are 350 x 350 boxes.

## CPU path

| Shell | numpy | Make ms | Whole: frames | CPU ms | p95 ms | One pack: frames | CPU ms | p95 ms | Both: frames | CPU ms | p95 ms | Show ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clear | yes | 515 | 151 | 368 | 3.0 | 52 | 129 | 3.1 | 118 | 278 | 2.9 | 2.84 |
| clear | no | 447 | 1419 | 5132 | 9.7 | 337 | 892 | 4.4 | 682 | 1803 | 4.4 | 2.85 |
| smoked-band | yes | 441 | 149 | 364 | 3.0 | 55 | 129 | 3.0 | 116 | 275 | 3.0 | 2.88 |
| smoked-band | no | 402 | 1443 | 5116 | 9.5 | 324 | 862 | 4.4 | 660 | 1741 | 4.4 | 2.95 |

Show: one 992 x 584 blit.

## GPU path (numpy)

| Shell | Make ms | Whole: frames | CPU ms | p95 ms | One pack: frames | CPU ms | p95 ms | Both: frames | CPU ms | p95 ms | Compose ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear | 526 | 154 | 373 | 3.0 | 54 | 134 | 3.3 | 125 | 288 | 2.8 | 8.85 |
| smoked-band | 500 | 157 | 380 | 3.1 | 55 | 134 | 3.1 | 134 | 310 | 3.0 | 8.57 |

Compose: the whole frame (plain look and the glass), the same as the plain look alone: the glass is one texture draw.

## Without numpy, after the fix

numpy hidden for the run (`sys.modules["numpy"] = None`), CPU path, a line with more runs than a step takes split
over several steps:

| Shell | numpy | Make ms | Whole: frames | CPU ms | p95 ms | One pack: frames | CPU ms | p95 ms | Both: frames | CPU ms | p95 ms | Show ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clear | no | 481 | 3030 | 5700 | 3.4 | 373 | 983 | 3.1 | 755 | 1992 | 3.1 | 3.03 |
| smoked-band | no | 457 | 2941 | 5499 | 3.6 | 355 | 907 | 3.0 | 716 | 1852 | 3.1 | 3.08 |

One frame's share is back near the budget (3.4 to 3.6 ms for a whole bake, was 9.5 to 9.7; a pack 3.0 to 3.1, was
4.4), for about 11% more CPU in all.

## Notes

- With numpy the tuning costs nothing over the untuned shells (whole bake 370 to 430 ms, a pack 113 to 137 ms).
- Without numpy the stipple bumps make several hundred runs a line, and a step was at least one line, so one
  frame's share reached 9.7 ms. Fixed after this run: a line with more runs than a step takes is done over several
  steps (on a PC the worst row step went from 0.71 to 0.24 ms). The first table's no-numpy rows are from before
  the fix; the table above is after it.
