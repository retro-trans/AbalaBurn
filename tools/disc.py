"""Read-only access to the MODE2/2352 PS1 image."""
import struct
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'AbalaBurn (Japan).bin'
SHA1 = 'f82d18cefb72c5400139a3dea1bda317bd2abc25'

class Disc:
    def __init__(self, path=SRC):
        self.f = open(path, 'rb')
        self.f.seek(0, 2)
        self.sectors = self.f.tell() // 2352
    def raw(self, lba, n=1):
        self.f.seek(lba * 2352)
        return self.f.read(2352 * n)
    def read(self, lba, size):
        """User data (2048 bytes per Form 1 sector)."""
        n = (size + 2047) // 2048
        r = self.raw(lba, n)
        return b''.join(r[i*2352+24:i*2352+24+2048] for i in range(n))[:size]
    def subheader(self, lba):
        return self.raw(lba)[16:20]
