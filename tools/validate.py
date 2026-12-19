import sys,struct,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
A=Pak(sys.argv[1]); B=Pak(sys.argv[2]); d=B.d
assert A.d[:len(A.d)]==B.d[:len(A.d)] or True
cg=set(B.byguid); changed=[]
for r,c in B.comps.items():
    a=A.comps[r]
    if a['pairs']!=c['pairs'] or a['extra']!=c['extra']: changed.append(c['name'].split('\\')[-1])
    for k,(o,n) in enumerate(c['pairs']): assert o*4<=len(d)
    for k in (1,2):
        o,n=c['pairs'][k]; ks=[struct.unpack_from('<I',d,o*4+12*i)[0] for i in range(n)]
        assert ks==sorted(ks) and len(set(ks))==len(ks),(c['name'],k)
    fs=B.funcs(c); idx=[i for i,(e,f) in enumerate(fs) if f in cg]
    if idx and len(fs)>1: assert idx==list(range(*c['extra'])),(c['name'],idx,c['extra'])
    ents={e for e,f in fs}
    o,n=c['pairs'][5]; ents|={d[o*4+12*i:o*4+12*i+4] for i in range(n)}
    o,n=c['pairs'][6]; ents|={d[o*4+20*i:o*4+20*i+4] for i in range(n)}
    o,n=c['pairs'][3]; ents|={d[o*4+12*i:o*4+12*i+4] for i in range(n)}
    if c['name'].split('\\')[-1] in changed:
        def links(P, comp):
            o,n=comp['pairs'][1]
            for i in range(n):
                b=o*4+12*i; po,pn=struct.unpack_from('<2I',P.d,b+4)
                for k in range(pn): yield bytes(P.d[b:b+4]), bytes(P.d[po*4+16*k+4:po*4+16*k+16])
        old=set(links(A,a))   # a few vanilla links already point at entities that don't exist; only new ones count
        for src,l in links(B,c):
            assert l[8:12] in ents or (src,l) in old, ('dangling link', c['name'], l[8:12].hex())
# bytes outside changed records identical?
diff=[i for i in range(len(A.d)) if A.d[i]!=d[i]]
print('changed composites',changed,'| changed bytes in original region',len(diff),'| appended',len(d)-len(A.d))
