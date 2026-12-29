"""Flatlock VPK and compiled tint editing. No game process access required."""
from hashlib import sha256, md5
from collections import defaultdict
import struct,io,zlib
from pathlib import Path
import lz4.block as lz
def index(file):
    with file.open('rb') as f:
        magic,v,size=struct.unpack('<III',f.read(12))
        assert magic==0x55aa1234 and v in (1,2)
        start=28 if v==2 else 12
        f.seek(start)
        t=io.BytesIO(f.read(size))
    def string():
        b=bytearray()
        while (c:=t.read(1)) and c!=b'\0': b+=c
        return b.decode()
    result={}
    while ext:=string():
        while folder:=string():
            while name:=string():
                crc,n,a,o,l,end=struct.unpack('<IHHIIH',t.read(18))
                assert end==65535
                result[('' if folder==' ' else folder+'/')+name+'.'+ext]=(file,start+size,crc,a,o,l,t.read(n))
    return result
def read(entry):
    file,start,crc,a,o,l,pre=entry
    if a!=32767:
        file=file.with_name(file.name.replace('_dir',f'_{a:03}'))
        start=0
    with file.open('rb') as f:
        f.seek(start+o)
        data=pre+f.read(l)
    assert zlib.crc32(data)==crc
    return data
def data(b):
    for i in range(16,16+12*b[12],12):
        tag,o,l=struct.unpack_from('<4sII',b,i)
        if tag==b'DATA':
            return i,i+4+o,b[i+4+o:i+4+o+l]
def unpack(b):
    i,pos,d=data(b)
    u,c,v,e=struct.unpack_from('<4I',d,72)
    assert d[20]==1 and len(d)>=120+c+e
    return lz.decompress(d[120:120+c],u),lz.decompress(d[120+c:120+c+e],v)

def block(b,i):
    tag,o,n=struct.unpack_from('<4sII',b,i)
    return tag,b[i+4+o:i+4+o+n]
def resource(parts):
    out=bytearray(16+12*len(parts))
    for j,(tag,part) in enumerate(parts):
        out+=bytes(-len(out)%16)
        off=16+12*j
        struct.pack_into('<4sII',out,off,tag,len(out)-off-4,len(part))
        out+=part
    struct.pack_into('<IHHII',out,0,len(out),12,1,8,len(parts))
    return bytes(out)
def archive(files):
    tree=bytearray()
    body=bytearray()
    groups=defaultdict(lambda:defaultdict(list))
    for k in sorted(files):
        path,ext=k.rsplit('.',1)
        folder,name=path.rsplit('/',1)
        groups[ext][folder].append((name,k))
    for ext,folders in groups.items():
        tree+=ext.encode()+b'\0'
        for folder,names in folders.items():
            tree+=folder.encode()+b'\0'
            for name,k in names:
                b=files[k]
                tree+=name.encode()+b'\0'+struct.pack('<IHHIIH',zlib.crc32(b),0,32767,len(body),len(b),65535)
                body+=b
            tree+=b'\0'
        tree+=b'\0'
    tree+=b'\0'
    full=struct.pack('<7I',0x55aa1234,2,len(tree),len(body),0,48,0)+tree+body+md5(tree).digest()+md5(b'').digest()
    return full+md5(full).digest()


def tint(b, new=None):
    parts=dict(block(b,i) for i in range(16,64,12))
    d=parts[b'DATA']
    x,y=unpack(b)
    if b'F_UNLIT\0' not in x or len(d)!=120+struct.unpack_from('<I',d,52)[0]:
        raise ValueError("Unsupported material layout")
    names=x.split(b'm_vectorParams\0')[1].split(b'm_textureParams')[0].split(b'\0')
    idx=[n for n in names if n and n!=b'm_value'].index(b'g_vColorTint1')
    pos=len(x)-224+idx*32
    if new is None:
        return '#'+bytes(round(255*(a/2)**(1/2.2)) for a in struct.unpack_from('<3d',x,pos)).hex().upper()
    raw=bytearray(x)
    struct.pack_into('<3d',raw,pos,*[2*(a/255)**2.2 for a in bytes.fromhex(new[1:])])
    compressed=lz.compress(bytes(raw),store_size=False)
    oldlen=struct.unpack_from('<I',d,76)[0]
    header=bytearray(d[:120])
    tail=d[120+oldlen:]
    struct.pack_into('<I',header,52,len(compressed)+len(tail))
    struct.pack_into('<I',header,76,len(compressed))
    parts[b'DATA']=header+compressed+tail
    return resource(parts.items())

