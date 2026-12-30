#!/usr/bin/env bash
# HyperActive Alien installer for Linux (Steam + Proton).
#
#   curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash
#
# With options (piped):  ... | bash -s -- --uninstall
#
#   --game-dir DIR   use this Alien: Isolation folder (the one with AI.exe)
#   --uninstall      put the original game files back (byte for byte, checked by SHA-256)
#   --status         show what is installed, change nothing
#   --dry-run        show what would be done, change nothing
#   --ref REF        download the patches from this branch or tag (default: main)
#
# If the game is not found in your Steam libraries, a folder picker opens (zenity or kdialog),
# or you are asked for the path in the terminal.
set -euo pipefail
{ # the whole script is one block, so bash reads all of it before running any of it (safe with curl | bash)

REPO="sidnei-almeida/alien-isolation-hyperactivealien"
REF="main"
GAME_DIR="${GAME_DIR:-}"
MODE="install" DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --game-dir) GAME_DIR="$2"; shift 2 ;;
    --uninstall) MODE="uninstall"; shift ;;
    --status) MODE="status"; shift ;;
    --dry-run) DRY=1; shift ;;
    --ref) REF="$2"; shift 2 ;;
    -h|--help)
      cat <<'USAGE'
HyperActive Alien installer (Linux, Steam + Proton)

  install.sh [--game-dir DIR] [--uninstall | --status] [--dry-run] [--ref REF]

  --game-dir DIR   the Alien: Isolation folder (the one with AI.exe); found automatically if omitted
  --uninstall      put the original game files back (byte for byte, checked by SHA-256)
  --status         show what is installed, change nothing
  --dry-run        show what would be done, change nothing
  --ref REF        download the patches from this branch or tag (default: main)
USAGE
      exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

say()  { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }
ok()   { printf '    \033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m !!\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31m xx\033[0m %s\n' "$*" >&2; exit 1; }
sha()  { sha256sum "$1" | cut -d' ' -f1; }

for tool in sha256sum dd truncate od awk gzip; do
  command -v "$tool" >/dev/null || die "missing tool: $tool"
done

# ---------------------------------------------------------------------------------------------
# 1) Find the game
# ---------------------------------------------------------------------------------------------
find_game() {
  local root vdf lib d
  for root in "$HOME/.local/share/Steam" "$HOME/.steam/steam" "$HOME/.steam/root" \
              "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam" \
              "$HOME/snap/steam/common/.local/share/Steam"; do
    [ -d "$root" ] || continue
    vdf="$root/steamapps/libraryfolders.vdf"
    local libs=("$root")
    if [ -f "$vdf" ]; then
      while IFS= read -r lib; do libs+=("$lib"); done < <(sed -n 's/^[[:space:]]*"path"[[:space:]]*"\(.*\)"[[:space:]]*$/\1/p' "$vdf")
    fi
    for lib in "${libs[@]}"; do
      d="$lib/steamapps/common/Alien Isolation"
      if [ -f "$d/AI.exe" ]; then printf '%s\n' "$d"; return 0; fi
    done
  done
  return 1
}

# Accepts the game folder or the AI.exe inside it.
normalize_dir() {
  local p="${1%/}"
  p="${p/#\~/$HOME}"
  case "$p" in */AI.exe|*/ai.exe) p="$(dirname "$p")" ;; esac
  printf '%s\n' "$p"
}

pick_game() {
  local title="Select the Alien: Isolation folder (the one with AI.exe)" p=""
  if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    if command -v zenity >/dev/null; then
      p="$(zenity --file-selection --directory --title="$title" 2>/dev/null || true)"
    elif command -v kdialog >/dev/null; then
      p="$(kdialog --title "$title" --getexistingdirectory "$HOME" 2>/dev/null || true)"
    fi
  fi
  if [ -z "$p" ] && { : < /dev/tty; } 2>/dev/null; then
    printf '    Path to the Alien: Isolation folder (the one with AI.exe): ' > /dev/tty
    IFS= read -r p < /dev/tty || true
  fi
  [ -n "$p" ] && normalize_dir "$p"
}

say "HyperActive Alien installer"
if [ -n "$GAME_DIR" ]; then
  GAME_DIR="$(normalize_dir "$GAME_DIR")"
