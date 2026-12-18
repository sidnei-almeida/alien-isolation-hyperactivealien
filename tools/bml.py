import sys,struct
def parse(path):
    d=open(path,'rb').read()
    st=struct.unpack_from('<I',d,4)[0]
    def s(o):
        return d[o:d.index(b"\0",o)].decode("latin1")
    out=[]
    def node(o,depth):
        name,info=struct.unpack_from('<2I',d,o); o+=8
        na=info&0xff; fl=(info>>8)&7; nc=info>>11
        attrs=[]
        for i in range(na):
            a,v=struct.unpack_from('<2I',d,o); o+=8; attrs.append((s(a),s(v)))
        text=None
        if fl&1: text=s(struct.unpack_from('<I',d,o)[0]); o+=4
        if fl&2: o+=4
        line='  '*depth+'<'+s(name)+''.join(f' {k}="{v}"' for k,v in attrs)+'>'+(text or '')
        out.append(line)
        if nc:
            co=struct.unpack_from('<I',d,o)[0]; o+=4
            for i in range(nc): co=node(co,depth+1)
        return o
    node(0x10,0)
    return out
if __name__=='__main__':
    print('\n'.join(parse(sys.argv[1])))
