import sys,os,struct,pickle,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pak2 import Pak
import names as NM
nm=NM.load(); N=lambda g: nm.get(g,'#'+g[::-1].hex())
en=__import__('common').entity_names()
FT={struct.pack('<I',v):k for k,v in {'NPC_WithdrawAlien':2832930581,'NPC_AlienConfig':1811082734,'NPC_FakeSense':1829068406,'NPC_SetAlienDevelopmentStage':4024143693,'NPC_DefineBackstageAvoidanceArea':538364871}.items()}
ALIENCOMP={'ARCHETYPES\\GAMEPLAY\\BACKSTAGEPLAYERDETECTION':'BPD','ARCHETYPES\\NPCS\\ALIEN\\XENOMORPH_NPC':'XENO'}
def analyze(path, prefix):
    p=Pak(path); d=p.d
    byg={c['guid']:c for c in p.comps.values()}
    def varname(comp, pin):
        off,n=comp['pairs'][5]
        for y in range(n):
            b=off*4+12*y
            if d[b+8:b+12]==pin:
                return en.get(comp['guid'],{}).get(d[b:b+4])
        return None
    def pval(vo):
        vo*=4; t=N(d[vo:vo+4])
        if t=='String': return d[vo+12:d.index(b'\0',vo+12)].decode('latin1')
        if t=='bool': return str(struct.unpack_from('<i',d,vo+4)[0])
        if t in('float','Float'): return '%g'%struct.unpack_from('<f',d,vo+4)[0]
        return t
    out=[]
    for c in sorted(p.comps.values(), key=lambda c:c['name']):
        if not c['name'].startswith(prefix): continue
        names=en.get(c['guid'],{})
        ent={}
        for eid,fid in p.funcs(c):
            if fid in byg: ent[eid]=('C',byg[fid])
            else: ent[eid]=('F',N(fid))
        alien={e for e,(k,v) in ent.items() if (k=='C' and v['name'] in ALIENCOMP) or (k=='F' and v in FT.values())}
        if not alien: continue
        params={}
        off,n=c['pairs'][2]
        for y in range(n):
            b=off*4+12*y; eid=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
            params[eid]={d[po*4+8*k:po*4+8*k+4]:struct.unpack_from('<I',d,po*4+8*k+4)[0] for k in range(pn)}
        def T(e):
            k,v=ent.get(e,('?','?'))
            return ALIENCOMP.get(v['name'], v['name'].split('\\')[-1]) if k=='C' else v
        def pin(e,g):
            k,v=ent.get(e,('?','?'))
            if k=='C':
                r=varname(v,g)
                if r: return r
            return N(g)
        out.append(f"## {c['name']}")
        for e in sorted(alien,key=lambda e:names.get(e,'')):
            pr=params.get(e,{})
            ps=', '.join(f"{pin(e,k)}={pval(v)}" for k,v in pr.items() if N(k) not in('position',) )
            out.append(f"  * {names.get(e,e[::-1].hex())} <{T(e)}> {ps}")
        off,n=c['pairs'][1]
        for y in range(n):
            b=off*4+12*y; src=d[b:b+4]; po,pn=struct.unpack_from('<2I',d,b+4)
            for k in range(pn):
                a=po*4+16*k; pp,cp,ce=d[a+4:a+8],d[a+8:a+12],d[a+12:a+16]
                if ce in alien or src in alien:
                    s=f"    {names.get(src,src[::-1].hex())}<{T(src)}>.{pin(src,pp)} -> {names.get(ce,ce[::-1].hex())}<{T(ce)}>.{pin(ce,cp)}"
                    if re.search(r'npc_reference|#755eae46|characters|Character|Killer|Target|object_position',s): continue
                    out.append(s)
    return out
if __name__=='__main__':
    print('\n'.join(analyze(sys.argv[1], sys.argv[2])))
