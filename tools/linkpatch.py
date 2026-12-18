# Same-size link retarget helper for COMMANDS.PAK.
# find_link(pak, comp, src, srcpin, dst, dstpin) -> file offset of the 16-byte child link record
import sys,struct,pickle,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names as NM
from sg import sg
en=__import__('common').entity_names()
nm=NM.load()
def pin(x):
    if x.startswith('#'): return bytes.fromhex(x[1:])[::-1]
    return sg(x)
class Linker:
    def __init__(s,path,comp):
        s.p=Pak(path); s.d=s.p.d
        s.c=[c for c in s.p.comps.values() if c['name']==comp][0]
        s.names=en[s.c['guid']]; s.byname={}
        for g,n in s.names.items(): s.byname.setdefault(n,[]).append(g)
    def ent(s,n):
        v=s.byname[n]; assert len(v)==1,(n,v); return v[0]
    def find(s,src,sp,dst,dp):
        d=s.d; SS,SP,DD,DP=set(s.byname[src]),pin(sp),set(s.byname[dst]),pin(dp)
        off,n=s.c['pairs'][1]; hits=[]
        for y in range(n):
            b=off*4+12*y
            if bytes(d[b:b+4]) not in SS: continue
            po,pn=struct.unpack_from('<2I',d,b+4)
            for k in range(pn):
                a=po*4+16*k
                if d[a+4:a+8]==SP and d[a+8:a+12]==DP and bytes(d[a+12:a+16]) in DD: hits.append(a)
        assert len(hits)==1,(src,sp,dst,dp,hits); return hits[0]
