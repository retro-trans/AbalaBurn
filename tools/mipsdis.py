"""MIPS disassembly helper: py mipsdis.py <file> <file_off> <vaddr> <count>"""
import sys
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN
def dis(data, off, va, n):
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN); md.skipdata = True
    for i in md.disasm(data[off:off+n*4], va):
        print(f'{i.address:08x} {int.from_bytes(i.bytes,"little"):08x} {i.mnemonic:8} {i.op_str}')
if __name__ == '__main__':
    a = sys.argv
    dis(open(a[1],'rb').read(), int(a[2],16), int(a[3],16), int(a[4]))
