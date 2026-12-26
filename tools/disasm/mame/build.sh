#!/bin/sh
# Builds the stand-alone uPD78322 (78K/III) disassembler used by trace78k.py.
# Sources are a small subset of MAME (BSD-3-Clause, see LICENSE-MAME).
set -e
cd "$(dirname "$0")"
g++ -O2 -std=c++20 -Istub -Isrc/devices/cpu/upd78k -Isrc/lib/util -Isrc/osd \
  dasm.cpp src/devices/cpu/upd78k/upd78k3d.cpp src/devices/cpu/upd78k/upd78kd.cpp \
  src/lib/util/strformat.cpp src/lib/util/disasmintf.cpp src/lib/util/vecstream.cpp \
  -o d78k
echo "built $(pwd)/d78k"
