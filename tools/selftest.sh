#!/usr/bin/env bash
# End-to-end test of install.sh against a fake game folder. Uses synthetic files only (no game data), so it runs
# anywhere, including CI. tools/selftest.ps1 does the same for install.ps1.
#
#   tools/selftest.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
pass=0
ok()   { printf '  ok   %s\n' "$*"; pass=$((pass+1)); }
fail() { printf '  FAIL %s\n' "$*" >&2; exit 1; }

python3 -I "$ROOT/tools/make_fixture.py" "$T"   # fake originals, fake patched files, and a kit/ like a clone

GAME="$T/game/Steam Library/steamapps/common/Alien Isolation"
pak() {
  case "$1" in AI_*) printf '%s' "$GAME/DATA/AI/$1.BML" ;; *) printf '%s' "$GAME/DATA/ENV/PRODUCTION/$1/WORLD/COMMANDS.PAK" ;; esac
}
FILES="LEVEL_A LEVEL_B LEVEL_C LEVEL_E AI_TREE AI_CONF AI_BAYS"
reset_game() {  # [van|old]: start from the originals (default) or from an older version of the mod
  rm -rf "$T/game"; mkdir -p "$GAME"; : > "$GAME/AI.exe"
  for L in $FILES; do mkdir -p "$(dirname "$(pak $L)")"; cp "$T/${1:-van}/$L" "$(pak $L)"; done
  mkdir -p "$(dirname "$(pak LEVEL_D)")"; cp "$T/van/LEVEL_D" "$(pak LEVEL_D)"
  printf 'another mod' | dd of="$(pak LEVEL_D)" bs=1 seek=100 conv=notrunc status=none   # "changed by another mod"
  cp "$(pak LEVEL_D)" "$T/other_D"
  printf 'no Bays Overhaul here' > "$(pak AI_NOBAYS)"
}
expect() {  # state: patched|vanilla (LEVEL_E is retired: its "patched" file is the original)
  for L in $FILES; do
    if [ "$1" = patched ]; then cmp -s "$(pak $L)" "$T/pat/$L" || fail "$2: $L is not the patched file"
    else cmp -s "$(pak $L)" "$T/van/$L" || fail "$2: $L is not the original file"; fi
  done
  cmp -s "$(pak LEVEL_D)" "$T/other_D" || fail "$2: a file changed by another mod was touched"
  [ "$(cat "$(pak AI_NOBAYS)")" = 'no Bays Overhaul here' ] || fail "$2: a file only meant for Bay's Overhaul was touched"
  ok "$2"
}

sh_run() { bash "$T/kit/install.sh" "$@"; }

run_suite() {  # name runner game-dir-flag dry-run-flag uninstall-flag
  local name="$1" run="$2" GD="$3" DRY="$4" UN="$5"
  echo "$name"
  reset_game
  ln "$(pak LEVEL_A)" "$T/game/hardlink_A"   # like a mod manager's hardlink deployment
  ln "$(pak AI_TREE)" "$T/game/hardlink_T"
  $run "$GD" "$GAME" "$DRY" >/dev/null 2>&1 || fail "dry-run exited non-zero"
  expect vanilla "dry-run changes nothing"
  $run "$GD" "$GAME" >/dev/null 2>&1 || fail "install exited non-zero"
  expect patched "install patches the original files and leaves foreign ones alone"
  cmp -s "$T/game/hardlink_A" "$T/pat/LEVEL_A" || fail "install replaced the file instead of editing it in place"
  cmp -s "$T/game/hardlink_T" "$T/pat/AI_TREE" || fail "install replaced the tree instead of writing it in place"
  ok "files are edited in place (hardlinks keep working)"
  $run "$GD" "$GAME" >/dev/null 2>&1 || fail "reinstall exited non-zero"
  expect patched "running it again is harmless"
  $run "$GD" "$GAME" "$UN" >/dev/null 2>&1 || fail "uninstall exited non-zero"
  expect vanilla "uninstall restores the originals byte for byte"
  $run "$GD" "$GAME" "$UN" >/dev/null 2>&1 || fail "second uninstall exited non-zero"
  expect vanilla "uninstalling twice is harmless"
  if $run "$GD" "$T/game" >/dev/null 2>&1; then fail "accepted a folder without AI.exe"; fi
  ok "a folder without AI.exe is refused"
  reset_game
  $run "$GD" "$GAME/AI.exe" >/dev/null 2>&1 || fail "install via the path to AI.exe exited non-zero"
  expect patched "the path to AI.exe itself is accepted too"
  reset_game old
  ln "$(pak LEVEL_A)" "$T/game/hardlink_A"
  $run "$GD" "$GAME" "$DRY" >/dev/null 2>&1 || fail "dry-run over an older version exited non-zero"
  for L in $FILES; do cmp -s "$(pak $L)" "$T/old/$L" || fail "dry-run changed an older version"; done
  $run "$GD" "$GAME" >/dev/null 2>&1 || fail "update exited non-zero"
  expect patched "an older version of the mod is updated (and a retired level restored)"
  cmp -s "$T/game/hardlink_A" "$T/pat/LEVEL_A" || fail "the update replaced the file instead of editing it in place"
  reset_game old
  $run "$GD" "$GAME" "$UN" >/dev/null 2>&1 || fail "uninstall of an older version exited non-zero"
  expect vanilla "uninstall also removes an older version"
}

run_suite "install.sh" sh_run --game-dir --dry-run --uninstall
echo "all $pass checks passed"
