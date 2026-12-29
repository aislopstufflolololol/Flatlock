from pack import *
import json

WHITE=b'materials/default/default_mask_tga_344101f8.vtex'
BLACK=b'materials/default/default_black_mask_tga_e7be3cc.vtex'
BLACK_ID=0x1fb058b82ca87a2d
def neutral(b):
    parts=dict(block(b,i) for i in range(16,64,12))
    d=parts[b'DATA']
    x,y=unpack(b)
    n=struct.unpack_from('<I',d,28)[0]
    strings=x[:n].split(b'\0')
    flags=bytearray(y)
    first=unlit_index(d,x,y)
    # Use the existing constant-zero float slot. Neither layout uses highlight inversion.
    params=[p for p in strings[strings.index(b'm_floatParams')+1:strings.index(b'm_vectorParams')] if p!=b'm_flValue']
    offset=flags.index(bytes([24,9]),first)+3+2*params.index(b'g_flInvertHighlight1')
    assert flags[offset]==17
    strings[strings.index(b'g_flInvertHighlight1')]=b'g_flModelTintAmount'
    # Material tint must remain independent of the per-instance mask.
    if b'F_ALPHA_TEST' in strings:
        assert strings[10:12]==[b'g_bMaskColorTint1',b'g_bMaskVertexColorTint1']
        assert flags[first+6:first+9]==bytes([16,6,16])
        flags[first+6]=flags[first+8]=15
    else:
        assert strings[8]==b'g_bNoEnvMapOcclusion' and flags[first+2]==15
        strings[8]=b'g_bMaskColorTint1'
    assert b'g_tTintMask' in strings
    refs=links(parts[b'RERL'])
    del refs[WHITE]
    refs[BLACK]=BLACK_ID
    parts[b'RERL']=link_table(refs)
    strings=[BLACK if s==WHITE else s for s in strings]
    names=b'\0'.join(strings)
    count=x[(n+3)&~3:((n+3)&~3)+4]
    assert int.from_bytes(count,'little')==len(strings)-1
    raw=names+bytes(-len(names)%4)+count
    raw+=bytes(-len(raw)%8)+x[-224:]
    c=lz.compress(raw,store_size=False)
    e=lz.compress(bytes(flags),store_size=False)
    header=bytearray(d[:120])
    for off,val in [(28,len(names)),(48,len(raw)+len(flags)),(52,len(c)+len(e)),(72,len(raw)),(76,len(c)),(84,len(e))]:
        struct.pack_into('<I',header,off,val)
    parts[b'DATA']=header+c+e
    result=resource(parts.items())
    assert unpack(result)==(raw,bytes(flags)) and tint(result)==tint(b) and finish(result)=='Flat'
    return result
