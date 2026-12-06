# Glass

`brick_ui.glass` shows what is behind a piece of thick glass or clear plastic: a cassette's clear or smoked
shell, a VFD's or LCD's cover glass, a CRT's bulge, a watch crystal, a lens. The view is bent by the glass's
slope, softened and tinted where it is thick, and caught by the light at its edges. It is a colour picture, so it
goes on top of the look like `p.picture()` (see [pictures.md](pictures.md)).

![Smoked cover glass and a clear lens](../gallery/plain/glass.png)

## How it works

The bent view is **baked**, not drawn each frame: it is made once, kept as a surface, and shown with one blit (or
one texture draw on the GPU). When something behind changes, only that part is baked again. Baking is spread
over frames, a few ms each, so it never lands on one frame.

```python
from brick_ui import glass

g = glass.Glass(height, bend=7, ghost=0.12, blur=2, fresnel=0.35, shine=0.5,
                tint=(225, 232, 240), tint_amount=0.2, haze=0.08, soften=2)   # once, while loading
behind = draw_the_deck()                       # a pygame Surface the size of height
b = g.bake(behind)

# each frame
p.glass(b, (16, 92), ms=3)                     # bake for up to 3 ms, then show it on top of the look

# when something behind changes (a tape pack grew)
behind.blit(new_pack, pack_rect)               # draw the change into behind
b.dirty(pack_rect)                             # re-bake that part, and what the glass bends it into
```

While a bake is going, keep drawing frames (the Pacer would otherwise rest): `b.busy` says work is left. Until the
first bake is done, `b.surface` is `behind` as it is, unbent. After that a re-baked part is shown when all of it is
done, never half done.

## The height map

One greyscale surface (its red channel is read), the size of the glass: **brighter is thicker**.

- Its **slope** bends the view: each pixel shows what is behind at its place moved along the slope, in whole
  pixels, at most `bend` pixels where the map is steepest. A bump magnifies, like a lens; a bevel pulls the edge
  in. Where the map is flat nothing moves.
- Its **value** is the thickness: blur, tint, haze and the ghost grow with it.
- Black (0) with no slope is no glass: what is behind shows as it is.

Pass `thickness=` (another greyscale surface) when the thickness is not where the height is: a thin window is a
step down, not a slope, so a height map alone cannot make it thinner.

### A 16-bit height map: make a shift map

pygame reads a 16-bit PNG as 8 bits, which loses fine moulding (ribs a tenth of the range high become a step or
two). Work the bend out on a PC instead, once, with numpy and Pillow:

```
python tools/glass_maps.py shell-height.png shell-shift.png --scale 1.6 --per-slope 110 --most 14 --smooth 1.5
```

It writes a small 8-bit picture: red is 128 + the shift in x, green 128 + the shift in y, in whole pixels, 0 shift
where the height is 0 (no glass). Then `glass.Glass(shift=pygame.image.load("shell-shift.png"), thickness=...)`:
the Brick works out no slopes, and making the Glass is quicker.

`fresnel_map=` (greyscale, how much each place darkens, times `fresnel`) gives the edge darkening from a map of
your own, for example from the big shapes only, so fine moulding does not make it blotchy. `reflect=` is the
colour those places add at full darkening (the room seen in them).

Two helpers make maps: `glass.slab(size, edge=24, radius=32, top=200)` (a flat slab with rounded corners and a
bevelled edge: cover glass, a shell's rim) and `glass.dome(size, top=255, base=0)` (a round bulge that magnifies
evenly: a lens, a watch crystal, a CRT). Combine them with blits, for example `BLEND_RGB_MAX` for a bump on a slab.

An 8-bit map has steps, and gentle slopes show them as jitter. `soften=n` blurs the map by n pixels and takes the
slope over n pixels: 2 for moulded plastic with sharp bevels, 6 or so for a big gentle lens.

### Thick parts bend more

Real moulded plastic bends what is behind it by how thick it is: a thin window hardly at all, the flat face a
little (the reels and pack edges shift slightly), the ribs, rims, screw bosses and bottom lip a lot. A height map's
slope alone bends a step into a thin window as much as one in a thick rim. Weight the bend by the thickness map when
making the shift map:

```
python tools/glass_maps.py shell-height.png shell-shift.png --scale 1.6 --per-slope 176     --thickness shell-thickness.png --power 1.5 --frost shell-frost.png --frost-from 180 --dimple 2
```

