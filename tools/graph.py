import sys,struct,re,pickle,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names as NM
nm=NM.load(); N=lambda g: nm.get(g,'#'+g[::-1].hex())
en=__import__('common').entity_names()
p=Pak(sys.argv[1]); target=sys.argv[2]; pat=re.compile(sys.argv[3],re.I)
c=[c for c in p.comps.values() if c['name']==target][0]; d=p.d
cn={x['guid']:x['name'].split('\\')[-1] for x in p.comps.values()}
names=en.get(c['guid'],{})
types={}
for eid,fid in p.funcs(c): types[eid]=cn.get(fid) or N(fid)
off,n=c['pairs'][5]
for y in range(n):
    b=off*4+12*y; types[d[b:b+4]]='VAR:'+N(d[b+8:b+12])
off,n=c['pairs'][6]
for y in range(n):
    b=off*4+20*y; types[d[b:b+4]]='PROXY'
off,n=c['pairs'][3]
for y in range(n):
    b=off*4+12*y; types[d[b:b+4]]='ALIAS'
def L(e): return f"{names.get(e, e[::-1].hex())}<{types.get(e,'?')}>"
off,n=c['pairs'][1]
for y in range(n):
    b=off*4+12*y
    eid=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
    for k in range(pn):
        a=po*4+16*k
        pp,cp,ce=d[a+4:a+8],d[a+8:a+12],d[a+12:a+16]
        s=f"{L(eid)}.{N(pp)} -> {L(ce)}.{N(cp)}"
        if pat.search(s): print(s)
