"""Codec for the Melis VIFT bitmap font (apps/Font30_2Bit.vft): 30 px, 2 bpp. See docs/05-ui-resources.md."""
import zlib,struct
H=30
def load(path):
    d=open(path,'rb').read()
    hdr=d[:0x18]; ilen=struct.unpack_from('<I',d,0x10)[0]
    idx=zlib.decompress(d[0x18:0x18+ilen]); G=0x18+ilen
    E=[struct.unpack_from('<HHI',idx,cp*8) for cp in range(65536)]
    return d,hdr,E,G
def decode(raw,w):
    bits=''.join(f'{b:08b}' for b in raw)
    return [[int(bits[(r*w+c)*2:(r*w+c)*2+2],2) for c in range(w)] for r in range(H)]
def encode(px,w):
    bits=''.join(f'{v:02b}' for row in px for v in row)
    n=(w*H*2)//8+1; bits=bits.ljust(n*8,'0')
    return bytes(int(bits[i:i+8],2) for i in range(0,n*8,8))
def glyph(d,E,G,cp):
    w,c,o=E[cp]
    if not c: return None
    return w,decode(zlib.decompress(d[G+o:G+o+c]),w)
