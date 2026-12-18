#!/usr/bin/env bash
# Rebuilds patches/ from your own Alien: Isolation files (read only; the game is never written).
#   CATHODELIB_INFO_DAT=/path/to/CathodeLib/CathodeLib/Resources/info.dat ./build.sh [--game-dir DIR]
set -euo pipefail
cd "$(dirname "$0")"
python3 -I tools/build.py "$@"
python3 -I tools/check_patches.py patches
