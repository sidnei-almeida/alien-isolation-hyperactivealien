import sys,struct,bisect,os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BLK=['HEADER','CONNECTIONS','PARAMETERS','ALIASES','ALIAS_HASH','VARIABLES','PROXIES','FUNCTIONS','RESOURCES','CAGEANIM','TRIGSEQ','UNUSED']
class Pak:
    def __init__(s,p):
        d=s.d=open(p,'rb').read()
        po,pc,co,cc=struct.unpack_from('<4I',d,12)
        s.recs=[x*4 for x in struct.unpack_from(f'<{cc}I',d,co*4)]
        s.comps={}
        s.byguid={}
        for r in s.recs:
            hdr=struct.unpack_from('<I',d,r+4)[0]&0xffffff
            pairs=[]
            o=r+8
            p0=struct.unpack_from('<2I',d,o); pairs.append(p0); o+=8
            guid=d[o:o+4]; o+=4
            for x in range(1,12):
                pairs.append(struct.unpack_from('<2I',d,o)); o+=8
            extra=struct.unpack_from('<2I',d,o)
            name=d[hdr*4+4:d.index(b'\0',hdr*4+4)].decode('latin1')
            c=dict(rec=r,name=name,guid=guid,pairs=pairs,extra=extra)
            s.comps[r]=c; s.byguid[guid]=c
    def funcs(s,c):
        off,n=c['pairs'][7]
        return [(s.d[off*4+8*i:off*4+8*i+4], s.d[off*4+8*i+4:off*4+8*i+8]) for i in range(n)]
    def params(s,c):
        off,n=c['pairs'][2]; out=[]
        for y in range(n):
            b=off*4+12*y
            eid=s.d[b:b+4]; po,pn=struct.unpack_from('<2I',s.d,b+4)
            refs=[(s.d[po*4+8*k:po*4+8*k+4], struct.unpack_from('<I',s.d,po*4+8*k+4)[0]) for k in range(pn)]
            out.append((eid,refs))
        return out
    def find_by_pair(s,blk,off):
        return [c for c in s.comps.values() if c['pairs'][blk][0]==off]
