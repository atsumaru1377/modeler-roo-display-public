"""Remove nonessential PNG text, time and EXIF chunks before publication."""
from pathlib import Path
import struct
import sys

DROP = {b'tEXt', b'iTXt', b'zTXt', b'tIME', b'eXIf'}
for root in map(Path, sys.argv[1:]):
    for path in ([root] if root.is_file() else root.rglob('*.png')):
        data = path.read_bytes()
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError(path)
        pos = 8
        chunks = []
        while pos < len(data):
            length = struct.unpack_from('>I', data, pos)[0]
            end = pos + 12 + length
            if end > len(data):
                raise ValueError(f'truncated PNG: {path}')
            tag = data[pos+4:pos+8]
            if tag not in DROP:
                chunks.append(data[pos:end])
            pos = end
        if pos != len(data):
            raise ValueError(f'trailing bytes: {path}')
        cleaned = data[:8] + b''.join(chunks)
        if cleaned != data:
            path.write_bytes(cleaned)
