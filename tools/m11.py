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
d=bytearray(L.d); plan=[]
for desc,(s,sp,t,tp),nt,ntp in edits:
    a=L.find(s,sp,t,tp)
    new=bytes(d[a:a+8])+pin(ntp)+L.ent(nt)
    print(f"{desc}\n   @0x{a:x}  {d[a:a+16].hex()} -> {new.hex()}")
    plan.append((a,new))
# sanity: Alerted already gets HAM_PLAYER/HAM_ALIEN.on_changed -> set_true (so E2 and E5 are harmless duplicates)
L.find('HAM_PLAYER','on_changed','Alerted','set_true'); print('ok: duplicate link exists for E2')
L.find('HAM_ALIEN','on_changed','Alerted','set_true'); print('ok: duplicate link exists for E5')
if apply:
    with open(path,'r+b') as f:
        for a,new in plan: f.seek(a); f.write(new)
    print('APPLIED')