else
  GAME_DIR="$(find_game || true)"
  if [ -z "$GAME_DIR" ]; then
    warn "Alien: Isolation was not found in your Steam libraries."
    for _ in 1 2 3; do
      GAME_DIR="$(pick_game || true)"
      [ -n "$GAME_DIR" ] || die "No folder chosen. Run again with --game-dir \"/path/to/Alien Isolation\"."
      [ -f "$GAME_DIR/AI.exe" ] && break
      warn "AI.exe is not in: $GAME_DIR"
      GAME_DIR=""
    done
    [ -n "$GAME_DIR" ] || die "Could not find the game folder."
  fi
fi
[ -f "$GAME_DIR/AI.exe" ] || die "AI.exe not found in: $GAME_DIR"
info "game: $GAME_DIR"

if [ "$MODE" != "status" ] && [ "$DRY" = 0 ] && command -v pgrep >/dev/null && pgrep -x 'AI.exe' >/dev/null 2>&1; then
  die "Alien: Isolation is running. Close the game and run the installer again."
fi

# ---------------------------------------------------------------------------------------------
# 2) Get the patches (from this clone, or from GitHub)
# ---------------------------------------------------------------------------------------------
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
SRC=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$(dirname "${BASH_SOURCE[0]}")/patches/manifest.tsv" ]; then
  SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/patches" && pwd)"
  info "patches: $SRC"
else
  command -v curl >/dev/null || die "curl is needed to download the patches."
  SRC="$TMP"
  BASE="https://raw.githubusercontent.com/$REPO/$REF/patches"
  info "patches: $BASE"
  curl -fsSL --retry 3 -o "$SRC/manifest.tsv" "$BASE/manifest.tsv" || die "download failed: $BASE/manifest.tsv"
  while IFS=$'\t' read -r level vsize _ psize _; do
    case "$level" in ''|\#*) continue ;; esac
    curl -fsSL --retry 3 -o "$SRC/$level.edits" "$BASE/$level.edits" || die "download failed: $level.edits"
    if [ "$psize" -gt "$vsize" ]; then
      curl -fsSL --retry 3 -o "$SRC/$level.tail" "$BASE/$level.tail" || die "download failed: $level.tail"
    fi
  done < "$SRC/manifest.tsv"
  # the Alien's AI files (absent in versions before 0.3.0)
  if curl -fsSL --retry 3 -o "$SRC/ai.tsv" "$BASE/ai.tsv" 2>/dev/null; then
    while IFS=$'\t' read -r name _ _ vsize _ psize _; do
      case "$name" in ''|\#*) continue ;; esac
      if [ "$vsize" = "$psize" ]; then parts="edits"; else parts="moves delta.gz"; fi
      for part in $parts; do
        curl -fsSL --retry 3 -o "$SRC/$name.$part" "$BASE/$name.$part" || die "download failed: $name.$part"
      done
    done < "$SRC/ai.tsv"
  else rm -f "$SRC/ai.tsv"; fi
  # older versions of the mod, so an update can replace them (absent in early releases: then there are none)
  curl -fsSL --retry 3 -o "$SRC/history.tsv" "$BASE/history.tsv" 2>/dev/null || : > "$SRC/history.tsv"
fi
HISTORY="$SRC/history.tsv"; [ -f "$HISTORY" ] || HISTORY=/dev/null

# ---------------------------------------------------------------------------------------------
# 3) Patch helpers
# ---------------------------------------------------------------------------------------------
write_hex() {  # file offset hex
  local esc
  esc="$(printf '%s' "$3" | sed 's/../\\x&/g')"
  printf '%b' "$esc" | dd of="$1" bs=1 seek="$2" conv=notrunc status=none
}
read_hex() {   # file offset length
  od -An -v -tx1 -j "$2" -N "$3" "$1" | tr -d ' \n'
}
apply_edits() {  # file edits column(2=original, 3=new)
  local off a b want
  while read -r off a b; do
    case "$off" in ''|\#*) continue ;; esac
    if [ "$3" = 3 ]; then want="$b"; else want="$a"; fi
    write_hex "$1" "$off" "$want"
    [ "$(read_hex "$1" "$off" $(( ${#want} / 2 )))" = "$want" ] || return 1
  done < "$2"
}

