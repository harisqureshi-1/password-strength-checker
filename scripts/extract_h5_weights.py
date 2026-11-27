import struct, numpy as np, sys
D = open('models/password_model.h5','rb').read()
u = lambda fmt, off: struct.unpack_from('<'+fmt, D, off)
assert D[:8]==b'\x89HDF\r\n\x1a\n'
sbv = D[8]; print('superblock version', sbv, 'size_off', D[13], 'size_len', D[14])
assert sbv==0 and D[13]==8 and D[14]==8
# superblock v0: 8 sig, 1 ver,1,1,1,1, 1 offs,1 lens,1 rsvd, 2 gleaf,2 gint,4 flags, 8 base,8 freespace,8 eof,8 driver, then root symtab entry
root = 8+4+4+4+4+... if False else 24+32
def sym_entry(off):
    name_off, ohdr, ctype = u('QQI', off)
    scratch = D[off+24:off+40]
    return name_off, ohdr, ctype, scratch
_,root_oh,ctype,scr = sym_entry(56)
print('root ohdr', root_oh, 'ctype', ctype)

def read_ohdr(addr):
    ver = D[addr]; assert ver==1, ver
    nmsg, = u('H', addr+2); hsize, = u('I', addr+8)
    msgs=[]; blocks=[(addr+16, hsize)]
    while blocks:
        start,size = blocks.pop(0); p=start
        while p < start+size and len(msgs)<nmsg+50:
            mtype, msize, flags = u('HHB', p); body = D[p+8:p+8+msize]
            if mtype==0x10:
                caddr, clen = struct.unpack('<QQ', body[:16]); blocks.append((caddr, clen))
            msgs.append((mtype, body))
            p += 8+msize
    return msgs

def local_heap_names(heap_addr):
    assert D[heap_addr:heap_addr+4]==b'HEAP'
    dsize, = u('Q', heap_addr+8); data_addr, = u('Q', heap_addr+24)
    return data_addr
def cstr(a):
    e=D.index(b'\0',a); return D[a:e].decode()

def walk_group(btree, heap, out, prefix):
    hd = local_heap_names(heap)
    def node(addr):
        sig=D[addr:addr+4]
        if sig==b'TREE':
            ntype, level, nent = struct.unpack_from('<BBH', D, addr+4)
            p = addr+24+8  # skip left/right siblings, first key
            for i in range(nent):
                child, = u('Q', p); node(child); p += 16
        elif sig==b'SNOD':
            nsym, = u('H', addr+6)
            for i in range(nsym):
                no, oh, ct, sc = sym_entry(addr+8+i*40)
                name = cstr(hd+no)
                out.append((prefix+'/'+name, oh, ct, sc))
    node(btree)

def children(oh_addr, scr=None):
    msgs = read_ohdr(oh_addr)
    for t,b in msgs:
        if t==0x11:
            bt,hp = struct.unpack('<QQ', b[:16]); return bt,hp
    return None

dtmap = {}
def parse_dataset(oh):
    msgs = read_ohdr(oh); dims=None; dt=None; lay=None
    for t,b in msgs:
        if t==1:
            ver=b[0]; nd=b[1]
            off = 8 if ver==1 else 4
            dims = struct.unpack_from('<%dQ'%nd, b, off)
        elif t==3:
            cls = b[0]&0xF; size = struct.unpack_from('<I', b, 4)[0]; dt=(cls,size,b[1])
        elif t==8:
            lay=b
    return dims, dt, lay

items=[]
def recurse(oh, prefix):
    ch = children(oh)
    if ch is None:
        items.append((prefix, oh)); return
    out=[]; walk_group(ch[0], ch[1], out, prefix)
    for name, ohh, ct, sc in out: recurse(ohh, name)
recurse(root_oh, '')
res={}
for name, oh in items:
    dims, dt, lay = parse_dataset(oh)
    if dims is None or lay is None: continue
    ver=lay[0]; cls=lay[1] if ver==3 else None
    if ver==3 and cls==1:
        addr, size = struct.unpack_from('<QQ', lay, 2)
        n = int(np.prod(dims)) if dims else 1
        if dt[0]==1 and dt[1]==4:
            arr = np.frombuffer(D, '<f4', n, addr).reshape(dims)
        elif dt[0]==1 and dt[1]==8:
            arr = np.frombuffer(D, '<f8', n, addr).reshape(dims)
        else:
            arr=None
        print(name, dims, dt, 'contig')
        if arr is not None: res[name]=arr
    else:
        print(name, dims, dt, 'layout ver',ver,'cls',cls)
np.savez('weights.npz', **{k.strip('/').replace('/','__'):v for k,v in res.items()})