# Constant 4x4 normal/roughness references in the installed game.
# Red and green encode a level normal. Blue is perceptual roughness.
NORMAL=b'materials/default/default_normal_tga_7be61377.vtex'
SURFACES={
    'Flat':(None,NORMAL,0xb097af4486d74802),
    'Matte':(255,b'materials/models/particle/heavy_melee_vmat_g_tnormalroughness_d52512a9.vtex',0xbeeb09c017e8cb77),
    'Eggshell':(179,b'models/heroes_staging/archer_v2/materials/archer_v2_model_matte_vmat_g_tnormalroughness_3079965b.vtex',0xd4b76d285fdb3e2b),
    'Satin':(128,NORMAL,0xb097af4486d74802),
    'Shiny':(47,b'models/props_gameplay/sinners_sacrifice_vault/materials/sinners_sacrifice_bulbs_vmat_g_tnormalroughness_37fd74e7.vtex',0x1f8a1d4ef9595164)
}

def links(r):
    pos,n=struct.unpack_from('<II',r)
    result={}
    for i in range(pos,pos+16*n,16):
        rid,off=struct.unpack_from('<QQ',r,i)
        result[r[i+8+off:].split(b'\0')[0]]=rid
    return result

def link_table(refs):
    result=bytearray(struct.pack('<II',8,len(refs))+bytes(len(refs)*16))
    for j,(name,rid) in enumerate(sorted(refs.items(),key=lambda item:item[1])):
        i=8+j*16
        struct.pack_into('<QQ',result,i,rid,len(result)-i-8)
        result+=name+b'\0'
    return result

def unlit_index(d,x,y):
    # In both compiled layouts F_UNLIT is the first constant integer.
    at=len(y)-4-struct.unpack_from('<I',d,40)[0]+6
    if x.split(b'\0',7)[6]!=b'F_UNLIT' or y[at-6:at]!=bytes.fromhex('090606180906') or y[at] not in (15,16):
        raise ValueError('Unexpected lighting flags')
    return at

def finish(b):
    x,y=unpack(b)
    d=data(b)[2]
    flag=y[unlit_index(d,x,y)]
    refs=links(block(b,16)[1])
    for name,(_,path,rid) in SURFACES.items():
        if (flag==16)==(name=='Flat') and refs.get(path)==rid and path+b'\0' in x:
            return name
    raise ValueError('Unrecognized surface finish')

def lit(b,name):
    if name=='Flat':return b
    _,path,rid=SURFACES[name]
    parts=dict(block(b,i) for i in range(16,64,12))
    d=parts[b'DATA']
    x,y=unpack(b)
    y=bytearray(y)
    y[unlit_index(d,x,y)]=15
    refs=links(parts[b'RERL'])
    if refs.pop(NORMAL)!=SURFACES['Flat'][2]:raise ValueError('Unknown normal texture')
    refs[path]=rid
    parts[b'RERL']=link_table(refs)
    n=struct.unpack_from('<I',d,28)[0]
    if x[:n].count(NORMAL)!=1:raise ValueError('Missing roughness input')
    strings=x[:n].replace(NORMAL,path)
    count=x[(n+3)&~3:((n+3)&~3)+4]
    raw=strings+bytes(-len(strings)%4)+count
    raw+=bytes(-len(raw)%8)+x[-224:]
    c=lz.compress(raw,store_size=False)
    e=lz.compress(bytes(y),store_size=False)
    header=bytearray(d[:120])
    for off,val in [(28,len(strings)),(48,len(raw)+len(y)),(52,len(c)+len(e)),(72,len(raw)),(76,len(c)),(84,len(e))]:
        struct.pack_into('<I',header,off,val)
    parts[b'DATA']=header+c+e
    return resource(parts.items())

def hero_proxy(b,disable=False):
    """Read or disable only the constant F_USE_STATUS_EFFECTS_PROXY in a hero material."""
    x,y=unpack(b)
    parts=dict(block(b,i) for i in range(16,64,12))
    d=parts[b'DATA']
    i=unlit_index(d,x,y)+2
    if x.split(b'\0',9)[8]!=b'F_USE_STATUS_EFFECTS_PROXY' or y[i] not in (15,16):
        raise ValueError('Unknown hero status layout')
    if not disable:return y[i]==16
    flags=bytearray(y)
    flags[i]=15
    e=lz.compress(bytes(flags),store_size=False)
    c=struct.unpack_from('<I',d,76)[0]
    prefix=bytearray(d[:120+c])
    struct.pack_into('<I',prefix,52,c+len(e))
    struct.pack_into('<I',prefix,84,len(e))
    parts[b'DATA']=prefix+e
    return resource(parts.items())
