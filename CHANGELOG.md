# Changelog

## Unreleased (0.2.0, beta)

### The Alien

- **Mission 8 (Haven) is left alone again.** Play-testing showed it has story characters and conversations
  everywhere: the injured Taylor and Samuels, survivors, and the bandits at the tram station, whose conversation
  broke with the Alien around. The Alien also never got down anywhere but the station, stayed mute there, and
  hiding it from the bandits took it off the motion tracker. So the mod no longer changes SCI_HUB, and the walk to the Marshal Bureau (Galleria) has no Alien
  either. The rule now: never where story characters are around or talking.
- **You can hear it now.** The Alien's sounds are in a sound bank the game only loads in missions written with an
  Alien, so the new Aliens in Missions 10, 15 and 17 were mute. Each of those missions now loads it alongside its
  own sounds, the same way, and again when the Alien is called, so a save made before installing works too.
  Mission 7 already loaded it.
- **Always a way to lose it.** Many of the mod's stretches were built without the Alien and have few hiding
  lockers, or none, so in a tight spot it could keep finding you. Every Alien the mod brings or wakes up, Mission
  7's included, now gets a breather. After 60 s out of the vents it goes back in through the game's own gentle
  withdraw. It finishes its search first and is forced back after 45 s more. Then it rests in the vents for 60 s
  before it lurks again, as short as the quick vent times the mod was designed with (30–60 s), so it's a breather,
  not a break. A hunt started by the story counts as time out. The breather never brings back an Alien the story
  sent away, and never cancels a hunt the story started.
- **Mission 5 (The Quarantine): it comes back sooner after Dr Kuhlman.** The hospital's Alien runs the game's MILD
  setting, which keeps it in the vents for 17–60 s and well away from you and your objective, so after it took
  Kuhlman it hardly came back before you reached the lift. Once it has taken him it now runs MODERATE (9–40 s,
  closer). The reveal and the scene are untouched. SCI_HOSPITALUPPER is a new level for the installers.
- **Mission 7: the abduction scene plays again.** It also gave up when the survivors sensed the Alien first, and
  the Alien, following you through the vents, crawled right over them before you reached the door. Now only a
  survivor killed beforehand cancels it.
- **Mission 7:** after the abduction scene it still hunts, now until the breather sends it back. Then it lurks on
  the *alert* timer again instead of the mission's HOLD.
- **Mission 10:** no more hunt on the tram platform, a dead end you can't leave until the tram arrives. The Alien
  still lurks there.

### Installers

- **Update in place.** Running the installer over 0.1.0 (or any version listed in `patches/history.tsv`) restores
  the original file, checks it, and applies the current version. `--status` reports older versions.
- **Retired levels.** A level the mod no longer changes stays in the manifest with patched = original (SCI_HUB
  now), so the installer puts the original back over an older version and reports it as *no longer part of
  HyperActive Alien*.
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
- **Mission 15 (The Message):** a new Alien lurks in the Tech Hub vents on the way to the comms tower. (0.1.0 called
  this Mission 16: the stretch ends Mission 15, and Mission 16 starts up in the comms tower.)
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
