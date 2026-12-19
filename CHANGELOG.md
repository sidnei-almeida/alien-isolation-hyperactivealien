# Changelog

## Unreleased (0.2.0, beta)

### The Alien

- **You can hear it now.** The Alien's sounds are in a sound bank the game only loads in missions written with an
  Alien, so the new Aliens in Missions 8, 10, 16 and 17 were mute. Each of those missions now loads it alongside
  its own sounds, the same way. Mission 7 already did.
- **Always a way to lose it.** Many of the mod's stretches were built without the Alien and have few hiding
  lockers, or none, so in a tight spot it could keep finding you. Every Alien the mod brings or wakes up, Mission
  7's included, now gets a breather. After 60 s out of the vents (90 s at the San Cristobal transit, which has
  lockers nearby) it goes back in through the game's own gentle withdraw. It finishes its search first and is forced
  back after 45 s more. Then it rests in the vents for 60 s (40 s) before it lurks again, as short as the quick
  vent times the mod was designed with (30–60 s), so it's a breather, not a break. A hunt started by the story counts as
  time out. The breather never brings back an Alien the story sent away, and never cancels a hunt the story started.
- **Mission 7:** after the abduction scene it still hunts, now until the breather sends it back. Then it lurks on
  the *alert* timer again instead of the mission's HOLD.
- **Mission 8 (San Cristobal):** play-testing showed the Alien never got down around the transit control, and it
  left at the station, so it never showed up. Now it arrives hunting when the transit line powers up and hunts
  again back at the tram station as the armed survivors turn up. It stays until the tram ride. It no longer exists
  before the line powers up, so it never meets the injured Taylor on the station platform; the game removes her at
  that same moment.
- **Mission 8, the bandits at the tram station:** the next play-test had the Alien kill all four before you ever
  met them (they wait out of sight until you call the tram). Now it slips into the vents as you get back to the
  station, lurks again once you call the tram and they come in, and hunts when they open fire or pull back.
- **Mission 8, Seegson Galleria:** the walk to the Marshal Bureau no longer has an Alien.
- **Mission 10:** no more hunt on the tram platform, a dead end you can't leave until the tram arrives. The Alien
  still lurks there.

### Installers

- **Update in place.** Running the installer over 0.1.0 (or any version listed in `patches/history.tsv`) restores
  the original file, checks it, and applies the current version. `--status` reports older versions.
- `.edits` files can now carry bytes an older version changed (original = new), so restoring always gets back to
  the original.

### Tools

- `tools/escape.py` compares each stretch with the game's own Alien areas: distance to lockers and player vents,
  and room on the navmesh. It uses `tools/world.py` (world positions) and `tools/navmesh.py` (Detour navmesh).
- `tools/build.py` and `tools/make_patches.py --keep` carry older versions forward. `tools/validate.py` accepts
  links the original file already has, even when they point at an entity that doesn't exist.

## 0.1.0 (beta) · 2026-12-18

First public version, on `main` (no GitHub release).

### The Alien

- **Mission 7 (Seegson Synthetics):** the Alien already in the Working Joe storage area comes down far more often.
  The hack there puts it on the game's alert timer instead of sending it away. The scene where it drags off a
  survivor is no longer cancelled when they turn hostile, and if they're already dead it comes out hunting instead.
  After the scene it keeps hunting.
- **Mission 8 (Haven), San Cristobal transit:** a new Alien gets into the vents when backup power comes on, hunts
  when the transit line powers up, and leaves before the armed survivors at the station.
- **Mission 8 (Haven), Seegson Galleria:** a new Alien lurks in the vents on the walk to the Marshal Bureau and
  leaves close to it.
- **Mission 10 (The Trap):** a new Alien gets into the vents on the way to the tram and hunts once you reach the
  transit station.
- **Mission 16 (Transmission):** a new Alien lurks in the Tech Hub vents on the way to the comms tower.
- **Mission 17 (Desolation):** a new Alien gets into the Spaceflight terminal vents with the first quake.
- Every new Alien is the game's own backstage-alien module (BACKSTAGEPLAYERDETECTION) with the vanilla spawn
  sound and the BACKSTAGEALERT config. No visible change to the HUD or UI.

### Installers

- One-line installers for Linux (`install.sh`) and Windows (`install.ps1`). They find the game in every Steam
  library, open a folder picker if it isn't found, and accept the game folder or `AI.exe`.
- Byte patches checked by SHA-256 before and after. Files changed by other mods are left alone. Edits are made in
  place, so hardlinks survive. Includes `--status`, `--dry-run` and `--uninstall` (byte-for-byte restore).
- CI tests both installers end to end against a synthetic game on Linux (bash, PowerShell 7) and Windows
  (Windows PowerShell 5.1, PowerShell 7).

### Tools

- `COMMANDS.PAK` reader, append-based entity and link writer, structural validator, and a reproducible build
  (`./build.sh`) that regenerates the published patches from your own game files.
