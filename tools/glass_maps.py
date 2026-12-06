"""Make a glass shift map from a 16-bit height map, on a PC, once (needs numpy and Pillow).

    python tools/glass_maps.py height.png shift.png [--scale 1.6] [--per-slope 110] [--most 14] [--smooth 1.5]
        [--thickness thickness.png [--thin 0.0] [--power 1.5]]
        [--frost frost.png [--frost-from 180] [--stipple 0.5] [--cell 5] [--dimple 0]]

pygame reads a 16-bit PNG as 8 bits, which loses fine moulding (ribs a tenth of the range high become a step or
two). This reads the height map at full depth, takes its slope, and writes what brick_ui.glass.Glass(shift=...)
uses: red is 128 + the shift in x, green 128 + the shift in y, in whole pixels (blue 128). So the Brick loads one
small 8-bit picture and works out no slopes at all.

- --scale: the height the map's white stands for (its units are the slope's: --per-slope pixels a unit).
- --per-slope: pixels of shift for a slope of 1 (height units a pixel). --most: the most a pixel moves.
- --smooth: blur the heights by this many pixels (a Gaussian's sigma) before the slope is taken.
Where the height is 0 there is no glass, and nothing moves.
- --thickness: bend by thickness too. Real plastic bends more where it is thick: a thin window hardly at all, the
  flat face a little, ribs, rims and the bottom lip most. Each pixel's shift is times thin + (1 - thin) x
  (thickness / 255) ** power.
- --frost: also write a frost map for Glass(frost=...): where the thickness is past --frost-from (the rim bands and
  the bottom lip of a shell), with a grid of square dimples --cell pixels apart (--stipple, 0..1: how much they
  vary it). --dimple: each dimple is a small round bump, a lens moving the view up to this many pixels; about
  the cell's size cuts what is behind into tiles and scrambles it.
"""

from __future__ import annotations

import argparse
import sys


