# Reverse engineering notes

[🇧🇷 Leia em português](REVERSE-ENGINEERING.pt-BR.md)

How HyperActive Alien changes Alien: Isolation's level scripts, and what had to be worked out to do it safely.
Everything here was checked against the final Steam release. Offsets are in bytes and values little-endian unless
noted. Names come from [CathodeLib](https://github.com/MattFiler/CathodeLib)'s `info.dat`. The file itself stores
only hashes.

- [Where level logic lives](#where-level-logic-lives)
- [ShortGuid](#shortguid)
- [COMMANDS.PAK layout](#commandspak-layout)
- [Ordering rules the game relies on](#ordering-rules-the-game-relies-on)
- [The backstage Alien archetype](#the-backstage-alien-archetype)
- [Ambient Aliens and why some stretches have none](#ambient-aliens-and-why-some-stretches-have-none)
- [Adding an entity without a full re-serializer](#adding-an-entity-without-a-full-re-serializer)
- [Mission 5: a config after Kuhlman](#mission-5-a-config-after-kuhlman)
- [Mission 7: five link retargets](#mission-7-five-link-retargets)
- [The new Aliens](#the-new-aliens)
- [The Alien's sound](#the-aliens-sound)
- [The breather](#the-breather)
- [The behaviour tree](#the-behaviour-tree)
- [Patch format](#patch-format)
- [Internal mission names](#internal-mission-names)

## Where level logic lives

Each level has a `DATA/ENV/PRODUCTION/<LEVEL>/WORLD/COMMANDS.PAK`, written by Cathode, the game's engine. It holds
a graph of **composites**: story missions such as `SCRIPT_STORYMISSION\M12_TASK_FOR_WAIT\M12_PART_01\M12_PT01`,
ambient scripts, and reusable **archetypes** such as `ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION`. A composite
contains entities:

- **function entities**, instances of a built-in node type (`LogicGate`, `TriggerSimple`, `XENOMORPH_NPC`, …) or of
  another composite;
- **variables**, the composite's inputs and outputs;
- **proxies** and **aliases**, references into other composites.

Entities have **parameters** (typed values) and **links**: "when entity A fires pin X, call pin Y of entity B".
Most of the game's mission logic is this graph.

## ShortGuid

Every id in the file (entity ids, pin names, parameter names, type names) is a 4-byte ShortGuid of a string:

```python
def short_guid(name: str) -> bytes:
    h = sha1(name.encode()).digest()
    words = b''.join(h[i:i+4][::-1] for i in range(0, 16, 4))   # first 4 words, each byte-reversed
    return sha1(words.hex().upper().encode()).digest()[:4]      # file byte order
```

Our tools print ids as the little-endian u32 in hex, prefixed with `#`. For example, `#4f5d31b8` is
`CancelWithdraw`. Entity ids are not hashes of their names. They are arbitrary, so names have to come from
CathodeLib's table.

## COMMANDS.PAK layout

```
0x00  3 × guid        entry points
0x0C  u32 ×4          parameter table offset/4, parameter count, composite table offset/4, composite count
...   composite data  (tables of every composite, in no particular order)
...   parameter table (offsets of every typed value)
end   composite table (offset/4 of every composite record)
```

All offsets are file offsets divided by 4, and everything is 4-byte aligned. A **composite record** starting at file
offset `rec`:

| Offset | Content |
|---|---|
| `rec+0` | u32 0 |
| `rec+4` | low 24 bits: offset/4 of the composite header. The name, NUL-terminated, starts 4 bytes into the header |
| `rec+8` | pair 0 (header) |
| `rec+16` | composite guid |
| `rec+20 + 8·(k−1)` | pair *k* = (offset/4, count) for k = 1…11: CONNECTIONS, PARAMETERS, ALIASES, ALIAS_HASH, VARIABLES, PROXIES, FUNCTIONS, RESOURCES, CAGEANIM, TRIGSEQ, UNUSED |
| `rec+108` | (first, last+1): range of composite instances inside FUNCTIONS |

Table entries:

| Table | Entry | Points to |
|---|---|---|
| CONNECTIONS | 12 bytes: entity, offset/4, count | link records of 16 bytes: link id, source pin, target pin, target entity |
| PARAMETERS | 12 bytes: entity, offset/4, count | refs of 8 bytes: parameter name, value offset/4 |
| FUNCTIONS | 8 bytes: entity, node-type guid or composite guid | |
| VARIABLES | 12 bytes: entity, type, name | the name is the pin that links to or from an instance of the composite use |
| PROXIES | 20 bytes | |

A value is a type guid followed by its data. For example, a bool is `f00b7696` followed by a u32.

One behaviour worth knowing: a parameter named after one of an entity's **methods** with a float value (for
example `activate = 2.0` or `trigger = 0.01`) makes the game call that method by itself, that many seconds after
the level loads. Zero means no call. The vanilla scripts use this a lot for setup.

## Ordering rules the game relies on

Checked across the files we edit:

- CONNECTIONS and PARAMETERS entries are **sorted by entity id** (as u32) and unique.
- A parameter's refs are **sorted by name id** (as u32).
- FUNCTIONS is not sorted, but **instances of other composites are contiguous**. Their index range
  `[first, last+1)` is stored at `rec+108`. Single-entity composites show `(0, 0)`.

`tools/validate.py` asserts all of these on every patched composite, plus "no link targets an entity that doesn't
exist".

## The backstage Alien archetype

`ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION` is the module the game uses for an Alien that lives in the vents.

Inputs:

| Pin | Id | What it does |
|---|---|---|
| `activate` | | spawns the Alien (once, until it despawns) |
| `deactivate` | | despawns it immediately |
| `withdraw_despawn` | `#0a482273` | permanent withdraw for 45 s, then despawn |
| `withdraw_hide` | | permanent withdraw that lets a running search finish (forced after 45 s); once in the vents it stays there, off the motion tracker |
| `force_withdraw_hide` | `#dd94d07f` | the same, forced at once |
| `unhide` | | ends a hide: back to the normal backstage behaviour, with the HOLD or ALERT config per `use_backstage_hold` |
| `CancelWithdraw` | `#4f5d31b8` | MODERATE config: leaves the vents and hunts |
| `RestoreWithdraw` | `#b41b7956` | back to the withdraw behaviour |
| `SetBackstageAlert` | `#ea4dceb8` | applies the BACKSTAGEALERT config |

Parameters:

| Parameter | Id | Default |
|---|---|---|
| `use_backstage_hold` | `#a4be3e76` | false |
| `use_tactical_pos` | `#b734b368` | false |
| `Force_Spawn_Sound` | `#180c9f8e` | false; when true it plays `Play_ALIEN_BackstageSpawn` on spawn |
| `spawn_positions` | `#09fe4a55` | |

Outputs: `activated` (on `finished_spawning`), `deactivated`, `entered_backstage`, `exited_backstage` and the
sweep events. `entered_backstage` and `exited_backstage` come from an `NPC_navmesh_type_monitor` that watches whether
the Alien is on the vent navmesh. `CancelWithdraw` switches that monitor off (so the pair goes quiet while it hunts);
the `withdraw_hide` family switches it back on.

Inside it, `BackstageAlien` (a `XENOMORPH_NPC`) has `force_backstage_on_respawn = true` and position 0. The Alien
therefore spawns **in the vents, at the position of the archetype instance**. After spawning, a `LogicGate` on
`use_backstage_hold` applies one of two AI configs:

- **BACKSTAGEHOLD**: `role_timeout = -1`. It never leaves the vents by itself.
- **BACKSTAGEALERT**: `role_timeout` 200–400 s (60–120 s with the mod). If nothing draws it out, it drops out by itself after that.
  The value is the same in vanilla and in Bay's Overhaul.

HyperActive Alien leaves `use_backstage_hold` at its default (false), so its Aliens use BACKSTAGEALERT.

## Ambient Aliens and why some stretches have none

The roaming "ambient" Alien lives in `SCRIPT_AMBIENTMISSION\<LEVEL>\AMBIENTMISSION_01\AMB_01_SCRIPT`. It only runs
when **no story mission is active on that level** (a `MissionSelect` plus a `LogicAll` reset). It is also gated on
the internal mission number: typically enabled when `MissionNumber ≥ 9.1` and (`< 15.1` or `≥ 26.1`). HAB_AIRPORT
uses `< 12.1`, and TECH_HUB uses `≤ 15.1`.

So while a story mission runs on a level, its ambient Alien is off. Unless that mission brings its own Alien,
nothing hunts you. That is the gap HyperActive Alien fills. It reuses the **position** of the ambient script's
spawn point, a place the level designers already set up for a backstage Alien.

## Adding an entity without a full re-serializer

A full rewrite of `COMMANDS.PAK` would touch millions of bytes. HyperActive Alien changes one composite at a time
and **appends** instead (`tools/pakedit.py`):

1. Copy the composite's FUNCTIONS table, insert the new instance at index `last+1` of the composite-instance range,
   and set `rec+108` to `(first, last+2)`.
2. Build a new PARAMETERS table: the old entries plus the new entity's refs (sorted by name), all entries sorted by
   entity id.
3. For every entity that gets a new link, write a new array with its old link records plus the new ones. Then build
   a new CONNECTIONS table that points the other entities at their old arrays, sorted by entity id.
4. Append all of it at the end of the file and repoint pairs 1, 2 and 7 of the composite record.

The old tables stay where they were, unreferenced. Nothing else in the file moves, so every other offset stays
valid. New entity and link ids are deterministic (`sha1("hyperactive-alien/<LEVEL>/<n>")[:4]`), and new entity
ids are checked for collisions against every id in the file. Running the build twice gives identical bytes.

Each new Alien is one `BACKSTAGEPLAYERDETECTION` instance with two parameters: `position` (shared with the ambient
script's spawn point) and `Force_Spawn_Sound = true` (shared with an existing true bool). It also gets links from
existing story entities to its `activate`, `CancelWithdraw` and `withdraw_despawn` pins.

## Mission 5: a config after Kuhlman

The hospital (`SCI_HOSPITALUPPER`, `M09_GET_INTO_HOSPITAL\M09_PART_02\M09_PT02`) uses a plain `Xenomorph_NPC_1`,
not the backstage archetype. `NPC_AlienConfig_1` gives it `MILD` at spawn, and `NPC_AlienConfig_3`/`_4` give it
`MILD` again after a checkpoint. With the recommended tuning, `MILD` keeps it in the vents for 17–60 s
(`Vent_Attract_Time`) and 8–29 m from you and 12–29 m from the objective. After Kuhlman the objective is the lift,
so it hardly came back. `MODERATE` (template `DEFAULT`): 9–40 s, 0–21 m and 8–21 m.

`Dr_Kuhlman_death_scene.kill_kuhlman` → `TriggerBindCharacter_8` (bound to the Alien) → `Logic_Vent_Entrance_1.exit`
takes it into the vent with Kuhlman. `tools/m09.py` adds one `NPC_AlienConfig` and its `VariableString`
(`MODERATE`, a string value the file already has) and one more output of that bind. The mission ends at the lift
(`Logic_LiftUseLeavingNow` → `MissionComplete`, achievement `Mission5`).

## Mission 7: five link retargets

In `SCRIPT_STORYMISSION\M11_SAVING_KANE\M11_PART_01\M11_PT01` (SCI_ANDROIDLAB), the mission's existing
`BackstagePlayerDetection_1` was mostly held back. Five link records are changed in place (same size, 24 bytes in
all):

| # | Link (source → target) | Was | Now | Effect |
|---|---|---|---|---|
| E1 | `CMD_GoTo_1.succeeded` → `BackstagePlayerDetection_1` | `RestoreWithdraw` | `CancelWithdraw` | after the abduction scene it hunts instead of going back to the vents (until the breather sends it back) |
| E2 | `HAM_PLAYER.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | survivors turning hostile no longer cancels the scene. `Alerted` already had this exact link, so the new one is a harmless duplicate |
| E3 | `Hacking_Standalone_1` → `BackstagePlayerDetection_1` | `withdraw_despawn` | `SetBackstageAlert` | the hack no longer sends it away; it goes on the alert timer |
| E4 | `VariableBool_scene_started.on_disallowed` → … | `HUMANS_UNAVAILABLE.set_true` | `BackstagePlayerDetection_1.CancelWithdraw` | if the survivors are already dead, it comes out hunting |
| E5 | `HAM_ALIEN.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | survivors sensing the Alien first no longer cancels the scene either. It follows you through the vents, and play-testing (0.2.0 beta) had it crawl right over them before you reached the door. `Alerted` already had this link too |

The scene needs, in order: the survivors spawned (`PlayerTriggerBox_37` → `SPAWN_HUMANS`); you crossing one of the
two doorways (`PlayerTriggerBox_Trigger_Scene_alien`, `PlayerTriggerBox_31`, a `LogicOnce`); the Alien spawned
(`TriggerBindCharacter_62` binds it); `HUMANS_UNAVAILABLE` still false; then `ZONE_ALIEN_SCENE` loads and
`Grunt_NPC_Pistol_2` holsters his gun (`CMD_HolsterWeapon_1.success` → `Scene_1.start`). A survivor killed before
that still cancels it for good (`LogicCounter_2` → `VariableBool_scene_started`), and then E4 sends the Alien out.

### The guards who freeze on the balcony (E6)

A bug of the original game, reported since 2014. In the storage racks (`Scene_3`), the Alien takes one of three
survivors (`Grunt_NPC_Pistol_civ1`) and the other two (`cv4`, `cv5`) sometimes stand frozen for good. The scene is
19.400 s long, but its `end` key is at 19.367 s, and `end` → `Zone_4.request_unload` unloads the zone holding the
scene itself. The likely cause: when the zone is gone before those last 33 ms have played (one frame at 30 fps, two
at 60, three at 100), the two are never released from their `CMD_PlayAnimation` (`override_all_ai`).

`tools/m11.py` fires the same link from `Scene_3.animation_finished` instead (4 bytes, same size). The original
already uses that output, for `CollisionBarrier_1.disable`. The orders that wake the two up still follow the unload
(`Zone_4.on_unloaded` → `LogicOnce_15`). Confirmed in play-testing.

## The new Aliens

| Level | Story composite | Spawn position from | Lurk (`activate`) | Hunt (`activate` + `CancelWithdraw`) | Leave (`withdraw_despawn`) |
|---|---|---|---|---|---|
| HAB_SHOPPINGCENTRE | `M14_MARLOW_INVESTIGATION\M14_PART_01\M14_PT01` | ambient `BackstagePlayerDetection` | `GetToTransit.on_delay_finished` | | |
| TECH_HUB | `M29_PLAN_B\M29_PART_04\M29_PT_04` | ambient `POSM_SpawnPos1` | `Door_MED_3.started_opening`, `PreStartMissionSetup_1.LevelLoaded` | | |
| HAB_AIRPORT | `M32_RACE_TO_FREE_THE_TORRENS\M32_PART_03\M32_PT03` | ambient `AlienSpawnPos1` | `PlayerTriggerBox_6.on_entered` | | |

Where there's no "leave" link, the level change ends the Alien along with everything else on the level.
`tools/hyperactive.py` is this table in code. Version 0.1.0 also hunted at `PlayerTriggerBox_1.on_entered` in
Mission 10 (reaching the tram platform). That's a dead end you can't leave until the tram arrives, so the hunt was
dropped.

Mission 8 (`SCI_HUB` `M12_PT01`, and `HAB_SHOPPINGCENTRE` `M12_PT03` for the Galleria) had new Aliens up to
0.2.0's last beta builds and was dropped after play-testing. What was learned there:

- Taylor lies injured on the station platform from the mission start (with a pre-rendered cutscene there) until
  `ConsoleUsed2ndTime_ActivateTransit`, whose `LogicDelay_TrainIsON.triggered` despawns her and Samuels.
- The four bandits spawn at `Trigger_ReturnToStation` and wait out of sight (`CMD_Idle`) until you call the tram.
  A hunting Alien found and killed them before the player ever met them. Hiding it in the meantime with
  `force_withdraw_hide` broke their conversation anyway, and the archetype's hide path
  (`LogicGate_2.on_disallowed` → `ShowInTracker_Hide.set_false`) takes the Alien off the motion tracker until
  `unhide`.
- The Alien never got down anywhere but around the tram station, and stayed mute even with its sound bank
  requested (see the next section).

Hence the rule in `tools/hyperactive.py`: never where story characters are around or talking. `SCI_HUB` stays in
the manifest as a retired level (see [Patch format](#patch-format)).

Spawning runs the archetype's backstage withdraw on `finished_spawning`, which would undo a `CancelWithdraw` sent
in the same instant. So where an Alien only spawns to hunt, its own `activated` output sends the `CancelWithdraw`
too. No current stretch does that, but the rule stays in the code.

## The Alien's sound

The Alien's sounds are in the Wwise bank `Alien`. Every level lists it in `WORLD/SOUNDLOADZONES.DAT`, but nothing
loads it until a script asks. Missions written with an Alien do that with a `SoundLoadBank`. TECH_HUB's
`M14_PT02` has one with `sound_bank` = "Alien" and `trigger_via_pin` = true, fired by `StartMission` →
`load_bank`, plus a link from `sound_bank` to a `VariableString.reference` holding the same name. `M11_PT01` puts
"Alien" in the list of its mission bank instead. The stories the mod brings Aliens into don't load it, so up to
0.2.0's first builds those Aliens were mute (heard in play-testing, Mission 8).

Every story composite that doesn't load "Alien" now gets that same pair: the `SoundLoadBank` and its
`VariableString`. It's fired by the events that load the mission's own banks, and again by the events that call
the Alien, since a save made before the mod was installed has the mission's banks loaded already and never asks
again. Both parameter values already exist in each file: the "Alien" string (the ambient
scripts' own `VariableString` uses it) and the archetype's `true`.

| Story composite | Loaded "Alien" before | Now loaded on |
|---|---|---|
| `M11_PT01` (Mission 7) | yes, `SoundLoadBank_3` on `MissionStart` | unchanged |
| `M14_PT01` (Mission 10) | no | `SetPlayerInventory.on_allowed`, `GetToTransit.on_delay_finished` |
| `M29_PT_04` (Mission 15) | no (it loads no banks at all) | `PreStartMissionSetup_1.LevelLoaded`, `Door_MED_3.started_opening` |
| `M32_PT03` (Mission 17) | no | `StartMission.StartMission`, `PlayerTriggerBox_6.on_entered` |

Mission 8 stayed mute even with the bank requested, and it isn't for lack of sound memory: its banks plus `Alien`
come to 8.6 MB, and vanilla missions load as much (the hospital, `M09_PT02`: 8.7 MB; Mission 7: 8.4 MB). The
stretches the mod keeps load less: Mission 10 4.8 MB, Mission 15 4.3 MB, Mission 17 6.9 MB.

The bank holds the creature only: vocals, breathing, footsteps, vents, kills (550 sounds, 52 events, no music
objects). The score is in the music-set banks `MS_1`…`MS_10`, played by a `MusicController` in the mission:
Missions 10 and 17 have both (`MS_4`, `MS_9`), Mission 15's Tech Hub stretch has neither and stays without score.

## The breather

The stretches above were never meant to have an Alien. Many have few hiding lockers, or none at all.
`tools/escape.py` measures this against the game's own Alien areas (median distance from points along the stretch,
lockers on the same floor):

| Stretch | Nearest locker | Nearest player vent | Neither within 15 m |
|---|---|---|---|
| Mission 5 hospital (game) | 8.1 m | 10.1 m | 12% |
| Mission 4 Comms (game) | 11.2 m | 14.1 m | 8% |
| Mission 7 Seegson Synthetics | none | 10.5 m | 32% |
| Mission 8 San Cristobal transit (dropped) | 9.9 m | 28.4 m | 23% |
| Mission 8 / 10 Galleria | none | 14–17 m | 41–60% |
| Mission 15 Lorenz SysTech lobby | 35 m | 11.2 m | 33% |
| Mission 17 Spaceflight terminal | none | 20.0 m | 65% |

The space itself is no tighter: the walkable navmesh within 12 m of walking is about the same in both groups
(mostly 70–90 m²).
What's missing is somewhere to break contact. With an Alien that keeps searching a small area, that's how you end
up unable to lose it. So every Alien the mod touches, Mission 7's included, gets two of the game's `TriggerDelay`
timers (parameter `Sec`, a float; the values are reused from the parameter table, which already has them):

| Link | Why |
|---|---|
| Alien `.exited_backstage` → OUT `.trigger` | the clock starts when it drops out of the vents |
| Alien `.entered_backstage` → OUT `.abort` | it went back by itself: nothing to do |
| story event that starts a hunt → OUT `.trigger` | `CancelWithdraw` switches off the monitor behind `exited_backstage`, so a hunt starts the clock itself |
| OUT `.delayed_trigger` → Alien `.withdraw_hide`, REST `.trigger` | back to the vents: the running search may finish, forced after 45 s |
| REST `.delayed_trigger` → Alien `.unhide` | back to lurking, on its normal config |
| Alien `.deactivated` → OUT, REST `.abort` | it's gone |
| story event into `withdraw_despawn`, `deactivate`, `*_hide`, `force_withdraw_despawn` → OUT, REST `.abort` | the story removed it: never bring it back |
| story event into `CancelWithdraw`, `RestoreWithdraw`, `unhide` → REST `.abort` | the story brought it out: don't undo that |

OUT and REST are 60 s each everywhere (Mission 8's San Cristobal transit had 90 s / 40 s, with lockers nearby).

REST stays within the quick vent times the mod was designed with (`Vent_Attract_Time_Max` 30–60 s in
ALIENCONFIGS, where Bay's Overhaul ships 90–200 s), so the breather never turns into a long break.

Mission 7's Alien has `use_backstage_hold = true`, so `unhide` would put it back on HOLD (stays in the vents unless
you're loud). One more delay, 1 s after the rest, calls `SetBackstageAlert` so it keeps dropping in by itself,
as the hack (E3) left it.

Withdraw, hide and unhide are the game's own mechanism: the vanilla script of Mission 10 in TECH_HUB
(`M14_PT02`) drives its Alien with the same `force_withdraw_hide`, `unhide`, `CancelWithdraw` and
`RestoreWithdraw` inputs.

The function entities are inserted before the composite instances in FUNCTIONS, which isn't sorted by id anyway
(in SCI_HUB, only 72 of the 1365 composites with more than two have it sorted). `tools/validate.py` rejects a link to an entity that doesn't
exist, unless the original file already has that exact link: `M11_PT01` ships with one (`#9a1b7eb6`, a trigger
that's never defined but links to 19 delays).

## The behaviour tree

Every character's behaviour is one file, `DATA/BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`: binary XML with a node table
and a pool of strings, each node pointing at its strings and its first child by offset (`tools/bmlfile.py` has the
layout, and writes the original back byte for byte). `tools/behaviour.py` adds these branches, each behind a
`ConditionGameIsDifficulty` check for `IRON:3` (Nightmare):

| Branch | Where | What |
|---|---|---|
| `CHECK` | `alien_behave`, before the suspect response | the hiss, then a slow walk to the last sensed position |
| `TRAP_RELEASE` | `alien_behave`, before the killtrap branch | ends a trap when the stay in the vents is over; the game waits for as long as it holds one |
| `DROP`, `TRAP` | `alien_backstage_stalk`, next to the area sweep | come down for a look; sweep with killtraps allowed (the game has this behind a debug switch) |
| `FLANK` | `alien_attack_core`, `alien_threat_aware`, after the game's own 20% roll | a second roll of 50%: 60% in total |

`check_nodes` only accepts nodes shaped like one the tree already has (same class, same attributes, known values),
apart from the difficulty check. `DROP` and `TRAP` wait for the config's `killtrap_time`, so the HOLD configs, where a
script keeps the Alien in the vents, get `killtrap_time = -1` (never).

In `ALIENCONFIGS`, the `near_*_exclusion_radius` values belong to the search on the floor (`AreaSweep`). The distance in
the vents is `BackstageAreaSweep`'s `min_distance` and `max_distance`.

## Patch format

`patches/manifest.tsv` has one line per level, tab-separated: level, original size, original SHA-256, patched size,
patched SHA-256.

`patches/<LEVEL>.edits` lists the in-place changes, one per line: decimal offset, original bytes (hex), new bytes
(hex). Lines starting with `#` are comments. A line may keep some bytes as they are (original = new): those are
bytes an older version edited and this one doesn't. Writing them back is what restores an older install.

`patches/<LEVEL>.tail` holds the raw bytes appended after the original end of the file. It is absent if nothing is
appended.

- **Install:** check that the file's SHA-256 is the original one, write every *new* run, append the tail, and check
  the patched SHA-256.
- **Uninstall:** check the patched SHA-256, truncate to the original size, write every *original* run, and check the
  original SHA-256.
- **Update:** `patches/history.tsv` lists older versions of each file (level, size, SHA-256). If the file matches
  one, uninstall it as above (the result must hash to the original), then install.

- **Retired level:** a level this version leaves original keeps a manifest line with patched = original, and an
  `.edits` of keep lines only. Over an older version the installers uninstall it as above, and report the level as
  no longer part of the mod.

`patches/ai.tsv` lists the AI files: name, path, what the patch applies to (`game`, or `bays` for a file of Bay's
Overhaul), original size and SHA-256, patched size and SHA-256. Same-size files have an `.edits` as above. The behaviour
tree has a `.moves` (new offset, original offset, length: where each run of original bytes went) and a `.delta.gz`: one
byte for each byte of the new file, either what to add (mod 256) to the original byte that moved there, or the new byte
itself. Every original byte moves somewhere, so subtracting gives the original back.

`tools/make_patches.py --keep OLD_PATCHES` carries both forward: the old patched files go into `history.tsv`, and
every byte the old `.edits` touched stays covered. `tools/check_patches.py` validates the format: sizes, ranges, no
overlaps, the history, and no orphan files.

## Internal mission names

Composite names give the internal mission list. There are 21 internal missions for the game's 19, because two
game missions span two internal ones:

| Game | Internal |
|---|---|
| 1 Closing the Book | M01_INTRO_TORRENS |
| 2 Welcome to Sevastopol | M04_WELCOME_TO_THE_SEVASTOPOL |
| 3 Encounters | M06_TRAVEL_TO_COMMS |
| 4 Seegson Communications | M07_INSIDE_COMMS |
| 5 The Quarantine | M09_GET_INTO_HOSPITAL |
| 6 Outbreak | M10_HOSPITAL_PLAYABLE |
| 7 Seegson Synthetics | M11_SAVING_KANE |
| 8 Haven | M12_TASK_FOR_WAIT |
| 9 Beacon | M13_LV426 |
| 10 The Trap | M14_MARLOW_INVESTIGATION |
| 11 Hazard Containment | M15_JUST_A_NAME |
| 12 A Synthetic Solution | M16_RETURN_TO_MHQ |
| 13 Consultation | M21_GET_ACROSS_TO_MUTHER, M22_ALL_FATHER_CORE |
| 14 The Descent | M25_ROCK_BOTTOM |
| 15 The Message | M27_ANESIDORA, M29_PLAN_B |
| 16 Transmission | M30_CALLING_ALL_TORRENS |
| 17 Desolation | M32_RACE_TO_FREE_THE_TORRENS |
| 18 Tomorrow, Together | M33_SHOWDOWN |
| 19 Isolation | M34_EPILOGUE |
