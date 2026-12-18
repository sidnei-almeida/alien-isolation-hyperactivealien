# usage: inlinks.py PAK COMPOSITE_REGEX  -> for every instance of the composite, show links into/out of it in its parent
import sys,struct,re,pickle,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names as NM
nm=NM.load(); N=lambda g: nm.get(g,'#'+g[::-1].hex())
en=__import__('common').entity_names()
p=Pak(sys.argv[1]); d=p.d; rx=re.compile(sys.argv[2])
byg={c['guid']:c for c in p.comps.values()}
tg={c['guid'] for c in p.comps.values() if rx.search(c['name'])}
for c in p.comps.values():
    inst=[e for e,f in p.funcs(c) if f in tg]
    if not inst: continue
    names=en.get(c['guid'],{})
    types={e:(byg[f]['name'].split('\\')[-1] if f in byg else N(f)) for e,f in p.funcs(c)}
    L=lambda e: f"{names.get(e,e[::-1].hex())}<{types.get(e,'?')}>"
    print('##',c['name'],'instances:',[names.get(e) for e in inst])
    off,n=c['pairs'][1]
    for y in range(n):
        b=off*4+12*y; src=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
        for k in range(pn):
            a=po*4+16*k; pp,cp,ce=d[a+4:a+8],d[a+8:a+12],d[a+12:a+16]
            if ce in inst or src in inst:
                print(f"   {L(src)}.{N(pp)} -> {L(ce)}.{N(cp)}")
