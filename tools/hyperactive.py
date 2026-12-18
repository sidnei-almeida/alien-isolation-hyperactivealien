# HyperActive Alien: backstage aliens for story stretches that have none.
# usage: hyperactive.py LEVEL VANILLA_PAK OUT_PAK
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pakedit import PakEdit, pin
BPD = 'ARCHETYPES\\GAMEPLAY\\BACKSTAGEPLAYERDETECTION'
ACTIVATE, HUNT, WITHDRAW, FORCE_SOUND = 'activate', '#4f5d31b8', '#0a482273', '#180c9f8e'   # CancelWithdraw, withdraw_despawn, Force_Spawn_Sound
# level -> list of (story composite, (spawn composite, spawn entity), lurk events, hunt events, withdraw events)
PLAN = {
 'SCI_HUB': [(  # Mission 8, San Cristobal: transit control, power, back to the tram station
    'SCRIPT_STORYMISSION\\M12_TASK_FOR_WAIT\\M12_PART_01\\M12_PT01',
    ('SCRIPT_AMBIENTMISSION\\SCI_HUB\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'AlienSpawnPos1'),
    [('TerminalPowered', 'on_delay_finished')],                     # backup power comes on
    [('ConsoleUsed2ndTime_ActivateTransit', 'on_delay_finished')],  # whole transit section powers up
    [('Trigger_ReturnToStation', 'on_entered')])],                  # before Samuels/Taylor and the bandits
 'HAB_SHOPPINGCENTRE': [
   (  # Mission 8, Galleria: off the tram, walk to the Marshal HQ
    'SCRIPT_STORYMISSION\\M12_TASK_FOR_WAIT\\M12_PART_03\\M12_PT03',
    ('SCRIPT_AMBIENTMISSION\\HAB_SHOPPINGCENTRE\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'BackstagePlayerDetection'),
    [('Checkpoint_MissionPartStart', 'finished_saving'), ('Checkpoint_MissionPartStart', 'finished_loading')],
    [],
    [('PlayerCloseToMHQ', 'on_entered')]),
   (  # Mission 10, Galleria: "trap the creature" -> walk to the transit, wait for the tram
    'SCRIPT_STORYMISSION\\M14_MARLOW_INVESTIGATION\\M14_PART_01\\M14_PT01',
    ('SCRIPT_AMBIENTMISSION\\HAB_SHOPPINGCENTRE\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'BackstagePlayerDetection'),
    [('GetToTransit', 'on_delay_finished')],
    [('PlayerTriggerBox_1', 'on_entered')],                         # reached the transit station
    [])],
 'TECH_HUB': [(  # late game, Lorenz SysTech lobby -> Comms lift
    'SCRIPT_STORYMISSION\\M29_PLAN_B\\M29_PART_04\\M29_PT_04',
    ('SCRIPT_AMBIENTMISSION\\TECH_HUB\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'POSM_SpawnPos1'),
    [('Door_MED_3', 'started_opening'), ('PreStartMissionSetup_1', 'LevelLoaded')],
    [], [])],
 'HAB_AIRPORT': [(  # late game, the burning spaceflight terminal on the way to the Torrens
    'SCRIPT_STORYMISSION\\M32_RACE_TO_FREE_THE_TORRENS\\M32_PART_03\\M32_PT03',
    ('SCRIPT_AMBIENTMISSION\\HAB_AIRPORT\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'AlienSpawnPos1'),
    [('PlayerTriggerBox_6', 'on_entered')],
    [], [])],
}
level, src, out = sys.argv[1:4]
E = PakEdit(src, seed='hyperactive-alien/' + level)
bpd = E.comp(BPD); bpd_guid = bpd['guid']
def param_val(comp, ent, pname):
    for e, refs in E.p.params(comp):
        if e == ent:
            for g, v in refs:
                if g == pin(pname): return v
    raise KeyError(pname)
true_bool = param_val(bpd, E.ent(bpd, 'BackstageAlien'), '#70743a40')
assert E.d[true_bool*4+4] == 1
for story, (scomp, sent), lurk, hunt, withdraw in PLAN[level]:
    c = E.comp(story); sc = E.comp(scomp)
    pos = param_val(sc, E.ent(sc, sent), 'position')
    alien = E.add_entity(c, bpd_guid, params=[('position', pos), (FORCE_SOUND, true_bool)])
    for n, p in lurk: E.add_link(c, E.ent(c, n), p, alien, ACTIVATE)
    for n, p in hunt:
        E.add_link(c, E.ent(c, n), p, alien, ACTIVATE)
        E.add_link(c, E.ent(c, n), p, alien, HUNT)
    for n, p in withdraw: E.add_link(c, E.ent(c, n), p, alien, WITHDRAW)
    print(f"{story.split(chr(92))[-1]}: alien {alien[::-1].hex()} at {[round(x,1) for x in struct.unpack_from('<3f', E.d, pos*4+4)]}, "
          f"lurk {len(lurk)} hunt {len(hunt)} withdraw {len(withdraw)}")
print('size', E.commit(out))
