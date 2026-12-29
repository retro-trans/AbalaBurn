"""Cutscene script files: u32 offsets[n], then n-1 NUL-terminated cp932 strings
padded to 2 bytes; the last offset points at the FFFF end mark. offsets[0] == 4*n."""
import struct
END = b'\xff\xff'
def parse(b):
    """Return list of strings (bytes, end mark excluded), or None if not a script file."""
    if len(b) < 8: return None
    first = struct.unpack('<I', b[:4])[0]
    if first % 4 or not 8 <= first < len(b): return None
    off = struct.unpack('<%dI' % (first // 4), b[:first])
    if any(o >= len(b) for o in off) or list(off) != sorted(off): return None
    if b[off[-1]:off[-1]+2] != END: return None
    out = []
    for o in off[:-1]:
        e = b.find(b'\0', o)
        if e < 0: return None
        out.append(b[o:e])
    return out
def build(strs):
    pos = 4*(len(strs)+1); tab = []; body = b''
    for s in strs:
        tab.append(pos + len(body)); x = s + b'\0'
        body += x + b'\0' * (len(x) & 1)
    tab.append(pos + len(body))
    return struct.pack('<%dI' % len(tab), *tab) + body + END
