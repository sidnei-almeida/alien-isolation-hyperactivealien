import sys,struct,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names
nm=names.load()
N=lambda g: nm.get(g, '#'+g[::-1].hex())
p=Pak(sys.argv[1]); target=sys.argv[2]
c=[c for c in p.comps.values() if c['name']==target][0]
d=p.d
compname={x['guid']:x['name'] for x in p.comps.values()}
def val(o):
    o*=4; t=d[o:o+4]; tn=N(t)
    if tn=='bool' or t.hex()=='f00b7696': return 'bool:'+str(struct.unpack_from('<i',d,o+4)[0])
    if tn in('float',): return 'float:'+str(struct.unpack_from('<f',d,o+4)[0])
    if tn in('int','integer'): return 'int:'+str(struct.unpack_from('<i',d,o+4)[0])
    if tn=='string': return 'str:'+d[o+12:d.index(b'\0',o+12)].decode('latin1')
    if tn=='enum': return f"enum:{N(d[o+4:o+8])}={struct.unpack_from('<i',d,o+8)[0]}"
    return f"{tn}:{d[o+4:o+16].hex()}"
ents={}
for eid,fid in p.funcs(c):
    ents[eid]=compname.get(fid) or N(fid)
off,n=c['pairs'][5]
for y in range(n):
    b=off*4+12*y
    eid=d[b:b+4]; typ=struct.unpack_from('<I',d,b+4)[0]; name=d[b+8:b+12]
    ents[eid]=f"VARIABLE '{N(name)}'"
print("ENTITIES:")
for e,t in ents.items(): print(f"  {e[::-1].hex()}  {t}")
print("PARAMS:")
off,n=c['pairs'][2]
for y in range(n):
    b=off*4+12*y
    eid=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
    s=[]
    for k in range(pn):
        a=po*4+8*k
        s.append(f"{N(d[a:a+4])}={val(struct.unpack_from('<I',d,a+4)[0])}")
    print(f"  {eid[::-1].hex()} ({ents.get(eid,'?')}): "+', '.join(s))
print("LINKS:")
off,n=c['pairs'][1]
for y in range(n):
    b=off*4+12*y
    eid=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
    for k in range(pn):
        a=po*4+16*k
        lid,pp,cp,ce=d[a:a+4],d[a+4:a+8],d[a+8:a+12],d[a+12:a+16]
        print(f"  [{ents.get(eid,eid[::-1].hex())}].{N(pp)} -> [{ents.get(ce,ce[::-1].hex())}].{N(cp)}")
