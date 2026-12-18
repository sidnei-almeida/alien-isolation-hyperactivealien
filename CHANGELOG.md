# Changelog

## Unreleased (0.1.0, beta)

First public version. In-game play-testing of every stretch is still in progress.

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
