#!/bin/sh
# Runs the brick-ui bench as a Port, so EmulationStation is paused and the app has the screen alone, as a real
# app does. Copy brick-ui to /tmp/bui first; results go to /tmp/bui/bench/ and /tmp/bui/bench/port.log.
cd /tmp/bui || exit 1
mkdir -p bench
{
  echo "== empty frames: the display's own ceiling"
  python3 tools/refresh.py
  echo "== software"
  python3 tools/bench.py --render software --frames 90 --save
  mv bench/*-frames-*.md bench/port-software.md
  echo "== gpu"
  python3 tools/bench.py --render gpu --frames 90 --save
  mv bench/*-frames-*.md bench/port-gpu.md
} > bench/port.log 2>&1