Each pixel's shift is times `thin + (1 - thin) x (thickness / 255) ** power` (`--thin`, default 0). Raise
`--per-slope` to make up for the weight (the thickest parts keep their full bend).

### Frost and sheen

`frost=` (greyscale, the size of the glass) marks frosted or stippled plastic, such as a shell's border bands and
bottom lip. There the view is blurred by about `frost_blur` pixels and hazed toward `frost_colour` by `frost_haze`
x the map. What is behind scatters and is only half readable, instead of just moving. The texture can be in the
map: `tools/glass_maps.py --frost` writes one from the thickness (past `--frost-from`) with a grid of square dimples
`--cell` pixels apart. `--dimple n` also makes each dimple a small round bump in the shift map, a strong lens
moving the view up to n pixels. With n about the cell's size, what is behind is cut into tiles and scrambled, as
moulded stipple does: that is most of the look, more than the frost's blur. With a frost map of your own (where each
part is frosted, and how much), `glass_maps.textured(map / 255)` adds the dimple grid to it,
`glass_maps.dimples(map / 255)` the lenses, and `glass_maps.facets(map / 255)` a sheen map of the bumps' sides
catching the light (add it to the sheen).

Moulded clear plastic shows mostly by light: its edges, ribs and steps pipe light and read as bright lines.
`glass_maps.glints(height)` makes a sheen map of that, bright where the height map is steep. A light `reflect=`
with `fresnel` about 0.5 lights the big shapes' edges the same way, and `haze_colour` a light grey (not `None`) gives
clear plastic its light cast instead of a grey one.

For Tape Deck's clear shell: `--per-slope 320 --most 20 --smooth 3` with the thickness weight, the shell's frost map
textured with `--cell 5`, dimples of 5 px, `frost_blur` 0 (off) and `frost_haze` 0.06, `fresnel` 0.55 with
`reflect` (200, 200, 200), `haze_colour` (226, 230, 234), and glints, facets and two narrow bands as the sheen at
0.6. All of the light is worked out once, so it costs nothing in the bake. With numpy the bake costs the same as without the tuning; without numpy about twice as much (the
bumps make many short runs).

`sheen=` (greyscale) is light reflected off the face, added as `sheen_colour` x `sheen_amount` x the map.
`glass.bands(size, angle=-30, width=60, gap=140, soft=0.5)` makes soft diagonal bands for it.

Both are worked out when the Glass is made. Sheen costs nothing in the bake; frost costs one more blur in it.

## The settings

| Setting | What it does |
|---|---|
| `bend` | The most a pixel moves, in pixels, where the map is steepest. 0: no bending. |
| `ghost`, `ghost_offset` | A faint copy of the bent view, moved by `ghost_offset`, where the glass is thick (its second face). 0..1. |
| `blur` | About how many pixels the view is softened at full thickness. 0 or 1: none. |
| `fresnel` | How dark the steepest slopes go (the edges of thick glass). 0..1. |
| `shine`, `light` | Light on the slopes that face `light` (where the light comes from; `(-1, -1)` is the top left). 0..1. |
| `tint`, `tint_amount` | A colour multiplied in at full thickness, and how much. Smoked plastic: a dark warm tint. |
| `haze`, `haze_colour` | How far toward `haze_colour` full thickness goes: the contrast thick plastic loses. 0..1. `haze_colour=None` is the mean colour of what is behind (taken when the bake is made), so smoked plastic loses contrast without going milky. |
| `blur_amount` | How much of the blur is mixed in at full thickness. 0..1. |
| `shift`, `fresnel_map`, `reflect` | See above. |
| `soften` | See above. |
| `frost`, `frost_blur`, `frost_haze`, `frost_colour` | See "Frost and sheen" below. |
| `sheen`, `sheen_amount`, `sheen_colour` | See "Frost and sheen" below. |
| `numpy` | `None` (default): use numpy if it is there; `False`: never. The result is the same. |

## Cost on the Brick

