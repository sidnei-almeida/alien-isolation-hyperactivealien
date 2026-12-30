"""BML (binary XML) reader and writer. write(read(x)) gives the game's behaviour tree file back byte for byte.

Layout: "xml\\0", three u32 (start of the string pool, of its whitespace part, of its last byte), the nodes from 0x10,
one zero byte, the pool (sorted, zero-terminated strings; whitespace-only ones apart), one zero byte.
A node is: u32 name, u32 info (bits 0-7 attributes, 8 has text, 9 has tail, 10 has a next sibling, 11+ children),
(name, value) pairs, text, tail, offset of its first child. Children are contiguous; each child block is followed by
the blocks of its own children, depth first.
"""
import struct

class Node:
    __slots__ = ('name', 'attrs', 'text', 'tail', 'kids')
    def __init__(s, name, attrs=(), text=None, tail=None, kids=()):
        s.name, s.attrs, s.text, s.tail, s.kids = name, list(attrs), text, tail, list(kids)
    def get(s, key):
        return dict(s.attrs).get(key.encode(), b'').decode()

def read(d):
    assert d[:4] == b'xml\0', 'not a BML file'
    text = lambda o: d[o:d.index(b'\0', o)]
    def node(o):
        name, info = struct.unpack_from('<2I', d, o); o += 8
        flags, count = (info >> 8) & 7, info >> 11
        n = Node(text(name))
        for _ in range(info & 0xff):
            k, v = struct.unpack_from('<2I', d, o); o += 8
            n.attrs.append((text(k), text(v)))
        if flags & 1: n.text = text(struct.unpack_from('<I', d, o)[0]); o += 4
        if flags & 2: n.tail = text(struct.unpack_from('<I', d, o)[0]); o += 4
        if count:
            c = struct.unpack_from('<I', d, o)[0]; o += 4
            for _ in range(count):
                k, c = node(c); n.kids.append(k)
        return n, o
    return node(0x10)[0]

def write(root):
    words, blanks = {b''}, set()
    def collect(n):
        words.add(n.name)
        for k, v in n.attrs: words.update((k, v))
        for t in (n.text, n.tail):
            if t is not None: (blanks if t and not t.strip(b' \r\n\t') else words).add(t)
        for k in n.kids: collect(k)
    collect(root)
    size = lambda n: 8 + 8*len(n.attrs) + 4*(n.text is not None) + 4*(n.tail is not None) + 4*bool(n.kids)
    at, order, pos = {}, [], 0x10
    def place(block):
        nonlocal pos
        for i, n in enumerate(block):
            at[id(n)] = pos; order.append((n, i < len(block) - 1)); pos += size(n)
        for n in block:
            if n.kids: place(n.kids)
    place([root])
    start = pos + 1
    pool, off = bytearray(), {}
    for part in (sorted(words), sorted(blanks)):
        if part is not None:
            for s in part: off[s] = start + len(pool); pool += s + b'\0'
        if part and part[0] == b'': middle = start + len(pool)
    out = bytearray(b'xml\0' + struct.pack('<3I', start, middle, start + len(pool)))
    for n, more in order:
        assert len(out) == at[id(n)]
        flags = (n.text is not None) | (n.tail is not None) << 1 | more << 2
        out += struct.pack('<2I', off[n.name], len(n.attrs) | flags << 8 | len(n.kids) << 11)
        for k, v in n.attrs: out += struct.pack('<2I', off[k], off[v])
        if n.text is not None: out += struct.pack('<I', off[n.text])
        if n.tail is not None: out += struct.pack('<I', off[n.tail])
        if n.kids: out += struct.pack('<I', at[id(n.kids[0])])
    return bytes(out) + b'\0' + bytes(pool) + b'\0'