# For a file where everything moves (the behaviour tree). NAME.moves: which original bytes went where; NAME.delta.gz:
# what to add to each of them, or the new byte itself. Subtracting gives the original back.
apply_delta() {  # file name direction(new|original) expected-sha
  local out="$TMP/delta.out" line
  gzip -dc "$SRC/$2.delta.gz" > "$TMP/delta.in" || return 1
  LC_ALL=C awk -v dir="$3" '
    FNR == 1 { part++ }
    part == 1 { if ($0 !~ /^#/ && NF == 3) { m++; to[m] = $1; from[m] = $2; len[m] = $3 } next }
    part == 2 { for (i = 1; i <= NF; i++) d[nd++] = $i; next }
    { for (i = 1; i <= NF; i++) b[nb++] = $i }
    END {
      if (dir == "new") {
        n = nd
        for (j = 1; j <= m; j++) for (k = 0; k < len[j]; k++) d[to[j]+k] = (d[to[j]+k] + b[from[j]+k]) % 256
        for (i = 0; i < n; i++) o[i] = d[i]
      } else {
        for (j = 1; j <= m; j++) for (k = 0; k < len[j]; k++) { o[from[j]+k] = (b[to[j]+k] - d[to[j]+k] + 256) % 256; n++ }
      }
      for (i = 0; i < n; i++) printf "\\x%02x%s", o[i], (i % 64 == 63 ? "\n" : "")
      print ""
    }' "$SRC/$2.moves" <(od -An -v -tu1 "$TMP/delta.in") <(od -An -v -tu1 "$1") > "$TMP/delta.hex" || return 1
  while IFS= read -r line; do printf '%b' "$line"; done < "$TMP/delta.hex" > "$out"
  [ "$(sha "$out")" = "$4" ] || return 1     # nothing is written unless the result is exactly right
  cp "$1" "$TMP/delta.before" || return 1
  if cat "$out" > "$1" && [ "$(sha "$1")" = "$4" ]; then return 0; fi   # in place, so hardlinks keep working
  cat "$TMP/delta.before" > "$1"; return 1
}

install_level() {  # level file vsize vsha psize psha
  local level="$1" f="$2" vsize="$3" psize="$5" psha="$6"
  if [ -f "$SRC/$level.moves" ]; then apply_delta "$f" "$level" new "$psha"; return; fi
  apply_edits "$f" "$SRC/$level.edits" 3 || { restore_level "$@"; return 1; }
  if [ "$psize" -gt "$vsize" ]; then cat "$SRC/$level.tail" >> "$f"; fi
  if [ "$(sha "$f")" != "$psha" ]; then restore_level "$@"; return 1; fi
}
restore_level() {  # level file vsize vsha psize psha
  local level="$1" f="$2" vsize="$3" vsha="$4"
  if [ -f "$SRC/$level.moves" ]; then apply_delta "$f" "$level" original "$vsha"; return; fi
  truncate -s "$vsize" "$f"
  apply_edits "$f" "$SRC/$level.edits" 2 || return 1
  [ "$(sha "$f")" = "$vsha" ]
}

# ---------------------------------------------------------------------------------------------
# 4) Go through the levels, then the AI files
# ---------------------------------------------------------------------------------------------
case "$MODE" in
  install)   say "Installing" ;;
  uninstall) say "Restoring the original game files" ;;
  status)    say "Status" ;;
esac

