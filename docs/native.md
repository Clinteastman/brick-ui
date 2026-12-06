# The native core

brick-ui is Python. The looks' full-frame pixel work can also run in C: one small library, `_bui_native`, loaded
with `ctypes`. Python keeps all the logic and layout; C does only the passes over every pixel. Apps never call it:
the looks do, and they fall back to their pygame code by themselves wherever there is no library.

Today it does the **VFD finish** on the software path (CPU). Dot-matrix, the glass bend and the changed-band check
come next, each in its own release.

## What you get

On the Brick (software path, 1024 x 768, one thread) the VFD finish of a whole frame takes 23 to 24 ms instead of
33 to 40 ms: two passes over the frame instead of about eight pygame ones. At the 30 fps cap every VFD screen uses
less CPU than in pure Python (home 80% instead of 90 to 95%, tape 35% instead of 54%), and the moving screens run
evenly at 30 frames a second. Numbers: [speed-and-battery.md](speed-and-battery.md#the-native-core).

The GPU path does the looks on the GPU already, so the native core changes nothing there.

## Which path is in use

```python
from brick_ui import native
print(native.status())   # "C (aarch64)" or "pure Python (no _bui_native-mips.so)"
```

It is also logged once, at INFO on the `brick_ui` logger, the first time a look asks.

- The library is `brick_ui/native/_bui_native-<machine>.so` (`.dll` on Windows), where `<machine>` is `aarch64`,
  `armv7hf` or `x86_64`.
- `BRICK_UI_NATIVE=/path/to/lib.so` uses that file; `BRICK_UI_NATIVE=none` forces pure Python.
- Each look checks its C once against its pygame code (a small seeded frame) before using it. If they do not
  agree, that look stays in Python and `status()` says so.
- A frame that is not 32 bits a pixel, has per-pixel alpha, or is not whole 32 px cells (VFD) is done in Python.

## The C is the reference

The C glow rounds a little differently from pygame's smoothscale: every pixel is within 8 of 255 of the pygame
finish, about 1 on average, which the eye cannot see. Tests hold both to that bound
(`looks.vfd.CHECK_MAX`, `CHECK_MEAN`). Partial finishes (`changed=`) come out exactly as whole ones on the C path.

## Threads

The C runs on one core. The Brick's four cores share one clock, so spreading a frame over more cores makes it
quicker but costs more battery (measured: 4 threads used 10 to 25% more CPU time than 1 for the same frames). So
the [Pacer](pacer.md) tells the native core when moving frames are late (three in a row), and only then does it
use a second thread, until 60 frames in a row are on time again. Four never paid on the Brick.

## Libraries in each release

| File | For |
|---|---|
| `_bui_native-aarch64.so` | the Brick and most current handhelds (64-bit ARM Linux, glibc) |
| `_bui_native-armv7hf.so` | older 32-bit ARM handhelds (hard-float, NEON, glibc) |
| `_bui_native-x86_64.so` | Linux PCs (tests, development) |
| `_bui_native-x86_64.dll` | Windows PCs (tests, development) |

They are built with zig 0.17.0 by one script, the same files every time:

```
sh tools/build_native.sh
```

`tools/sync.py` copies the libraries with the rest of `brick_ui`, so an app's pinned copy has them.

### Other hardware

Install [zig](https://ziglang.org/download/) (one download) and build for your machine from the repo:

```
zig cc -O3 -shared -fPIC -fno-sanitize=all -s -o brick_ui/native/_bui_native-<machine>.so brick_ui/native/_bui_native.c
```

Name it for your machine as `native.machine()` says. Without it brick-ui runs as before, in Python.

Things that make a target harder:

- **musl**: a few firmwares use musl, not glibc. A glibc library will not load there; build with
  `-target aarch64-linux-musl` (or `arm-linux-musleabihf`).
- **glibc**: the shipped files need glibc 2.17 or newer (KNULLI has 2.40).
- **32-bit ARM without NEON**: rare; drop `-mfpu=neon` and build for your chip.
- **UBSan**: `zig cc` turns it on by default and it needs a runtime handhelds do not have; keep
  `-fno-sanitize=all`.

## Changing a look

A look with a C path has its maths in two places: the C in `brick_ui/native/_bui_native.c` and the pygame code in
the look. Change both, rebuild with `tools/build_native.sh`, and run the tests: `tests/test_native.py` checks the
C against the pygame code within the bound, partial against whole, and every thread count against one.
