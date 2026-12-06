#!/bin/sh
# Builds brick-ui's native core for every target we ship, into brick_ui/native/. zig 0.17.0 (one download:
# https://ziglang.org/download/), from any OS. Reproducible: the same zig and source give the same files.
#   sh tools/build_native.sh
# One machine only (any other hardware), from the repo:
#   zig cc -O3 -shared -fPIC -fno-sanitize=all -s -o brick_ui/native/_bui_native-<machine>.so brick_ui/native/_bui_native.c
# -fno-sanitize=all: zig cc turns UBSan on by default, which needs a runtime handhelds do not have.
# glibc 2.17 as the floor: the files load on that glibc or any newer (KNULLI has 2.40). musl firmwares need
# their own build (target aarch64-linux-musl); a glibc library will not load there.
set -e
cd "$(dirname "$0")/.."
SRC=brick_ui/native/_bui_native.c
OUT=brick_ui/native
FLAGS="-O3 -shared -fPIC -fno-sanitize=all -s"
zig cc $FLAGS -target aarch64-linux-gnu.2.17 -mcpu=cortex_a53 -o $OUT/_bui_native-aarch64.so $SRC
zig cc $FLAGS -target arm-linux-gnueabihf.2.17 -mcpu=cortex_a7 -mfpu=neon -o $OUT/_bui_native-armv7hf.so $SRC
zig cc $FLAGS -target x86_64-linux-gnu.2.17 -o $OUT/_bui_native-x86_64.so $SRC
zig cc -O3 -shared -fno-sanitize=all -s -target x86_64-windows-gnu -o $OUT/_bui_native-x86_64.dll $SRC
rm -f $OUT/*.lib $OUT/*.pdb
zig version
sha256sum $OUT/_bui_native-* 2>/dev/null || shasum -a 256 $OUT/_bui_native-*
