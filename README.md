<p align="center">
  <img src="assets/banner.jpg" alt="HyperActive Alien: an Alien: Isolation mod. Unstoppable, unpredictable, chaotic." width="100%">
</p>

<h1 align="center">HyperActive Alien</h1>

<p align="center">
  <b>The Alien stops taking breaks.</b><br>
  An Alien: Isolation mod that brings the Xenomorph into the stretches of the story where the game quietly lets you walk around safe.
</p>

<p align="center">
  <img alt="Status: beta" src="https://img.shields.io/badge/status-beta-e3c86b">
  <a href="https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/actions/workflows/check.yml"><img alt="Checks" src="https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/actions/workflows/check.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20(Proton)-555">
  <img alt="Game" src="https://img.shields.io/badge/Alien%3A%20Isolation-Steam-171a21">
</p>

<p align="center"><a href="README.pt-BR.md">🇧🇷 Leia em português</a></p>

---

Play Alien: Isolation long enough and you learn its rhythm. Some stretches are the Alien's: the hospital, the
Galleria at night. Then come the errands: restore power at the transit station, wait for a tram, walk
to the comms tower. The Alien isn't scripted to be there, so you just walk. Once you know that, the tension is gone.

**HyperActive Alien takes those breaks away.** In four missions, the Alien gets into the vents
when something happens in the story, lets you hear it, and drops out when it senses you or when the game's own
timer runs out. Before a cutscene it climbs back in and leaves. It's the game's own Alien: same vents, same sounds,
same animations.

