import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkpatch import Linker,pin
path=sys.argv[1]; apply=len(sys.argv)>2 and sys.argv[2]=='--apply'
L=Linker(path,'SCRIPT_STORYMISSION\\M11_SAVING_KANE\\M11_PART_01\\M11_PT01')
BPD='BackstagePlayerDetection_1'
edits=[
 # (desc, (src,srcpin,dst,dstpin), new_dst, new_dstpin)
 ('E1 after scene: back to vents (HOLD) -> normal hunting', ('CMD_GoTo_1','succeeded',BPD,'RestoreWithdraw'), BPD,'CancelWithdraw'),
 ('E2 guards noticing the player no longer cancels the scene', ('HAM_PLAYER','on_changed','HUMANS_UNAVAILABLE','set_true'), 'Alerted','set_true'),
 ('E3 Joe hack: despawn -> ALERT (comes out on its own)', ('Hacking_Standalone_1','#5dd092e6',BPD,'withdraw_despawn'), BPD,'SetBackstageAlert'),
 ('E4 guards killed before the scene -> alien hunts', ('VariableBool_scene_started','on_disallowed','HUMANS_UNAVAILABLE','set_true'), BPD,'CancelWithdraw'),
 ('E5 guards sensing the alien (it crawls the vents over them) no longer cancels the scene', ('HAM_ALIEN','on_changed','HUMANS_UNAVAILABLE','set_true'), 'Alerted','set_true'),
]
# Same link, fired by another output of the same source.
# E6 (vanilla bug, reported since 2014): the three survivors on the balcony. Scene_3 keys `end` at 19.367 s of 19.400 s,
# and `end` unloads the zone that holds the scene itself. If the zone is gone before the last 33 ms have played (one frame
# at 30 fps, two at 60, three at 100), the two survivors left are never released from the animation and stand frozen.
repins=[
 # (desc, (src,srcpin,dst,dstpin), new_srcpin)
 ('E6 balcony scene: unload its zone once the animation has finished, not 33 ms before', ('Scene_3','end','Zone_4','request_unload'), 'animation_finished'),
]
d=bytearray(L.d); plan=[]
for desc,(s,sp,t,tp),nt,ntp in edits:
    a=L.find(s,sp,t,tp)
    new=bytes(d[a:a+8])+pin(ntp)+L.ent(nt)
    print(f"{desc}\n   @0x{a:x}  {d[a:a+16].hex()} -> {new.hex()}")
    plan.append((a,new))
for desc,(s,sp,t,tp),nsp in repins:
    a=L.find(s,sp,t,tp)
    new=bytes(d[a:a+4])+pin(nsp)+bytes(d[a+8:a+16])
    print(f"{desc}\n   @0x{a:x}  {d[a:a+16].hex()} -> {new.hex()}")
    plan.append((a,new))
# sanity: Scene_3 already fires animation_finished in the original (so E6 uses an output the game itself relies on)
L.find('Scene_3','animation_finished','CollisionBarrier_1','disable'); print('ok: animation_finished in use for E6')
# sanity: Alerted already gets HAM_PLAYER/HAM_ALIEN.on_changed -> set_true (so E2 and E5 are harmless duplicates)
L.find('HAM_PLAYER','on_changed','Alerted','set_true'); print('ok: duplicate link exists for E2')
L.find('HAM_ALIEN','on_changed','Alerted','set_true'); print('ok: duplicate link exists for E5')
if apply:
    with open(path,'r+b') as f:
        for a,new in plan: f.seek(a); f.write(new)
    print('APPLIED')
