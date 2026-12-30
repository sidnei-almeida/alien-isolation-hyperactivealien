#!/usr/bin/env python3
"""HyperActive Alien: behaviour changes, so the Alien doesn't sit in the vents until you make a noise.

    behaviour.py TREE_IN TREE_OUT          (DATA/BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML)

Everything is added next to the game's own behaviours, made of the game's own nodes, and only on Nightmare:

  check     half-spots you: hisses (the game's own reaction), then walks slowly to where it sensed you and looks around.
            The game stops at the hiss: the step that went to look is switched off in its tree.
  drop      patrolling the vents near you, it sometimes drops from a vent beside or behind you, looks around for a few
            seconds and climbs back. If it senses you while it is down, it attacks.
  trap      sometimes it waits for you above a vent. The game only does this after being driven off; the patrol
            version exists but sits behind a debug switch. It never lasts longer than a normal stay in the vents.
  flank     going round through the vents to come out behind you: 60% instead of 20%.

The game unlocks abilities as the Alien learns (ALIEN_DEVELOPMENT_MANAGER_STAGES in CathodeLib's Enums.cs): traps from
GETTING_SNEAKY, flanking only at REALLY_SNEAKY, the last one. trap and flank keep to that. drop does not ask for
WILL_FLANK (Real Xeno does), or it would be missing from most of the game.

The ideas of drop, trap, flank and the slow approach come from Real Xeno by Elusive62; this is a separate
implementation and has none of its files.

Never while a script holds the Alien in the vents: LOCK_BACKSTAGE_STALK covers permanent withdraws (the mod's own
breather included), and drop and trap wait for the config's killtrap_time, which aifiles.py sets to -1 (never, as
the game's own BACKSTAGEHOLD_VCLOSE has it) in the HOLD configs. Mission 7's Alien is on HOLD until its scene is over.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bmlfile import Node, read, write

DIFFICULTY = 'IRON:3'            # Nightmare
CHECK_COOLDOWN = 45              # seconds between two slow checks
LOOK_AFTER_CHECK = 1.5
DROP_CHANCE, DROP_RETRY, DROP_COOLDOWN = 50, 45, 120
DROP_NEAR, DROP_FAR = 5, 14      # metres of walking between it and you
DROP_LOOK = 4.5                  # seconds on the floor
TRAP_CHANCE = 35                 # per stay in the vents
FLANK_EXTRA = 50                 # on top of the game's 20%: 20 + 80 * 50% = 60%

# Timers the Alien's own tree never uses (only androids and humans do; every character has its own set)
T_CHECK = 'RESPONSE_TO_BACKSTAGE_ALIEN_TIMEOUT_TIMER:19'
T_DROP = 'OBSERVE_TARGET_TIMER:23'
T_NO_TRAP = 'DELAY_RETURN_TO_SPAWN_POINT_TIMER:13'
T_VENTS = 'BACKSTAGE_STALK_PICK_KILLTRAP_TIMER:16'   # the config's killtrap_time, started with every stay
VENTS = 'FLANKED_VENT_ATTACK_FROM_ATTACK:0'

def node(cls, kids=None, **attrs):
    """kids: a list (children) or a {'ConditionTrue': node, ...} dict."""
    n = Node(b'Node', [(b'Class', b'LegendPlugin.Nodes.' + cls.encode())]
             + [(k.encode(), str(v).encode()) for k, v in attrs.items()], tail=b'\r\n')
    if isinstance(kids, dict):
        n.kids = [Node(b'Connector', [(b'Identifier', k.encode())], tail=b'\r\n', kids=[v]) for k, v in kids.items()]
    elif kids:
        n.kids = [Node(b'Connector', [(b'Identifier', b'GenericChildren')], tail=b'\r\n', kids=kids)]
    return n

OK = lambda: node('ActionSuccess')
FAIL = lambda: node('ActionFail')
def yes(cls, then=None, **a): return node(cls, {'ConditionTrue': then or OK()}, **a)
def no(cls, then=None, **a): return node(cls, {'ConditionFalse': then or OK()}, **a)
def first(name, *kids): return node('SelectorLinear', list(kids), Name='HYPERACTIVE_' + name)
def seq(name, *kids): return node('SequenceLinear', list(kids), ChildStateType='CHILD_DEFAULT:0', Name='HYPERACTIVE_' + name)
def keep(name, *kids): return node('SequenceStateless', list(kids), ChildStateType='CHILD_DEFAULT:0', Name='HYPERACTIVE_' + name)
def nightmare(then): return yes('ConditionGameIsDifficulty', then, Difficulty=DIFFICULTY)
def expired(timer, then=None): return yes('ConditionHasTimerExpired', then, TimerType=timer)
def start(timer, sec): return node('ActionStartTimer', OnlyIncreaseExistingEndTime='False', Time=sec, TimerType=timer)
def chance(percent, hit, miss):
    return node('SelectorPercentage', [node('DecoratorPercentage', [hit], PercentagePass=percent),
                                       node('DecoratorPercentage', [miss], PercentagePass=100 - percent)])
def look(sec): return node('ActionIdleTime', NoiseTime=0, RequestShutDownSpeed='SST_GRACEFULL:0', Time=sec)
def unseen(): return no('ConditionIsAnySenseActivationAbove', MustBeTriggered='False', ThresholdQualifier='ACTIVATED_THRESHOLD:2')
def flag_off(flag, then=None): return no('ConditionLogicCharacterFlags', then, FlagType=flag)
def allowed(action, then=None): return yes('ConditionAlienIsAllowed', then, AlienAction=action)
def target_is_player_in_the_open():
    return [yes('ConditionHaveTarget'), yes('ConditionIsEnemyOfTarget'), yes('ConditionTargetIsPlayer'),
            no('ConditionTargetLogicCharacterFlags', FlagType='PLAYER_HIDING:8'),
            no('ConditionIsInVent', CharacterType='TARGET:1')]

def check():
    return first('CHECK', nightmare(seq('CHECK_ENTRY',
        yes('ConditionHasMotivation', MotivationType='SUSPECT_TARGET_RESPONSE_MOTIVATION:9'),
        expired(T_CHECK), expired('SUSPECT_TARGET_RESPONSE_DELAY_TIMER:0'), expired('ATTACK_BAN_TIMER:6'),
        no('ConditionIsInVent', CharacterType='OWNER:0'),
        *target_is_player_in_the_open(),
        yes('ConditionIsSenseActivationAbove', MustBeTriggered='True', SenseType='VISUAL:0', ThresholdQualifier='LOWER_THRESHOLD:1'),
        unseen(),
        no('ConditionTargetIsWithinDistance', Distance=6),
        yes('ConditionTargetIsWithinDistanceUnobscured', Distance=16),
        node('DecoratorBranch', [node('DecoratorTimer', [seq('CHECK_GO',
            start(T_CHECK, CHECK_COOLDOWN),
            node('ActionSuspectTargetResponse', RequestShutDownSpeed='SST_GRACEFULL:0'),
            keep('CHECK_WALK', unseen(), no('ConditionIsInVent', CharacterType='TARGET:1'), seq('CHECK_WALK_STEPS',
                node('ActionMoveToMostRecentSensedPosition', MovementSpeedType='Slow:1',
                     RequestShutDownSpeed='SST_GRACEFULL:0', ShouldAim='False'),
                look(LOOK_AFTER_CHECK))))],
            OnlyIncreaseExistingEndTime='True', Time=30, TimerType='SUSPECT_TARGET_RESPONSE_DELAY_TIMER:0')],
            BranchType='SUSPECT_TARGET_RESPONSE_BRANCH:11'))))

def drop():
    return first('DROP', nightmare(flag_off('LOCK_BACKSTAGE_STALK:13', seq('DROP_ENTRY',
        expired(T_VENTS), expired(T_DROP), yes('ConditionIsBackstage'),
        expired('ATTACK_BAN_TIMER:6'), expired('FLANKED_VENT_ATTACK_TIMER:17'),
        no('ConditionHasKilltrap'),
        *target_is_player_in_the_open(),
        yes('ConditionTargetIsWithinRoutingDistance', Distance=DROP_FAR),
        no('ConditionTargetIsWithinRoutingDistance', Distance=DROP_NEAR),
        node('DecoratorLockBestVents', [seq('DROP_GO',
            first('DROP_VENT', yes('ConditionHasFlankedVentCloseToPlayer', VentLockReason=VENTS),
                  seq('DROP_NO_VENT', start(T_DROP, 8), FAIL())),
            chance(DROP_CHANCE, OK(), seq('DROP_NOT_NOW', start(T_DROP, DROP_RETRY), FAIL())),
            start(T_DROP, DROP_COOLDOWN),
            node('ActionMoveToFrontStageViaFlankedVentClosestToPlayer', RequestShutDownSpeed='SST_GRACEFULL:0', VentLockReason=VENTS),
            keep('DROP_LOOK', unseen(), yes('ConditionHasVentCloseToAlien', VentLockReason=VENTS), seq('DROP_LOOK_STEPS',
                look(DROP_LOOK),
                node('ActionMoveToBackstageViaVentClosestToAlien', RequestShutDownSpeed='SST_GRACEFULL:0', VentLockReason=VENTS))))],
            VentLockReason=VENTS)))))

def trap_roll():   # once per stay in the vents
    return first('TRAP_ROLL', nightmare(chance(TRAP_CHANCE, node('ActionExpireTimer', TimerType=T_NO_TRAP), start(T_NO_TRAP, 600))), OK())

def trap():
    return first('TRAP', nightmare(flag_off('LOCK_BACKSTAGE_STALK:13', flag_off('BLOCK_AMBUSH_AND_KILLTRAPS:29',
        expired(T_VENTS, expired(T_NO_TRAP, allowed('WILL_KILLTRAP:3',
            node('ActionBackstageAreaSweep', BackstageBehaviour='ALLOW_KILLTRAP:1', RequestShutDownSpeed='SST_GRACEFULL:0'))))))))

def trap_release():   # the game keeps it up there for as long as it holds a trap
    return first('TRAP_RELEASE', nightmare(yes('ConditionHasMotivation', flag_off('LOCK_BACKSTAGE_STALK:13',
        yes('ConditionHasKilltrap', expired('BACKSTAGE_STALK_TIMEOUT_TIMER:4',
            node('ActionSetWithdrawState', WithdrawState='NOT_WITHDRAWING:0')))),
        MotivationType='BACKSTAGE_STALK_MOTIVATION:7')))

def flank(action):
    return first('FLANK', nightmare(allowed(action, expired('FLANKED_VENT_ATTACK_TIMER:17', chance(FLANK_EXTRA,
        node('ActionSetLogicCharacterFlags', Flag='True', FlagType='ALLOW_FLANKED_VENT_ATTACK:19'), OK())))), OK())

# ---------------------------------------------------------------------------------------------------------------
def tree(root, name):
    found = [f for f in root.kids[0].kids if f.get('name').lower() == name] if root.kids[0].name == b'DIR' else \
            [f for f in root.kids if f.get('name').lower() == name]
    assert len(found) == 1, name
    return found[0]

def places(top, want):
    """(list of children, index) of every node want() accepts."""
    for i, k in enumerate(top.kids):
        if want(k): yield top.kids, i
        yield from places(k, want)

def only(top, want, what):
    r = list(places(top, want))
    assert len(r) == 1, f'{what}: {len(r)} places'
    return r[0]

def cls(n): return n.get('Class').rsplit('.', 1)[-1]
def inside(n, want): return any(want(k) or inside(k, want) for k in n.kids)
def child(n): return n.kids[0].kids[0] if n.kids and n.kids[0].kids else Node(b'')

def patch(root):
    behave = tree(root, 'alien_behave.bml')
    k, i = only(behave, lambda n: cls(n) == 'ConditionHasMotivation' and
                n.get('MotivationType').startswith('SUSPECT_TARGET') and
                child(n).get('ReferenceFilename') == 'alien_suspect_target_response.xml', 'suspect response')
    k.insert(i, check())
    k, i = only(behave, lambda n: cls(n) == 'ConditionHasMotivation' and child(n).get('BranchType') == 'KILLTRAP_BRANCH:54', 'killtrap branch')
    k.insert(i, trap_release())

    stalk = tree(root, 'alien_backstage_stalk.bml')
    k, i = only(stalk, lambda n: n.get('Name') == 'SEL_38', 'SEL_38')
    choices = [c for c in k[i].kids if c.get('Identifier') == 'GenericChildren'][0].kids
    assert [cls(c) for c in choices] == ['ConditionLogicCharacterFlags', 'ConditionDebugMenuLinkTest', 'ActionBackstageAreaSweep']
    choices[1:1] = [drop(), trap()]
    k.insert(i, trap_roll())

    for name, action in (('alien_attack_core.bml', 'WILL_FLANK:4'), ('alien_threat_aware.bml', 'WILL_FLANK_FROM_THREAT_AWARE:5')):
        k, i = only(tree(root, name), lambda n: cls(n) == 'SelectorLinear' and n.kids and
                    any(cls(c) == 'ConditionAlienIsAllowed' and c.get('AlienAction') == action for c in n.kids[-1].kids), name)
        k.insert(i + 1, flank(action))

def ours(n): return n.get('Name').startswith('HYPERACTIVE_')

def strip(n):
    n.kids = [k for k in n.kids if not ours(k)]
    for k in n.kids: strip(k)

def check_nodes(vanilla, root):
    """Every node we add must look like one the game's tree already has: same class, same attributes, known values."""
    shapes, values = {}, set()
    def learn(n):
        if n.name == b'Node': shapes.setdefault(cls(n), set()).add(tuple(k for k, _ in n.attrs if k != b'Name'))
        values.update((k, v) for k, v in n.attrs)
        for k in n.kids: learn(k)
    learn(vanilla)
    new = {'ConditionGameIsDifficulty'}   # in the game's code, not used by its tree (Real Xeno relies on it)
    known = {(b'Difficulty', DIFFICULTY.encode()), (b'FlagType', b'BLOCK_AMBUSH_AND_KILLTRAPS:29')}
    free = {b'Name', b'Class', b'Time', b'Distance', b'PercentagePass'}
    count = 0
    def verify(n, mine):
        nonlocal count
        mine = mine or ours(n)
        if mine and n.name == b'Node':
            count += 1
            shape = tuple(k for k, _ in n.attrs if k != b'Name')
            assert cls(n) in new or shape in shapes[cls(n)], (cls(n), shape, shapes.get(cls(n)))
            for k, v in n.attrs: assert k in free or (k, v) in known or (k, v) in values, (cls(n), k, v)
        for k in n.kids: verify(k, mine)
    verify(root, False)
    return count

def build(data):
    vanilla = read(data)
    assert write(vanilla) == data, 'this tree is not laid out like the game\'s own file'
    assert b'HYPERACTIVE_' not in data and b'REAL_XENO' not in data, 'already changed'
    root = read(data); patch(root)
    count = check_nodes(vanilla, root)
    out = write(root)
    back = read(out); assert write(back) == out
    strip(back); assert write(back) == data, 'something else changed'
    return out, count

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    data = open(sys.argv[1], 'rb').read()
    out, count = build(data)
    open(sys.argv[2], 'wb').write(out)
    print(f'{count} nodes added, {len(data)} -> {len(out)} bytes; without them the file is the original, byte for byte')
