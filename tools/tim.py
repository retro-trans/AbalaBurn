"""TIM decode to PIL. A file may hold several TIMs back to back."""
import struct
import numpy as np
from PIL import Image
def c16(a):
    a = np.asarray(a, dtype=np.uint16)
    rgb = np.stack([(a & 31) << 3, (a >> 5 & 31) << 3, (a >> 10 & 31) << 3], -1).astype(np.uint8)
    return rgb
def tims(b):
    """Yield dict(off,end,bpp,clut,img xywh,pix)."""
    o = 0
    while o + 12 <= len(b):
        if b[o:o+4] != b'\x10\0\0\0' or struct.unpack('<I', b[o+4:o+8])[0] not in (0, 1, 2, 3, 8, 9): o += 4; continue
        fl = struct.unpack('<I', b[o+4:o+8])[0]; p = o+8; cl = None; cr = None
        try:
            if fl & 8:
                n, x, y, w, h = struct.unpack('<I4H', b[p:p+12])
                if n != 12+w*h*2 or p+n > len(b): o += 4; continue
                cl = np.frombuffer(b[p+12:p+n], '<u2').reshape(h, w); cr = (x, y, w, h); p += n
            n, x, y, w, h = struct.unpack('<I4H', b[p:p+12])
            if n < 12+w*h*2 or w*h == 0 or p+12+w*h*2 > len(b): o += 4; continue
        except struct.error: break
        yield dict(off=o, end=p+n, bpp=[4, 8, 16, 24][fl & 3], clut=cl, crect=cr, rect=(x, y, w, h),
                   pixoff=p+12, pix=np.frombuffer(b[p+12:p+12+w*h*2], np.uint8).reshape(h, w*2))
        o = p+n
def image(t, row=0):
    p = t['pix']
    if t['bpp'] == 16: return Image.fromarray(c16(p.reshape(p.shape[0], -1, 2).copy().view('<u2')[..., 0]))
    if t['bpp'] == 4: p = np.stack([p & 15, p >> 4], -1).reshape(p.shape[0], -1)
    if t['clut'] is None: return Image.fromarray((p * (17 if t['bpp'] == 4 else 1)).astype(np.uint8)).convert('RGB')
    c = t['clut'].reshape(-1); base = row * (16 if t['bpp'] == 4 else 256)
    return Image.fromarray(c16(c)[np.minimum(p.astype(int)+base, len(c)-1)])
