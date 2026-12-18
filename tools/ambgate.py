import sys,os,struct,pickle,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names as NM
nm=NM.load(); N=lambda g: nm.get(g,'#'+g[::-1].hex())
en=__import__('common').entity_names()
base=sys.argv[1]
for lvl in sorted(os.listdir(base)):
    f=os.path.join(base,lvl,'WORLD','COMMANDS.PAK')
    if not os.path.exists(f): continue
    p=Pak(f); d=p.d
    amb=[c for c in p.comps.values() if re.match(r'SCRIPT_AMBIENTMISSION\\[^\\]+\\AMBIENTMISSION_01\\AMB_01_SCRIPT$',c['name'])]
    if not amb: continue
    c=amb[0]; names=en.get(c['guid'],{})
    ents={eid:N(fid) for eid,fid in p.funcs(c)}
    params={}
    off,n=c['pairs'][2]
    for y in range(n):
        b=off*4+12*y; eid=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
        params[eid]={N(d[po*4+8*k:po*4+8*k+4]):struct.unpack_from('<I',d,po*4+8*k+4)[0] for k in range(pn)}
    def val(vo):
        vo*=4; t=N(d[vo:vo+4])
        if t in('float','Float'): return '%g'%struct.unpack_from('<f',d,vo+4)[0]
        if t=='bool': return 'b%d'%d[vo+4]
        return t
    cmp_={e:t for e,t in ents.items() if t.startswith('Float') or t=='BACKSTAGEPLAYERDETECTION'}
    out=[]
    for e,t in cmp_.items():
        ps={k:val(v)+'@%x'%(v*4) for k,v in params.get(e,{}).items()}
        out.append(f"   {names.get(e,e[::-1].hex())} <{t}> {ps}")
    print('##',lvl); print('\n'.join(sorted(out)))