done_n=0 skip_n=0 fail_n=0
process() {  # level file vsize vsha psize psha base(game|bays)
  local level="$1" f="$2" vsize="$3" vsha="$4" psize="$5" psha="$6" base="$7" cur state retired
  if [ ! -f "$f" ]; then warn "$level: ${f##*/} not found, skipped"; skip_n=$((skip_n+1)); return 0; fi
  cur="$(sha "$f")"
  if [ "$cur" = "$psha" ]; then state="installed"
  elif [ "$cur" = "$vsha" ]; then state="original"
  elif awk -F'\t' -v l="$level" -v h="$cur" '$1 == l && $3 == h { f = 1 } END { exit !f }' "$HISTORY"; then state="older"
  else state="other"; fi
  if [ "$state" = other ] && [ "$base" = bays ]; then   # a correction to Bay's Overhaul, which isn't there
    info "$level: not needed without Bay's Overhaul"; return 0
  fi
  retired=0   # patched = original: no longer part of the mod, there only to remove older versions
  if [ "$psha" = "$vsha" ]; then
    retired=1
    if [ "$state" = installed ]; then state="retired"; fi
  fi

  case "$MODE:$state" in
    status:installed)    ok "$level: HyperActive Alien installed" ;;
    status:older)        warn "$level: an older HyperActive Alien version (run the installer to update it)" ;;
    status:original)     info "$level: original game file" ;;
    status:retired)      info "$level: original game file (no longer part of HyperActive Alien)" ;;
    install:retired|uninstall:retired) ok "$level: original (no longer part of HyperActive Alien)" ;;
    status:other)        warn "$level: changed by something else (another mod, or a different game version)" ;;
    install:installed)   ok "$level: already installed" ;;
    install:original)
      if [ "$DRY" = 1 ]; then info "$level: would be patched (dry-run)"; return 0; fi
      if install_level "$level" "$f" "$vsize" "$vsha" "$psize" "$psha"; then ok "$level: patched"; done_n=$((done_n+1))
      else warn "$level: patch failed, original restored"; fail_n=$((fail_n+1)); fi ;;
    install:older)  # back to the original first (checked), then the current version
      if [ "$DRY" = 1 ]; then info "$level: older version, would be updated (dry-run)"; return 0; fi
      if ! restore_level "$level" "$f" "$vsize" "$vsha" "$psize" "$psha"; then
        warn "$level: could not remove the older version, use Steam > Verify integrity of game files"; fail_n=$((fail_n+1))
      elif install_level "$level" "$f" "$vsize" "$vsha" "$psize" "$psha"; then
        if [ "$retired" = 1 ]; then ok "$level: original restored (no longer part of HyperActive Alien)"
        else ok "$level: updated"; fi
        done_n=$((done_n+1))
      else warn "$level: update failed, original restored"; fail_n=$((fail_n+1)); fi ;;
    uninstall:installed|uninstall:older)
      if [ "$DRY" = 1 ]; then info "$level: would be restored (dry-run)"; return 0; fi
      if restore_level "$level" "$f" "$vsize" "$vsha" "$psize" "$psha"; then ok "$level: original restored"; done_n=$((done_n+1))
      else warn "$level: restore failed, use Steam > Verify integrity of game files"; fail_n=$((fail_n+1)); fi ;;
    uninstall:original)  ok "$level: already original" ;;
    *:other)
      warn "$level: this ${f##*/} is not the one HyperActive Alien was made for (another mod, or a"
      warn "        different game version). Left untouched."
      skip_n=$((skip_n+1)) ;;
  esac
}

while IFS=$'\t' read -r level vsize vsha psize psha; do
  case "$level" in ''|\#*) continue ;; esac
  process "$level" "$GAME_DIR/DATA/ENV/PRODUCTION/$level/WORLD/COMMANDS.PAK" "$vsize" "$vsha" "$psize" "$psha" game
done < "$SRC/manifest.tsv"
if [ -f "$SRC/ai.tsv" ]; then
  while IFS=$'\t' read -r name path base vsize vsha psize psha; do
    case "$name" in ''|\#*) continue ;; esac
    process "$name" "$GAME_DIR/$path" "$vsize" "$vsha" "$psize" "$psha" "$base"
  done < "$SRC/ai.tsv"
fi

echo
if [ "$MODE" = "status" ]; then exit 0; fi
if [ "$DRY" = 1 ]; then say "Dry run: nothing was changed."; exit 0; fi
if [ "$fail_n" -gt 0 ]; then die "$fail_n file(s) failed. Nothing half-done was left behind; see the messages above."; fi
if [ "$MODE" = "install" ]; then
  say "Done. The Alien is waiting."
  echo "    Uninstall any time with: curl -fsSL https://raw.githubusercontent.com/$REPO/main/install.sh | bash -s -- --uninstall"
  echo "    Steam > Verify integrity of game files also removes it."
  [ "$skip_n" -gt 0 ] && echo "    $skip_n file(s) were skipped; the rest of the mod works without them."
else
  say "Done. The game files are original again."
fi
exit 0
}
