# brick-ui bench: glass with Tape Deck's shells

KNULLI, headless, SDL (2, 32, 8), pygame 2.5.2, numpy 1.25.0, 2026-12-06 12:19 and 12:25 (load average about 2.5:
another program was running).

Glass at 992 x 584, baked at most 3.0 ms a frame. The clear and smoked-band shells: shift maps made by
tools/glass_maps.py from their 16-bit height maps (scale 1.6, 110 px a unit of slope, at most 14 px, smoothed
1.5 px), their thickness and Fresnel maps, ghost 0.3 at (3, 2), blur 2 with blur_amount 0.78, haze toward the
mean (0.068 clear, 0.08 smoked), reflect 24 (clear) or 14 (smoked). What is behind: the photo deck with the packs
at 0.4 of the way. One pack: its 350 x 350 box re-baked after it changed size; both packs: both boxes. Show: the
baked view blitted into a 1024 x 768 frame (median of 30). Two runs; the first is the full table, the second gave
the ranges in docs/glass.md.

| Shell | numpy | Make ms | Whole bake: frames | CPU ms | Frame p95 | One pack: frames | CPU ms | Frame p95 | Both packs: frames | CPU ms | Show ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| clear | yes | 416 | 158 | 369 | 3.0 | 50 | 117 | 3.0 | 102 | 241 | 3.05 |
| clear | no | 338 | 941 | 2007 | 3.0 | 171 | 439 | 3.0 | 356 | 912 | 3.14 |
| smoked-band | yes | 338 | 167 | 390 | 3.0 | 48 | 113 | 3.0 | 97 | 234 | 2.37 |
| smoked-band | no | 299 | 1236 | 2461 | 2.9 | 234 | 574 | 3.0 | 404 | 1020 | 3.11 |

Second run (numpy / no numpy): whole bake 432 / 2114 ms (clear), 368 / 2345 ms (smoked); one pack 137 / 438,
119 / 504; both packs 267 / 901, 244 / 1006. Re-baking only the ring a pack grew by (128 rects of 48 px) cost
more: 411 / 2193 ms (clear) and 408 / 2499 ms (smoked) for both packs, though it came out the same as a whole bake.
