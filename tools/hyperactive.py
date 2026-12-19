# HyperActive Alien: backstage aliens for story stretches that have none, each with a breather.
# usage: hyperactive.py LEVEL VANILLA_PAK OUT_PAK
#
# Breather: the places these aliens visit were built without them, so some have almost nowhere to hide. Every alien
# the mod touches gets the game's own way out: once it has spent OUT seconds out of the vents (or hunting), it is sent
# back with the archetype's gentle withdraw_hide (it finishes its search first, forced after 45 s), stays hidden in the
# vents for REST seconds, then unhide puts it back on its normal backstage behaviour.
#
# Sound: the Alien's sounds live in the "Alien" sound bank, and the game only loads it in missions written with an
# Alien (TECH_HUB M14_PT02 loads it on StartMission with a SoundLoadBank). Every story stretch below that doesn't load
# it gets the same SoundLoadBank, on the same events that load the mission's own banks; without it the Alien is mute.
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pakedit import PakEdit, pin
from sg import sg
BPD = 'ARCHETYPES\\GAMEPLAY\\BACKSTAGEPLAYERDETECTION'
TRIGGER_DELAY, SOUND_BANK, VAR_STRING = sg('TriggerDelay'), sg('SoundLoadBank'), sg('VariableString')
FLOAT, STRING, BOOL = bytes.fromhex('dc7274fd'), bytes.fromhex('8411cd38'), bytes.fromhex('f00b7696')
ACTIVATE, HUNT, WITHDRAW, FORCE_SOUND = 'activate', '#4f5d31b8', '#0a482273', '#180c9f8e'   # CancelWithdraw, withdraw_despawn, Force_Spawn_Sound
RESTORE = '#b41b7956'                                                                      # RestoreWithdraw
GONE = {pin(x) for x in (WITHDRAW, 'force_withdraw_despawn', 'withdraw_hide', 'force_withdraw_hide', 'deactivate')}
UNHIDES = {pin(x) for x in (HUNT, RESTORE, 'unhide')}
# (seconds out of the vents before it is sent back, seconds it then stays in them). The rest is kept to the quick
# vent times the mod was designed with (Vent_Attract_Time_Max 30-60 s; Bay's ships 90-200): a breather, not a break.
TIGHT = (60, 60)     # few or no hiding lockers nearby (tools/escape.py)
ROOMY = (90, 40)     # lockers within ~10 m, like the game's own Alien areas
# level -> list of (story composite, alien, lurk events, hunt events, withdraw events, other links, breather,
#                   re-alert after rest)
#   alien: (spawn composite, spawn entity) for a new one, or the name of the story's own one
#   other links: (entity, output, alien input)
PLAN = {
 'SCI_ANDROIDLAB': [(  # Mission 7, Seegson Synthetics: the mission's own alien (see m11.py), tight labs, 5 hiding spots
    'SCRIPT_STORYMISSION\\M11_SAVING_KANE\\M11_PART_01\\M11_PT01',
    'BackstagePlayerDetection_1', [], [], [], [], TIGHT, True)],     # it is HOLD by default: rest ends in ALERT again
 'SCI_HUB': [(  # Mission 8, San Cristobal: transit control, power, back to the tram station
    'SCRIPT_STORYMISSION\\M12_TASK_FOR_WAIT\\M12_PART_01\\M12_PT01',
    ('SCRIPT_AMBIENTMISSION\\SCI_HUB\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'AlienSpawnPos1'),
    [],   # not before the line powers up: until then Taylor lies injured at the station (and has a cutscene there)
    [('ConsoleUsed2ndTime_ActivateTransit', 'on_delay_finished'),   # line powers up; the same event removes Taylor/Samuels
     ('h_BanditsGetsAgressive', 'on_delay_finished'),               # the bandits open fire: gunfire draws it out
     ('LogicDelay_BanditsRetreat', 'on_delay_finished')],           # they give up and pull back (60 s after the tram call)
    [],   # stays until the tram ride: in play-testing it only ever got down at the station (no cutscene there)
    [('Trigger_ReturnToStation', 'on_entered', 'force_withdraw_hide'),     # the bandits spawn and wait out of sight: it
     ('LogicDelay_BanditsAreComing', 'on_delay_finished', 'unhide')],      # hunted them all before you ever met them.
    ROOMY, False)],                                                       # It hides until they come in, then lurks.
 'HAB_SHOPPINGCENTRE': [
   (  # Mission 10, Galleria: "trap the creature" -> walk to the transit, wait for the tram. No hunt: the tram
      # platform is a dead end you can't leave until the tram comes.
    'SCRIPT_STORYMISSION\\M14_MARLOW_INVESTIGATION\\M14_PART_01\\M14_PT01',
    ('SCRIPT_AMBIENTMISSION\\HAB_SHOPPINGCENTRE\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'BackstagePlayerDetection'),
    [('GetToTransit', 'on_delay_finished')],
    [], [], [],
    TIGHT, False)],
 'TECH_HUB': [(  # late game, Lorenz SysTech lobby -> Comms lift (the level's lockers are mostly off this route)
    'SCRIPT_STORYMISSION\\M29_PLAN_B\\M29_PART_04\\M29_PT_04',
    ('SCRIPT_AMBIENTMISSION\\TECH_HUB\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'POSM_SpawnPos1'),
    [('Door_MED_3', 'started_opening'), ('PreStartMissionSetup_1', 'LevelLoaded')],
    [], [], [],
    TIGHT, False)],
 'HAB_AIRPORT': [(  # late game, the burning spaceflight terminal on the way to the Torrens (2 hiding lockers)
    'SCRIPT_STORYMISSION\\M32_RACE_TO_FREE_THE_TORRENS\\M32_PART_03\\M32_PT03',
    ('SCRIPT_AMBIENTMISSION\\HAB_AIRPORT\\AMBIENTMISSION_01\\AMB_01_SCRIPT', 'AlienSpawnPos1'),
    [('PlayerTriggerBox_6', 'on_entered')],
    [], [], [],
    TIGHT, False)],
}

level, src, out = sys.argv[1:4]
E = PakEdit(src, seed='hyperactive-alien/' + level)
bpd = E.comp(BPD); bpd_guid = bpd['guid']
o, n = bpd['pairs'][5]   # VARIABLES: (id, type, name); every pin used below must be one of them
BPD_PINS = {bytes(E.d[o*4 + 12*i + 8: o*4 + 12*i + 12]) for i in range(n)}

def param_val(comp, ent, pname):
    for e, refs in E.p.params(comp):
        if e == ent:
            for g, v in refs:
                if g == pin(pname): return v
    raise KeyError(pname)

def float_val(x):
    """Offset of an existing float parameter value equal to x (the parameter table is shared, values are reused)."""
    po, pc = struct.unpack_from('<2I', E.d, 12)
    for (v,) in struct.iter_unpack('<I', E.d[po*4: po*4 + 4*pc]):
        if E.d[v*4: v*4+4] == FLOAT and struct.unpack_from('<f', E.d, v*4+4)[0] == x: return v
    raise KeyError(x)

def string_val(text):
    """Offset of the existing string parameter value equal to text."""
    po, pc = struct.unpack_from('<2I', E.d, 12)
    want = text.encode() + b'\0'
    for (v,) in struct.iter_unpack('<I', E.d[po*4: po*4 + 4*pc]):
        if E.d[v*4: v*4+4] == STRING and E.d[v*4+12: v*4+12+len(want)] == want: return v
    raise KeyError(text)

def links_of(c):
    """(source, source pin, target pin, target) of every link in c."""
    for s, recs in E._m(c)['conns'].items():
        for r in recs: yield s, r[4:8], r[8:12], r[12:16]

def alien_sound(c, events):
    """Load the "Alien" sound bank with the mission's own banks, as missions written with an Alien do. Returns how."""
    alien_str = string_val('Alien')
    funcs = dict(E._m(c)['funcs'])
    pm = dict(E.p.params(c))
    banks = [e for e, f in funcs.items() if f == SOUND_BANK]
    named = {e for e, f in funcs.items() if f == VAR_STRING and (pin('initial_value'), alien_str) in pm.get(e, ())}
    if any((pin('sound_bank'), alien_str) in pm.get(e, ()) for e in banks): return 'already loaded'
    for s, sp, dp, t in links_of(c):
        if s in banks and sp == pin('sound_bank') and t in named: return 'already loaded'
    starts = sorted({(s, sp) for s, sp, dp, t in links_of(c) if t in banks and dp == pin('load_bank')})
    starts = starts or [(E.ent(c, n), pin(p)) for n, p in events]
    bank = E.add_entity(c, SOUND_BANK, params=[('sound_bank', alien_str), ('trigger_via_pin', true_bool)],
                        is_composite=False)
    var = E.add_entity(c, VAR_STRING, params=[('initial_value', alien_str)], is_composite=False)
    E.add_link(c, bank, 'sound_bank', var, 'reference')
    for s, sp in starts: E.add_link(c, s, sp, bank, 'load_bank')
    return f'loaded on {len(starts)} event(s)'

def link(c, a, apin, b, bpin):
    for e, p in ((a, apin), (b, bpin)):
        if e == alien: assert pin(p) in BPD_PINS, p
    E.add_link(c, a, apin, b, bpin)

def drivers(c, ent):
    """(source entity, source pin, target pin) of every link into ent, the story's own and the ones added above."""
    for s, recs in E._m(c)['conns'].items():
        for r in recs:
            if r[12:16] == ent: yield s, r[4:8], r[8:12]

def breather(c, out_s, rest_s, realert):
    timers = []
    def delay(sec):
        t = E.add_entity(c, TRIGGER_DELAY, params=[('Sec', float_val(float(sec)))], is_composite=False)
        timers.append(t); return t
    t_out, t_rest = delay(out_s), delay(rest_s)
    story = list(drivers(c, alien))
    link(c, alien, 'exited_backstage', t_out, 'trigger')
    link(c, alien, 'entered_backstage', t_out, 'abort')
    link(c, t_out, 'delayed_trigger', alien, 'withdraw_hide')
    link(c, t_out, 'delayed_trigger', t_rest, 'trigger')
    link(c, t_rest, 'delayed_trigger', alien, 'unhide')
    if realert:   # unhide restores the alien's own config (HOLD here); a second later, back to ALERT
        t_alert = delay(1)
        link(c, t_rest, 'delayed_trigger', t_alert, 'trigger')
        link(c, t_alert, 'delayed_trigger', alien, 'SetBackstageAlert')
    for t in timers: link(c, alien, 'deactivated', t, 'abort')
    got = {'gone': 0, 'takes over': 0, 'hunt': 0}
    for s, sp, dp in story:
        if dp in GONE:            # the story sends it away: never bring it back
            for t in timers: E.add_link(c, s, sp, t, 'abort')
            got['gone'] += 1
        elif dp in UNHIDES:       # the story brings it out itself: drop a pending unhide
            for t in timers[1:]: E.add_link(c, s, sp, t, 'abort')
            got['takes over'] += 1
            if dp == pin(HUNT):   # hunting switches the archetype's backstage monitor off: start the clock here
                E.add_link(c, s, sp, t_out, 'trigger'); got['hunt'] += 1
    return got

true_bool = param_val(bpd, E.ent(bpd, 'BackstageAlien'), '#70743a40')
assert E.d[true_bool*4: true_bool*4+4] == BOOL and E.d[true_bool*4+4] == 1
for story, who, lurk, hunt, withdraw, also, (out_s, rest_s), realert in PLAN[level]:
    c = E.comp(story)
    if isinstance(who, str):
        alien = E.ent(c, who); what = who
    else:
        scomp, sent = who; sc = E.comp(scomp)
        pos = param_val(sc, E.ent(sc, sent), 'position')
        alien = E.add_entity(c, bpd_guid, params=[('position', pos), (FORCE_SOUND, true_bool)])
        what = f"alien {alien[::-1].hex()} at {[round(x,1) for x in struct.unpack_from('<3f', E.d, pos*4+4)]}"
    for nme, p in lurk: link(c, E.ent(c, nme), p, alien, ACTIVATE)
    for nme, p in hunt:
        link(c, E.ent(c, nme), p, alien, ACTIVATE)
        link(c, E.ent(c, nme), p, alien, HUNT)
    if hunt and not lurk:   # it only ever spawns to hunt. Spawning re-applies the backstage withdraw, which would undo a
        link(c, alien, 'activated', alien, HUNT)   # CancelWithdraw sent in the same instant, so hunt once it's spawned
    for nme, p in withdraw: link(c, E.ent(c, nme), p, alien, WITHDRAW)
    for nme, p, ap in also: link(c, E.ent(c, nme), p, alien, ap)
    sound = alien_sound(c, lurk + hunt)
    got = breather(c, out_s, rest_s, realert)
    print(f"{story.split(chr(92))[-1]}: {what}, lurk {len(lurk)} hunt {len(hunt)} withdraw {len(withdraw)} "
          f"other {len(also)}, sound {sound}, breather {out_s}s/{rest_s}s (story links: "
          + ', '.join(f'{k} {v}' for k, v in got.items()) + ')')
print('size', E.commit(out))
