"""Build both reference packs locally from the installed game. Never edits Steam files."""
from engine import DEFAULT,ROLES,HERE,BASE,ORIGINAL,LEGACY_BASE,LEGACY_HASH,game_dir
from pack import *
from neutral import neutral
import json
import numpy as np
from PIL import Image

if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
base=index(game_dir()/'pak01_dir.vpk')
def ids(r):
    start,n=struct.unpack_from('<II',r)
    for j in range(n):
        i=start+j*16
        h,o=struct.unpack_from('<QQ',r,i)
        yield r[i+8+o:].split(b'\0')[0],h
def dependencies(names):
    names=sorted(set(names),key=lookup.get)
    r=bytearray(struct.pack('<II',8,len(names))+bytes(16*len(names)))
    for j,name in enumerate(names):
        i=8+j*16
        struct.pack_into('<QQ',r,i,lookup[name],len(r)-i-8)
        r+=name+b'\0'
    return r
def layout(k):
    b=read(base[k])
    parts=dict(block(b,i) for i in range(16,64,12))
    lookup.update(ids(parts[b'RERL']))
    return parts,unpack(b)
lookup={}
scene=layout('materials/dev/debug_physics_wireframe.vmat_c')
actor=layout('models/heroes_staging/prof_dynamo/materials/prof_dynamo_void.vmat_c')
def make(k,rgb,hero,cutout=None):
    parts,(x,y)=actor if hero else scene
    h=bytearray(parts[b'DATA'][:120])
    n=struct.unpack_from('<I',h,28)[0]
    s=x[:n].split(b'\0')
    s[1]=k[:-2].encode()
    if hero:
        s[52]=s[48]
        s[54]=b'materials/default/default_normal_tga_7be61377.vtex'
        s[58]=s[56]
        if cutout:
            assert s[8]==b'F_USE_STATUS_EFFECTS_PROXY' and s[9]==b'F_WRITE_DEPTH_BEFORE_ALPHA_BLENDING'
            s[8],s[9],s[52]=b'F_ALPHA_TEST',b'F_RENDER_BACKFACES',cutout
    names=b'\0'.join(s)
    # One uint string count, then aligned auxiliary double vectors.
    assert len(x)==((n+7)//4*4+7)//8*8+224
    aux=bytearray(x[-224:])
    assert struct.unpack_from('<3d',aux,32) in [(1.,1.,1.),(0.,0.,0.)]
    if hero:
        # KV3 constant doubles for fog and vertex tint. Keep status effects and depth.
        t=bytearray(y)
        start=len(t)-4-h[40]
        j=t.index(b'\x18\x09',start+5)+3
        for idx in (1,2,11,12):
            assert t[j+idx*2]==0x12
            t[j+idx*2]=0x11
        y=bytes(t)
    struct.pack_into('<3d',aux,64 if hero else 32,*[2*(v/255)**2.2 for v in rgb])
    raw=names+bytes(-len(names)%4)+struct.pack('<I',len(s)-1)
    raw+=bytes(-len(raw)%8)+aux
    c=lz.compress(raw,store_size=False)
    e=lz.compress(y,store_size=False)
    for off,val in [(28,len(names)),(48,len(raw)+len(y)),(52,len(c)+len(e)),(72,len(raw)),(76,len(c)),(84,len(e))]:
        struct.pack_into('<I',h,off,val)
    r=dependencies(p for p in s if p.endswith(b'.vtex'))
    result=resource([(b'RERL',r),(b'RED2',parts[b'RED2']),(b'DATA',h+c+e),(b'INSG',parts[b'INSG'])])
    assert unpack(result)==(raw,y)
    return result
def neutral_mask(key):
    # BC7 mode 6, constant grey and 16 alpha levels. Flip endpoints for the anchor texel.
    src=read(base[key])
    i,pos,d=data(src)
    w,h,depth,fmt,mips=struct.unpack_from('<3HBB',d,20)
    if fmt not in (1,2,20) or depth!=1:return None
    n=w*h//(2 if fmt==1 else 1)
    if len(src)-int.from_bytes(src[:4],'little')<n:return None
    img=Image.frombytes('RGBA',(w,h),src[-n:],'bcn',{1:1,2:3,20:7}[fmt]).getchannel('A')
    img.thumbnail((512,512),Image.Resampling.LANCZOS)
    w,h=img.size
    if w%4 or h%4:return None
    header=bytearray(src[:pos])
    struct.pack_into('<I',header,0,pos+40)
    struct.pack_into('<I',header,i+8,40)
    payload=[]
    while min(img.size)>=4:
        a=np.asarray(img)
        rows,cols=a.shape
        levels=((a.astype('uint16')+8)//17).reshape(rows//4,4,cols//4,4).transpose(0,2,1,3).reshape(-1,16).astype('<u8')
        swap=levels[:,0]>=8
        levels[swap]=15-levels[swap]
        blocks=np.zeros((len(levels),2),dtype='<u8')
        blocks[:,0]=64|(93*129<<7)|(93*129<<21)|(93*129<<35)|(1<<63)
        blocks[:,0]|=np.where(swap,127<<49,127<<56).astype('<u8')
        blocks[:,1]=1|(levels[:,0]<<1)
        for j in range(1,16):blocks[:,1]|=levels[:,j]<<(j*4)
        encoded=blocks.tobytes()
        decoded=np.asarray(Image.frombytes('RGBA',img.size,encoded,'bcn',7))
        assert np.all(decoded[:,:,:3]==187) and np.abs(decoded[:,:,3].astype(int)-a).max()<=11
        payload.append(encoded)
        if min(img.size)<8:break
        img=img.resize((cols//2,rows//2),Image.Resampling.BOX)
    return header+struct.pack('<HH4fHHHBBIII',1,0,.497,.497,.497,.5,w,h,1,20,len(payload),0,0,0)+b''.join(reversed(payload))


def build_references():
    extras=json.loads((HERE/'extras.json').read_text())
    files={}
    for k,role in ROLES.items():
        cutout=extras.get(k)
        if cutout:
            lookup.update(ids(block(read(base[k]),16)[1]))
        files[k]=make(k,bytes.fromhex(DEFAULT[role][1:]),role=='hero' or bool(cutout),cutout.encode() if cutout else None)
    for k,t in extras.items():
        if k not in ROLES:
            files[k]=neutral_mask(k) if t=='alpha' else read(base[t])
    original=archive(files)
    for k,role in ROLES.items():
        if role!='hero':files[k]=neutral(files[k])
    current=archive(files)
    for data_bytes,expected in ((original,LEGACY_HASH),(current,ORIGINAL)):
        if sha256(data_bytes).hexdigest()!=expected:
            raise ValueError('The installed game assets or dependencies differ from the tested build. No pack written.')
    LEGACY_BASE.write_bytes(original)
    BASE.write_bytes(current)
    print('Verified both reference packs. Open Flatlock to apply a palette.')

if __name__=='__main__':build_references()
