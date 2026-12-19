# Mission 5 (SCI_HOSPITALUPPER, M09_PT02): once the Alien has taken Dr Kuhlman, it runs the game's MODERATE alien
# config instead of the hospital's MILD, so it comes back out of the vents sooner and stops keeping its distance from
# you and the lift. The reveal and the Kuhlman scene themselves are untouched.
# usage: m09.py VANILLA_PAK OUT_PAK
#
# The hospital's Xenomorph_NPC_1 gets MILD at spawn and again after every checkpoint (NPC_AlienConfig_1/3/4).
# Dr_Kuhlman_death_scene.kill_kuhlman fires TriggerBindCharacter_8, bound to that Alien, which sends it out through the
# vent with Kuhlman. One more output of that same bind now applies MODERATE, a config this level already names.
import sys, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pakedit import PakEdit, pin
from sg import sg

STORY = 'SCRIPT_STORYMISSION\\M09_GET_INTO_HOSPITAL\\M09_PART_02\\M09_PT02'
STRING = bytes.fromhex('8411cd38')
CONFIG = 'MODERATE'

src, out = sys.argv[1:3]
E = PakEdit(src, seed='hyperactive-alien/SCI_HOSPITALUPPER')
c = E.comp(STORY)

def string_val(text):
    """Offset of the existing string parameter value equal to text."""
    po, pc = struct.unpack_from('<2I', E.d, 12)
    want = text.encode() + b'\0'
    for (v,) in struct.iter_unpack('<I', E.d[po*4: po*4 + 4*pc]):
        if E.d[v*4: v*4+4] == STRING and E.d[v*4+12: v*4+12+len(want)] == want: return v
    raise KeyError(text)

def has_link(a, apin, b, bpin):
    return any(r[4:8] == pin(apin) and r[8:12] == pin(bpin) and r[12:16] == b for r in E._m(c)['conns'].get(a, ()))

scene, bind = E.ent(c, 'Dr_Kuhlman_death_scene'), E.ent(c, 'TriggerBindCharacter_8')
alien, vent = E.ent(c, 'Xenomorph_NPC_1'), E.ent(c, 'Logic_Vent_Entrance_1')
assert has_link(scene, 'kill_kuhlman', bind, 'trigger'), 'the scene no longer fires the bind'
assert has_link(bind, 'characters', alien, 'npc_reference'), 'the bind is not the Alien'
assert has_link(bind, 'bound_trigger', vent, 'exit'), 'the bind no longer sends it into the vent'

var = E.add_entity(c, sg('VariableString'), params=[('initial_value', string_val(CONFIG))], is_composite=False)
cfg = E.add_entity(c, sg('NPC_AlienConfig'), is_composite=False)
E.add_link(c, cfg, 'AlienConfigString', var, 'reference')
E.add_link(c, bind, 'bound_trigger', cfg, 'trigger')
print(f'M09_PT02: after Kuhlman, alien config MILD -> {CONFIG}')
print('size', E.commit(out))