Measured on the Brick at the tape's size, 992 x 584, with a cassette shell (`python3 tools/bench.py --headless
--glass --save`; the table is in [bench/](../bench/KNULLI-glass-2026-12-06.md)), baking at most 3 ms a frame:

| | With numpy | Without |
|---|---|---|
| Making the Glass (once, while loading) | about 0.65 s | about 0.65 s |
| A whole bake | about 410 ms of CPU, over 175 frames | about 1520 ms, over 730 frames |
| A tape pack's re-bake (220 x 220 changed) | 61 to 65 ms of CPU, over 27 to 30 frames | 211 to 214 ms, over 79 frames |
| One frame's share (95th percentile) | 2.9 to 3.0 ms | 2.9 to 3.0 ms |
| Showing it (CPU path) | about 3.2 ms a frame (one 992 x 584 blit) | the same |

So numpy makes the bake about 3.5 times cheaper: the bend is two array lookups instead of a blit for each run of
pixels with the same shift (`soften=2` makes about 53,000 runs on this shell). At 60 frames a second a pack's
re-bake shows after about half a second with numpy, 1.3 s without; a whole bake takes about 3 s with numpy, 12 s
without, so do it while loading if it must show bent at once (`b.finish()`). The Brick has numpy.

Each step of the bake is about a millisecond, and `work(ms)` starts a step only if it is likely to fit (it learns
each kind of step's cost as it goes). The first step always runs, so a bake always moves on.

### With Tape Deck's real shells

The clear and smoked-band shells (16-bit height maps through `tools/glass_maps.py`, their thickness and Fresnel
maps, blur 2, the haze toward the mean), over the photo deck, measured on the Brick at 3 ms a frame
([bench/](../bench/KNULLI-glass-tape-2026-12-06.md)). The fine moulding makes many more runs than the stand-in
shell, so here numpy matters more:

| | With numpy | Without |
|---|---|---|
| Making the Glass from a shift map | 0.33 to 0.42 s | 0.3 to 0.34 s |
| A whole bake | 370 to 430 ms of CPU, over 150 to 190 frames | 2000 to 2500 ms, over 940 to 1240 frames |
| One pack's re-bake (its 350 x 350 box) | 113 to 137 ms, over 48 to 61 frames | 440 to 570 ms, over 170 to 230 frames |
| Both packs | 234 to 267 ms, over 97 to 117 frames | 900 to 1020 ms, over 350 to 400 frames |
| One frame's share (95th percentile) | 2.9 to 3.1 ms | 2.9 to 3.0 ms |

A pack grows by 2 px every 2 to 4 s, so with numpy the glass is busy for under 2 s of it, at 3 ms a frame. Re-baking
only the ring a pack grew by (many small rects) was tried and cost more: each rect grows by the bend and the blur's
margin, so they overlap.

### Tuned

The same shells tuned against a real clear shell (see "Thick parts bend more" and "Frost and sheen"), measured on
the Brick ([bench/](../bench/KNULLI-glass-tuned-2026-12-06.md)). With numpy the tuning costs nothing extra: making the Glass 0.44 to 0.53 s, a whole bake 364 to 380 ms of CPU over about 150 frames,
one pack 129 to 134 ms over about 53 frames, one frame's share 2.8 to 3.3 ms. On the GPU path showing it costs
nothing over the look (one texture draw). Without numpy the stipple makes several hundred runs a line, so a line
with more runs than a step takes is baked over several steps: one frame's share is 3.0 to 3.6 ms, and a whole bake
5.5 to 5.7 s of CPU over about 3000 frames (about 50 s at 60 frames a second), a pack about 0.9 s over 360 frames.

## On the GPU path

With `Screen` on the GPU path, `p.glass()` draws the baked view as one texture, and a re-bake updates only the
rect that changed. The bake itself is CPU work either way: SDL's renderer has no way to bend a picture by a map, so
there is nothing for the GPU to do there, and the bake is off the frame anyway.

## In order, what is done

1. **Bend**: each row is shifted by runs of the same shift (one blit a run), then each column: a two-pass warp.
   Where the glass is flat there are no runs, so flat glass costs nothing. With numpy the same two passes are
   array lookups. A pixel sent past the edge keeps its own place.
2. **Ghost**: the bent view moved by `ghost_offset`, mixed in by `ghost` x thickness.
3. **Frost**: the view shrunk by `frost_blur` and grown back, mixed in by the frost map.
4. **Blur**: the view shrunk by `blur` and grown back, mixed in by thickness.
5. **Tint, fresnel, haze**: one multiply (tint by thickness, darker where steep, the haze's and the frost's share),
   then one add (the haze and frost colours, the shine and the sheen).

Steps 2 to 4 work by tiles on a fixed grid, each with the same margin, so a part re-baked comes out the same as a
whole bake.