**On Nightmare it also gets bolder, in every mission.** It no longer sits in the vents until you make a noise: it
drops in to look around, sets traps, circles behind you, and comes to check when it half-spots you.
[What's new on Nightmare](#a-bolder-alien-on-nightmare).

```bash
# Linux (Steam / Proton)
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1 | iex
```

Both installers find the game on their own (and ask with a folder picker if they can't), check every file by
SHA-256 before and after, and undo themselves just as cleanly. [More below](#installation).

> **Beta.** Every change is generated and checked by tools. The installers are tested end to end on Windows and
> Linux, and on a real Steam/Proton install alongside Bay's Overhaul and other mods. The in-game play-through of
> every stretch is still in progress. If something feels off, please
> [open an issue](https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/issues). Uninstalling takes
> seconds.

## Contents

- [Highlights](#highlights)
- [Where the Alien shows up](#where-the-alien-shows-up)
- [A bolder Alien on Nightmare](#a-bolder-alien-on-nightmare)
- [Design rules](#design-rules)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Playing](#playing)
- [Uninstall](#uninstall)
- [Troubleshooting](#troubleshooting)
- [Compatibility](#compatibility)
- [Building from source](#building-from-source)
- [Credits](#credits)
- [Disclaimer](#disclaimer)
- [License](#license)

## Highlights

- **No more safe errands.** New Alien stretches in Missions 10, 15 and 17, a much more active Alien in
  Mission 7, and in Mission 5 it comes back sooner after taking Dr Kuhlman. The quiet parts of the story are the ones it now visits.
- **A bolder Alien on Nightmare.** Staying quiet no longer means staying safe: it drops from a vent near you now and
  then, waits above one, flanks more, and walks over to check what it half-saw.
- **Feels like the game.** Each Alien is started by a story event (power coming back, a door opening, the station
  shaking) and uses the game's own backstage-alien module, the same one its ambient Alien uses. You hear it in the
  vents with the vanilla spawn sound before anything happens.
- **Never stuck with you.** Every new Alien has a way out: it leaves before scripted scenes, or when the level
  ends, and it's never sent where story characters are around or talking. Cutscenes, conversations and story
  beats play exactly as designed.
- **Always a way to lose it.** Many of these places were built without the Alien in mind and have few lockers, or
  none. So every Alien the mod brings or wakes up gets a breather: after about a minute out of the vents (a minute
  and a half where there are lockers nearby) it climbs back in, and stays there for 40–60 s before it can come out
  again. Get out of sight, keep quiet, and it goes. Not for long, though.
- **Nothing on screen changes.** No new HUD, text, markers or objectives. A viewer can't tell the game is modded
  until the Alien drops out of a vent where it never used to.
- **Plays well with your mods.** It patches five level script files, the Alien's behaviour tree and a few of its
  settings. Bay's Overhaul applies to these Aliens too. Files changed by another mod are detected and left alone.
- **Safe install, clean uninstall.** The data is 62 KB of byte patches, checked by SHA-256 before and after. The
  uninstall restores the original files byte for byte. Files are edited in place, so mod-manager hardlinks keep
  working.
- **Updates in place.** Running the installer again replaces an older version of the mod with the current one.
- **Open and reproducible.** The tools that make the patches are in this repository. `./build.sh` rebuilds
  them from your own game files and gets exactly the published bytes.

## Where the Alien shows up

<p align="center">
  <img src="assets/where.svg" alt="Missions 1 to 19 on a line. Missions 5 and 7: the existing Alien is more active. Missions 10, 15 and 17: new Alien stretches." width="100%">
</p>

| Mission | Where | What happens | Breather | When it leaves |
|---|---|---|---|---|
| **5 · The Quarantine** | Hospital, after Dr Kuhlman's death | The Alien that's already there switches from the hospital's *MILD* setting to the game's *MODERATE* once it has taken Kuhlman. It comes back out of the vents sooner (9–40 s instead of 17–60 s with the recommended tuning) and stops keeping its distance from you and the lift. The reveal and the scene themselves are untouched. | — (the game's own Alien) | With the lift, at the end of the mission |
| **7 · Seegson Synthetics** | Working Joe storage, the abduction scene | The Alien that's already there comes down far more often. The hack in the storage area no longer sends it away; it goes on the game's *alert* timer instead. The scene where it drags off one of the survivors is no longer cancelled when they turn hostile to you or hear the Alien first; only a survivor dying beforehand cancels it, and then it comes out hunting instead. After the scene it **hunts** instead of going straight back into the vents. | 60 s / 60 s | When the mission's own script says so |
| **10 · The Trap** | Seegson Galleria → transit | Gets into the vents once you're sent to the tram, and lurks while you wait for it. | 60 s / 60 s | With the tram ride |
| **15 · The Message** | Lorenz SysTech lobby, the mission's last stretch | Lurks in the vents for the whole walk to the comms tower lift. | 60 s / 60 s | When you take the lift |
| **17 · Desolation** | Spaceflight terminal | Gets into the vents with the first quake as the station falls apart. | 60 s / 60 s | When you leave the area |

**Breather:** how long the Alien can stay out of the vents (dropped in, or hunting) before it's sent back, then how
long it stays in them before it can come out again. Every one of these places has few lockers or none at all (the
Galleria, the Spaceflight terminal, most of Seegson Synthetics), so it's a minute each way. The rest is kept as short as the quick vent times the mod was designed with (30–60 s, where Bay's Overhaul
ships 90–200 s), so it's a breather, not a break. It doesn't break off
mid-search: the game lets it finish what it's doing, and forces it back only after 45 s more. The Mission 10
stretch doesn't hunt any more: the tram platform is a dead end you can't leave until the tram arrives.

### Left alone on purpose

| Missions | Why |
|---|---|
| 1–3 | Before the Alien's first real appearance. Showing it early would waste the best reveal in the game. |
| 5 (San Cristobal, before the hospital) | The build-up to the hospital. The Alien already owns the next missions. |
| 8 (San Cristobal, Galleria) | Story characters everywhere: the injured Taylor and Samuels, survivors, the bandits at the tram station. In play-testing an Alien there broke their scenes and conversations. Versions before 0.2.0's final one changed it; the installer puts it back. |
| 9 (LV-426) | A self-contained sequence somewhere else. |
| 11–14 (until the nest) | In the story the Alien has just been flushed off the station. Bringing it back early would spoil what you find in the reactor. |
| 15 (the Anesidora) | A ship interior without the vent network the backstage Alien needs. The walk to the comms tower that ends this mission has an Alien (see above). |
| All the others | The vanilla game already gives the Alien that ground. |

## A bolder Alien on Nightmare

These are in every mission with an Alien, on **Nightmare** only. They are built from the game's own behaviours, and
they never run while the story holds the Alien in the vents.

| What it does | When |
|---|---|
| **Drops in to look around** | While it patrols the vents 5–14 m from you, it sometimes comes down from a vent beside or behind you, looks around for a few seconds and climbs back. If it senses you while it's down, it attacks. At most once every two minutes. |
| **Sets a trap** | On about a third of its stays in the vents it waits above one, for as long as a normal stay. The game only did this after you drove it off. |
| **Comes to check** | When it half-spots you from 6–16 m, it hisses, walks slowly to where it sensed you and looks around. The original stops at the hiss. |
| **Flanks more** | It goes round through the vents to come out behind you 60% of the time instead of 20%. |

Traps and flanking still unlock as the Alien learns from you, the way the game does it.

**On every difficulty**, where the Alien is on the game's *alert* setting (Mission 6, and most of the stretches above),
it comes down by itself after 60–120 s in the vents instead of 200–400 s, and stays within 30 m of you up there
instead of 35 m.

**With Bay's Overhaul, on Nightmare**, it searches closer to you: Bay's adds 5 m to the distance it keeps while it
searches the floor, and this takes that back to the game's own (0–21 m, then 0–16 m on alert). Bay's wider search
area stays.

## Design rules

The goal was never "more spawns". It was an Alien that seems to have been there all along. Every spot follows
the same rules:

1. **Started by the story, not by a timer.** Power comes back, a door opens, the station quakes, and *then* it's in
   the vents. Cause and effect, the same way the game introduces it.
2. **Heard before seen.** It always arrives backstage (in the vents) with the game's own spawn sound. You get
   the warning the game always gives.
3. **The game's rules decide when it drops in.** If it hears or senses you it comes down. Otherwise the game's own
   alert timer (60–120 s here, 200–400 s in vanilla and Bay's Overhaul) brings it out by itself. On Nightmare it may
   also drop in for a quick look when it's close. Nothing is forced on a schedule.
4. **Always an exit.** Before scripted scenes it withdraws through the game's own withdraw logic, and nothing
   survives a level change. It never sits in a cutscene or a story conversation, and it's never sent where story
   characters are around or talking. Mission 7 is the game's own exception: there the Alien and the survivors it
   takes are a scene the game wrote.
5. **Always a way to lose it.** A place the game never sent the Alien to may have nowhere to hide. So it never
   camps: after its time out of the vents (the breather above) it goes back in through the same withdraw the game's
   own scripts use, rests, and only then returns to lurking. Hide and stay quiet, and you get your breath back.
6. **Hidden tuning only.** No change you can see on screen. The UI stays exactly vanilla.

## How it works

<p align="center">
  <img src="assets/how-it-works.svg" alt="Story moment, then lurk in the vents, drop in, hunt, back into the vents after a minute out, and leave before scripted scenes or at the end of the level" width="100%">
</p>

Alien: Isolation runs its level logic from a node graph stored in
`DATA/ENV/PRODUCTION/<LEVEL>/WORLD/COMMANDS.PAK`: composites (story missions, ambient scripts, archetypes) made of
entities wired together by links. The game already ships a complete "backstage Alien" archetype,
`ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION`. It spawns the Xenomorph in the vents, runs player detection and
applies the BACKSTAGEALERT or BACKSTAGEHOLD AI configs. It also handles withdraw, despawn and the spawn sound.

HyperActive Alien uses it in two ways:

- **New Aliens (Missions 10, 15, 17).** One instance of that archetype is added to the story mission's
  composite, at a spawn point the level's own ambient script already uses. Existing story events are wired to its
  inputs: `activate` (lurk), `CancelWithdraw` (hunt) and `withdraw_despawn` (leave). The story's own events also
  load the game's `Alien` sound bank, the way missions written with an Alien do. Without it the Alien is mute.
- **Mission 5.** One `NPC_AlienConfig` (*MODERATE*, a config the level already names) is added to
  `M09_GET_INTO_HOSPITAL`. The bind that already sends the Alien into the vent with Kuhlman fires it.
- **Mission 7.** Five existing links in `M11_SAVING_KANE` are retargeted to different inputs of the Alien that's
  already there (24 bytes in place).
- **The breather, on all four.** Two of the game's `TriggerDelay` timers per Alien. The archetype's
  `exited_backstage` output (or a hunt starting) starts the first, and `entered_backstage` stops it. When it runs out
  it calls `withdraw_hide`, the gentle withdraw: the Alien finishes its search, and is forced back only after 45 s
  more. That also starts the second timer, which calls `unhide` to put the Alien back on its normal backstage
  behaviour. Anything in the story that sends the Alien away (despawn, deactivate) or brings it out itself (hunt,
  restore) cancels whatever is pending. So the breather never brings back an Alien the story removed, and never
  undoes a hunt the story started.

**The Alien's AI files** are in `DATA/BINARY_BEHAVIOR` (the behaviour tree) and `DATA/ALIENCONFIGS`. The new moves are
extra branches in the tree, made only of nodes the game already has, and each one starts by checking for Nightmare.

In the level scripts, the new tables are appended at the end of the file and the edited composite's header is repointed to them.
Everything else in those files stays byte for byte the same: per level, 14–34 bytes change, plus 1–23 KB appended.

Every result is checked by `tools/validate.py`: tables stay sorted and unique, the composite-instance ranges stay
contiguous, no link points to an entity that doesn't exist, and only the intended composites change. The format
notes, the Alien module's inputs and every edit are documented in
**[docs/REVERSE-ENGINEERING.md](docs/REVERSE-ENGINEERING.md)**.

## Requirements

- **Alien: Isolation on Steam** (Windows, or Linux through Proton). The installer patches only files that are
  byte-identical to the final Steam release. Other stores may work if their files are identical: point the
  installer at the folder and it will tell you.
- **Linux:** bash, coreutils and curl, which every desktop distribution already has. For the graphical folder
  picker you also need zenity or kdialog; without them the installer asks in the terminal.
- **Windows:** Windows 10 or 11, with the built-in Windows PowerShell 5.1 or PowerShell 7.
- **Optional, recommended:** [Bay's Alien Isolation Overhaul](https://www.nexusmods.com/alienisolation/mods/16).
  HyperActive Alien was designed on top of it.

## Installation

Close the game first. The installers refuse to run while it's open.

### Linux (Steam / Proton)

```bash
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash
```

Options go after `bash -s --`:

```bash
# the game is somewhere unusual
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --game-dir "/mnt/games/SteamLibrary/steamapps/common/Alien Isolation"

# see what is installed, change nothing
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --status

# show what would happen, change nothing
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --dry-run
```

### Windows (PowerShell)

Open **PowerShell** (Start menu → type `PowerShell` → Enter) and paste:

```powershell
irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1 | iex
```

With options:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -GameDir 'D:\SteamLibrary\steamapps\common\Alien Isolation'
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -Status
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -DryRun
```

### What the installers do

1. **Find the game.** They look for `AI.exe` in every Steam library: the Steam registry keys and
   `libraryfolders.vdf` on Windows, and the native, Flatpak and Snap Steam folders plus `libraryfolders.vdf` on
   Linux. If the game isn't there, **a folder picker opens**: the standard folder dialog on Windows, zenity or
   kdialog on Linux, or a prompt in the terminal. You can pick the game folder or `AI.exe` itself.
2. **Get the patch data**, 65 KB from this repository. When run from a clone or a downloaded ZIP, they use the
   bundled `patches/` folder and need no internet.
3. **Check each of the six level files** (`COMMANDS.PAK` of SCI_HOSPITALUPPER, SCI_ANDROIDLAB, SCI_HUB,
   HAB_SHOPPINGCENTRE, TECH_HUB and HAB_AIRPORT) by SHA-256:
   - **original:** patched in place, then checked again. If the result isn't exactly right, the original is put
     back and the level is reported.
   - **already HyperActive:** left as is.
   - **an older HyperActive version:** put back to the original (checked by SHA-256), then patched with the
     current one. `patches/history.tsv` lists the older versions it recognises. SCI_HUB (Mission 8) is no longer
     part of the mod: there an older version is just put back to the original.
   - **anything else** (another mod, another game version): **not touched**, with a warning. The other levels
     still install.
4. **Do the same for five AI files**: the behaviour tree (`BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`), three Alien
   settings (`ALIENCONFIGS/BACKSTAGEALERT`, `BACKSTAGEHOLD` and `BACKSTAGEHOLD_MILD`) and, only if Bay's Overhaul is
   installed, its Nightmare settings (`DIFFICULTYSETTINGS/IRON.BML`).
5. **Nothing else.** No DLLs, no ASI loader, no new files, no backup copies left behind. The patch itself
   carries the original bytes for the uninstall.

### Manual install (offline)

Download this repository (**Code → Download ZIP**), extract it, and run the installer from that folder:

```bash
./install.sh                                           # Linux
```

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1  # Windows
```

The patch format is plain text plus raw bytes ([documented here](docs/REVERSE-ENGINEERING.md#patch-format)), so
the level patches can also be applied with any hex editor.

## Playing

There is nothing to configure. Play as usual. Each Alien turns up when the story reaches its moment.

- **The cue is the sound.** Every new Alien arrives in the vents with the game's backstage spawn sound. After
  that, the usual rules apply: the motion tracker, noise, hiding.
- **Quickest way to see it:** *Load Game* → the start of **Mission 10 (The Trap)**. Once Waits and Marlow are
  done talking and you're sent to the tram, the Alien gets into the Galleria vents: listen.
- **Can't shake it?** Break line of sight and keep quiet. After its time out of the vents it climbs back in and
  stays there for about a minute. That's your window to move on, so use it.
- **Saves.** The mod doesn't touch save files. Changes start at their story moment, so a save made in the middle
  of a stretch may start that stretch without the new Alien. The next stretch works normally.

## Uninstall

```bash
# Linux
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --uninstall
```

```powershell
# Windows
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -Uninstall
```

The files go back to the original (Bay's Overhaul's Nightmare file back to Bay's), byte for byte, checked by SHA-256. Steam's **Verify integrity of game
files** also removes the mod. Keep in mind it also reverts every other mod that changed game files.

## Troubleshooting

| Message or problem | What to do |
|---|---|
| *Alien: Isolation was not found in your Steam libraries* | Pick the folder in the dialog, or pass `--game-dir` / `-GameDir`. |
| *Alien: Isolation is running* | Close the game (on Linux, wait for Proton to exit) and run it again. |
| *this COMMANDS.PAK* (or *.BML*) *is not the one HyperActive Alien was made for* | Another mod changed that file, or the game files differ from Steam's. Remove the other mod or verify the game files, then install again. The rest works regardless. |
| *IRON: not needed without Bay's Overhaul* | Nothing is wrong: that file is only a correction to Bay's. |
| You installed or updated Bay's Overhaul after this mod | Its files replaced some of these. Run the installer again. |
| *patch failed, original restored* / access denied (Windows) | The file couldn't be written. Run PowerShell as administrator if the game is under `Program Files`. |
| The Alien never shows up | Run with `--status` / `-Status` to confirm the five levels say *installed* (SCI_HUB says *original*: Mission 8 is no longer part of the mod). Remember the stretch starts at its story moment, and a mid-stretch save may skip it. |
| The game updated or Steam verified the files | The mod is gone along with the changes. Run the installer again. |
| *an older HyperActive Alien version* (status) | Run the installer again: it updates those levels in place. |
| Windows: *running scripts is disabled* | That only affects running a downloaded `.ps1` file. Use the `irm … \| iex` line, or `powershell -ExecutionPolicy Bypass -File .\install.ps1`. |

## Compatibility

- **Bay's Overhaul:** compatible, and the recommended pairing. Bay's sets the Alien's numbers, HyperActive changes
  *where and when* it shows up and adds moves on Nightmare. They share four settings files; the changes there are
  listed [above](#a-bolder-alien-on-nightmare).
- **Mods that replace the Alien's behaviour tree** (`BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`, Real Xeno for example)
  conflict with the Nightmare moves. The installer detects it and leaves that file alone; the rest installs.
- **Mods that replace `COMMANDS.PAK`** of SCI_ANDROIDLAB, SCI_HUB, HAB_SHOPPINGCENTRE, TECH_HUB or HAB_AIRPORT
  (for example, other Alien spawn mods) conflict on that level. The installer detects it and skips that level.
- **Graphics, texture, HUD, subtitle, camera, input and ASI mods**
  ([CameraAlien](https://github.com/sidnei-almeida/alien-isolation-cameraalien),
  [VozAlien](https://github.com/sidnei-almeida/alien-isolation-vozalien),
  [QuickTurn](https://www.nexusmods.com/alienisolation/mods/187), ...) don't overlap at all.
- **Mod managers (Vortex and others):** these level scripts aren't part of most mods, and the files are
  edited in place, so existing hardlink deployments are untouched. If a manager later deploys its own copy of one
  of these files, run the installer again.
- **Difficulty and DLC:** the mission changes are on all difficulties, the new moves on Nightmare. The DLC levels aren't
  touched, but they use the same AI files, so the Alien's changes should reach them too (not tested).

## Building from source

The published patches can be rebuilt from your own copy of the game. The game files are only read.

```bash
git clone https://github.com/sidnei-almeida/alien-isolation-hyperactivealien.git
cd alien-isolation-hyperactivealien
export CATHODELIB_INFO_DAT=/path/to/CathodeLib/CathodeLib/Resources/info.dat   # entity names, see below
./build.sh                 # regenerates patches/ and checks them; prints "patches unchanged" on a match
tools/selftest.sh          # install.sh end to end against a fake game
pwsh tools/selftest.ps1    # install.ps1 end to end against a fake game
```

`COMMANDS.PAK` stores only 4-byte hashes, not names. The names come from `Resources/info.dat` in
[CathodeLib](https://github.com/MattFiler/CathodeLib), and parsed tables are cached in `tools/.cache/`.

| Path | What it is |
|---|---|
| `patches/` | What the installers apply: `manifest.tsv` (sizes and SHA-256 of each file before and after), `<LEVEL>.edits`, `<LEVEL>.tail`, and `history.tsv` (older versions they can update). `ai.tsv` and its `.edits`, `.moves` and `.delta.gz` are the AI files |
| `tools/hyperactive.py` | The plan: which Alien goes where, which story events start, send out and withdraw it, and each one's breather |
| `tools/m09.py` | Mission 5: the Alien's config after Kuhlman |
| `tools/m11.py` | The five Mission 7 link retargets |
| `tools/behaviour.py`, `tools/aifiles.py` | The Nightmare moves, and all AI file changes with their patches |
| `tools/bmlfile.py` | BML (binary XML) reader and writer |
| `tools/pakedit.py` | Adds entities, parameters and links to a composite by appending tables |
| `tools/pak2.py`, `tools/sg.py` | `COMMANDS.PAK` reader, ShortGuid hash |
| `tools/validate.py` | Structural checks on a patched file |
| `tools/build.py`, `tools/make_patches.py`, `tools/check_patches.py` | Build pipeline and patch-format checks |
| `tools/escape.py` | Measures each stretch against the game's own Alien areas: distance to lockers and vents, room on the navmesh |
| `tools/world.py`, `tools/navmesh.py` | World positions of entities (transforms composed up the composite tree), and the level's Detour navmesh |
| `tools/graph.py`, `dumpcomp.py`, `inlinks.py`, `alienscan.py`, `ambgate.py` | Research tools: dump a composite, list links, find Aliens and ambient gates |
| `tools/selftest.sh`, `tools/selftest.ps1`, `tools/make_fixture.py` | Installer tests on synthetic data, run by CI on Linux and Windows |

## Credits

- **Matt Filer**: [CathodeLib](https://github.com/MattFiler/CathodeLib) and
  [OpenCAGE](https://github.com/MattFiler/OpenCAGE) (MIT). Years of reverse engineering of the Cathode engine
  made `COMMANDS.PAK` readable at all. HyperActive Alien has its own small reader and writer, and uses
  CathodeLib's name tables when rebuilding.
- [**Bay's Alien Isolation Overhaul**](https://www.nexusmods.com/alienisolation/mods/16): the Alien tuning this
  mod was designed around.
- [**Prepare to die all time**](https://www.nexusmods.com/alienisolation/mods/30): the idea that started this,
  that the Alien should turn up where the game lets you relax.
- **Real Xeno** by Elusive62: the ideas of the drop, the trap, the flanking and the slow approach. This is a separate
  implementation and has none of its files.
- Sister mods: [CameraAlien](https://github.com/sidnei-almeida/alien-isolation-cameraalien) (gamepad camera) and
  [VozAlien](https://github.com/sidnei-almeida/alien-isolation-vozalien) (the Alien hears your microphone).

## Disclaimer

HyperActive Alien is an unofficial fan modification. It is not affiliated with or endorsed by SEGA, Creative
Assembly or 20th Century Studios. Alien: Isolation and all related marks belong to their respective owners. No
game files are distributed: the patches are 65 KB of edits to level scripts and AI files, applied to your own copy.

## License

[MIT](LICENSE) © 2026 Sidnei Alves de Almeida
