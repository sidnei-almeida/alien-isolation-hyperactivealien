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
- [Mission 7: four link retargets](#mission-7-four-link-retargets)
- [The new Aliens](#the-new-aliens)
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
| VARIABLES | 12 bytes | |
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
| `force_withdraw_hide` | `#dd94d07f` | forces it backstage and hides it |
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
sweep events.

Inside it, `BackstageAlien` (a `XENOMORPH_NPC`) has `force_backstage_on_respawn = true` and position 0. The Alien
therefore spawns **in the vents, at the position of the archetype instance**. After spawning, a `LogicGate` on
`use_backstage_hold` applies one of two AI configs:

- **BACKSTAGEHOLD**: `role_timeout = -1`. It never leaves the vents by itself.
- **BACKSTAGEALERT**: `role_timeout` 200–400 s. If nothing draws it out, it drops out by itself after that.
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

## Mission 7: four link retargets

In `SCRIPT_STORYMISSION\M11_SAVING_KANE\M11_PART_01\M11_PT01` (SCI_ANDROIDLAB), the mission's existing
`BackstagePlayerDetection_1` was mostly held back. Four link records are changed in place (same size, 20 bytes in
all):

| # | Link (source → target) | Was | Now | Effect |
|---|---|---|---|---|
| E1 | `CMD_GoTo_1.succeeded` → `BackstagePlayerDetection_1` | `RestoreWithdraw` | `CancelWithdraw` | after the abduction scene it keeps hunting instead of going back to the vents |
| E2 | `HAM_PLAYER.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | survivors turning hostile no longer cancels the scene. `Alerted` already had this exact link, so the new one is a harmless duplicate |
| E3 | `Hacking_Standalone_1` → `BackstagePlayerDetection_1` | `withdraw_despawn` | `SetBackstageAlert` | the hack no longer sends it away; it goes on the alert timer |
| E4 | `VariableBool_scene_started.on_disallowed` → … | `HUMANS_UNAVAILABLE.set_true` | `BackstagePlayerDetection_1.CancelWithdraw` | if the survivors are already dead, it comes out hunting |

## The new Aliens

| Level | Story composite | Spawn position from | Lurk (`activate`) | Hunt (`activate` + `CancelWithdraw`) | Leave (`withdraw_despawn`) |
|---|---|---|---|---|---|
| SCI_HUB | `M12_TASK_FOR_WAIT\M12_PART_01\M12_PT01` | ambient `AlienSpawnPos1` | `TerminalPowered.on_delay_finished` | `ConsoleUsed2ndTime_ActivateTransit.on_delay_finished` | `Trigger_ReturnToStation.on_entered` |
| HAB_SHOPPINGCENTRE | `M12_TASK_FOR_WAIT\M12_PART_03\M12_PT03` | ambient `BackstagePlayerDetection` | `Checkpoint_MissionPartStart.finished_saving` / `.finished_loading` | | `PlayerCloseToMHQ.on_entered` |
| HAB_SHOPPINGCENTRE | `M14_MARLOW_INVESTIGATION\M14_PART_01\M14_PT01` | ambient `BackstagePlayerDetection` | `GetToTransit.on_delay_finished` | `PlayerTriggerBox_1.on_entered` | |
| TECH_HUB | `M29_PLAN_B\M29_PART_04\M29_PT_04` | ambient `POSM_SpawnPos1` | `Door_MED_3.started_opening`, `PreStartMissionSetup_1.LevelLoaded` | | |
| HAB_AIRPORT | `M32_RACE_TO_FREE_THE_TORRENS\M32_PART_03\M32_PT03` | ambient `AlienSpawnPos1` | `PlayerTriggerBox_6.on_entered` | | |

Where there's no "leave" link, the level change ends the Alien along with everything else on the level.
`tools/hyperactive.py` is this table in code.

## Patch format

`patches/manifest.tsv` has one line per level, tab-separated: level, original size, original SHA-256, patched size,
patched SHA-256.

`patches/<LEVEL>.edits` lists the in-place changes, one per line: decimal offset, original bytes (hex), new bytes
(hex). Lines starting with `#` are comments.

`patches/<LEVEL>.tail` holds the raw bytes appended after the original end of the file. It is absent if nothing is
appended.

- **Install:** check that the file's SHA-256 is the original one, write every *new* run, append the tail, and check
  the patched SHA-256.
- **Uninstall:** check the patched SHA-256, truncate to the original size, write every *original* run, and check the
  original SHA-256.

`tools/check_patches.py` validates the format: sizes, ranges, no overlaps, and no orphan files.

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
| 15 The Message | M27_ANESIDORA |
| 16 Transmission | M29_PLAN_B, M30_CALLING_ALL_TORRENS |
| 17 Desolation | M32_RACE_TO_FREE_THE_TORRENS |
| 18 Tomorrow, Together | M33_SHOWDOWN |
| 19 Isolation | M34_EPILOGUE |