def gaussian(a, sigma: float):
    """a (2-D float array) blurred by a Gaussian of sigma pixels, edges repeated."""
    import numpy as np

    if sigma <= 0:
        return a
    r = max(1, int(round(3 * sigma)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r, r)
        p = np.pad(a, pad, mode="edge")
        n = a.shape[axis]
        a = sum(w * np.take(p, range(i, i + n), axis=axis) for i, w in enumerate(k))
    return a


def shift_map(height, per_slope: float = 110.0, most: float = 14.0, smooth: float = 1.5, weight=None, extra=None):
    """height: 2-D float array (height units). weight: None, or a 2-D array (0..1) the shift is multiplied by.
    extra: None, or (dx, dy) arrays of pixels added (dimples()). Returns an H x W x 3 uint8 array: 128 + shift in
    x, in y, 128."""
    import numpy as np

    hs = gaussian(np.asarray(height, np.float64), smooth)
    gy, gx = np.gradient(hs)
    if weight is not None:
        gx, gy = gx * weight, gy * weight
    gx, gy = gx * per_slope, gy * per_slope
    if extra is not None:
        gx, gy = gx + extra[0], gy + extra[1]
    sx = np.clip(np.rint(gx), -most, most)
    sy = np.clip(np.rint(gy), -most, most)
    glass = np.asarray(height) > 0
    sx, sy = np.where(glass, sx, 0), np.where(glass, sy, 0)
    out = np.full(sx.shape + (3,), 128, np.uint8)
    out[..., 0] = (128 + sx).astype(np.uint8)
    out[..., 1] = (128 + sy).astype(np.uint8)
    return out


def by_thickness(thickness, thin: float = 0.0, power: float = 1.5):
    """thickness: 2-D array 0..255. The bend's weight: thin + (1 - thin) x (thickness / 255) ** power."""
    import numpy as np

    t = np.clip(np.asarray(thickness, np.float64) / 255.0, 0, 1)
    return thin + (1 - thin) * t ** power


def frost_ramp(thickness, start: float = 180.0):
    """0 below start, rising to 1 by a quarter of the way from start to 255."""
    import numpy as np

    t = np.asarray(thickness, np.float64)
    return np.clip((t - start) / max(1.0, (255 - start) / 4), 0, 1)


def frost_map(thickness, start: float = 180.0, stipple: float = 0.5, cell: int = 5):
    """thickness: 2-D array 0..255. A frost map (uint8) for the moulded stipple of a shell's rim and lip: where
    frost_ramp() is set, times a grid of square dimples cell pixels apart (lighter at their edges, where they scatter
    most) that vary it by stipple (0..1)."""
    import numpy as np

    return textured(frost_ramp(thickness, start), stipple, cell)


def textured(ramp, stipple: float = 0.5, cell: int = 5):
    """ramp (2-D, 0..1: where and how much frost, for example a shell's own frost map / 255) times a grid of square
    dimples cell pixels apart, lighter at their edges, varying it by stipple (0..1). Returns uint8."""
    import numpy as np

    ramp = np.asarray(ramp, np.float64)
    h, w = ramp.shape
    yy, xx = np.mgrid[0:h, 0:w]
    u = np.abs((xx % cell) + 0.5 - cell / 2) / (cell / 2)  # 0 in a dimple's middle, 1 at its edge
    v = np.abs((yy % cell) + 0.5 - cell / 2) / (cell / 2)
    edge = np.maximum(u, v) ** 2
    return np.clip(ramp * (1 - stipple + stipple * edge) * 255, 0, 255).astype(np.uint8)


def _bumps(shape, cell: int):
    """The slope (gx, gy, each -1..1) of a grid of small round bumps cell pixels apart, like a shell's moulded
    stipple: height sin(pi x / cell) x sin(pi y / cell) in each cell."""
    import numpy as np

    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    u = ((xx % cell) + 0.5) / cell * np.pi
    v = ((yy % cell) + 0.5) / cell * np.pi
    return np.cos(u) * np.sin(v), np.sin(u) * np.cos(v)


def dimples(ramp, cell: int = 6, depth: float = 6.0):
    """The shift (dx, dy arrays, pixels) of moulded stipple: a grid of small round bumps cell pixels apart, each a
    strong little lens moving the view up to depth pixels. With depth about the cell's size what is behind is cut
    into tiles and scrambled, not just softened. Times ramp (0..1). Add it to a shift map's."""
    gx, gy = _bumps(ramp.shape, cell)
    return gx * depth * ramp, gy * depth * ramp


def facets(ramp, cell: int = 6, light=(-1, -1)):
    """A sheen map (uint8) for the same bumps: the sides toward light bright, those away dark, times ramp. Add it to
    Glass(sheen=...) (for example with glass.bands())."""
    import numpy as np

    gx, gy = _bumps(np.shape(ramp), cell)
    lx, ly = light
    n = max(1e-9, (lx * lx + ly * ly) ** 0.5)
    facing = np.clip(-(gx * lx + gy * ly) / n, -1, 1)  # the side of a bump rising away from the light faces it
    return np.clip(np.asarray(ramp, np.float64) * (0.5 + 0.5 * facing) * 255, 0, 255).astype(np.uint8)


def glints(height, smooth: float = 1.0, gain: float = 900.0, weight=None):
    """A sheen map (uint8) of light caught by the edges: bright where the height map is steep (ribs, steps, the window's
    frame, the outer wall), as light pipes through moulded plastic's edges. height: 2-D float array (height units);
    gain: brightness for a slope of 1 (height units a pixel); weight: None, or a 2-D array (0..1) it is times."""
    import numpy as np

    gy, gx = np.gradient(gaussian(np.asarray(height, np.float64), smooth))
    g = np.hypot(gx, gy) * gain
    if weight is not None:
        g = g * weight
    return np.clip(g, 0, 255).astype(np.uint8)


def load_height(path, scale: float = 1.0):
    """A height map at full depth (8 or 16 bits), as floats from 0 to scale."""
    import numpy as np
    from PIL import Image

    im = Image.open(path)
    a = np.asarray(im)
    if a.ndim == 3:
        a = a[..., 0]
    top = 65535.0 if a.dtype == np.uint16 or a.max() > 255 else 255.0
    return a.astype(np.float64) / top * scale


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("height")
    ap.add_argument("shift")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--per-slope", type=float, default=110.0)
    ap.add_argument("--most", type=float, default=14.0)
    ap.add_argument("--smooth", type=float, default=1.5)
    ap.add_argument("--thickness", help="a thickness map (8-bit): bend more where it is thick")
    ap.add_argument("--thin", type=float, default=0.0, help="the bend's weight at no thickness")
    ap.add_argument("--power", type=float, default=1.5, help="how fast the weight grows with thickness")
    ap.add_argument("--frost", help="also write a frost map here (needs --thickness)")
    ap.add_argument("--frost-from", type=float, default=180.0, help="the thickness frost starts at")
    ap.add_argument("--stipple", type=float, default=0.5)
    ap.add_argument("--cell", type=int, default=5, help="the dimples' size, in pixels")
    ap.add_argument("--dimple", type=float, default=0.0, help="how far each dimple's faces move the view, in pixels")
    opts = ap.parse_args(argv)
    if opts.frost and not opts.thickness:
        ap.error("--frost needs --thickness")
    from PIL import Image

    thick = load_height(opts.thickness, 255.0) if opts.thickness else None
    weight = by_thickness(thick, opts.thin, opts.power) if thick is not None else None
    extra = None
    if opts.frost and opts.dimple > 0:
        extra = dimples(frost_ramp(thick, opts.frost_from), opts.cell, opts.dimple)
    out = shift_map(load_height(opts.height, opts.scale), opts.per_slope, opts.most, opts.smooth, weight, extra)
    Image.fromarray(out, "RGB").save(opts.shift)
    if opts.frost:
        Image.fromarray(frost_map(thick, opts.frost_from, opts.stipple, opts.cell), "L").save(opts.frost)
    moved = (out[..., :2] != 128).any(-1).mean()
    print("%s: %d x %d, %.0f%% of it moves, at most %d px" % (opts.shift, out.shape[1], out.shape[0], moved * 100,
                                                              int(abs(out[..., :2].astype(int) - 128).max())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
