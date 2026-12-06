"""Make a glass shift map from a 16-bit height map, on a PC, once (needs numpy and Pillow).

    python tools/glass_maps.py height.png shift.png [--scale 1.6] [--per-slope 110] [--most 14] [--smooth 1.5]

pygame reads a 16-bit PNG as 8 bits, which loses fine moulding (ribs a tenth of the range high become a step or
two). This reads the height map at full depth, takes its slope, and writes what brick_ui.glass.Glass(shift=...)
uses: red is 128 + the shift in x, green 128 + the shift in y, in whole pixels (blue 128). So the Brick loads one
small 8-bit picture and works out no slopes at all.

- --scale: the height the map's white stands for (its units are the slope's: --per-slope pixels a unit).
- --per-slope: pixels of shift for a slope of 1 (height units a pixel). --most: the most a pixel moves.
- --smooth: blur the heights by this many pixels (a Gaussian's sigma) before the slope is taken.
Where the height is 0 there is no glass, and nothing moves.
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


def shift_map(height, per_slope: float = 110.0, most: float = 14.0, smooth: float = 1.5):
    """height: 2-D float array (height units). Returns an H x W x 3 uint8 array: 128 + shift in x, in y, 128."""
    import numpy as np

    hs = gaussian(np.asarray(height, np.float64), smooth)
    gy, gx = np.gradient(hs)
    sx = np.clip(np.rint(gx * per_slope), -most, most)
    sy = np.clip(np.rint(gy * per_slope), -most, most)
    glass = np.asarray(height) > 0
    sx, sy = np.where(glass, sx, 0), np.where(glass, sy, 0)
    out = np.full(sx.shape + (3,), 128, np.uint8)
    out[..., 0] = (128 + sx).astype(np.uint8)
    out[..., 1] = (128 + sy).astype(np.uint8)
    return out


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
    opts = ap.parse_args(argv)
    from PIL import Image

    out = shift_map(load_height(opts.height, opts.scale), opts.per_slope, opts.most, opts.smooth)
    Image.fromarray(out, "RGB").save(opts.shift)
    moved = (out[..., :2] != 128).any(-1).mean()
    print("%s: %d x %d, %.0f%% of it moves, at most %d px" % (opts.shift, out.shape[1], out.shape[0], moved * 100,
                                                              int(abs(out[..., :2].astype(int) - 128).max())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
