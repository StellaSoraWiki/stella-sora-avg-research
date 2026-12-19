"""Read UnityFS v7+ directory records without loading asset payloads."""
import json
import struct
import sys
from pathlib import Path
from lz4.block import decompress


def directory(path):
    with path.open('rb') as stream:
        header = stream.read(256)
        if not header.startswith(b'UnityFS\0') or int.from_bytes(header[8:12], 'big') < 7:
            raise ValueError('unsupported header')
        pos = header.index(b'\0', header.index(b'\0', 12)+1)+1
        size, packed, raw, flags = struct.unpack_from('>QIII', header, pos)
        if size != path.stat().st_size or raw > 64000000 or packed > size:
            raise ValueError('invalid sizes')
        stream.seek(size-packed if flags & 128 else (pos+35)//16*16)
        data = stream.read(packed)
        if flags & 63 in (2, 3):
            data = decompress(data, uncompressed_size=raw)
        elif flags & 63:
            raise ValueError('unsupported compression')
        pos = 20 + 10 * struct.unpack_from('>I', data, 16)[0]
        count = struct.unpack_from('>I', data, pos)[0]
        pos += 4
        names = []
        for _ in range(count):
            pos += 20
            end = data.index(b'\0', pos)
            names.append(data[pos:end].decode())
            pos = end+1
        return names


if __name__ == '__main__':
    owners, errors = {}, {}
    paths = sorted(Path(sys.argv[1]).rglob('*.unity3d'))
    for path in paths:
        try:
            for name in directory(path):
                owners.setdefault(name, []).append(str(path))
        except Exception as exc:
            errors[str(path)] = str(exc)
    Path(sys.argv[2]).write_text(json.dumps(dict(scanned=len(paths), errors=errors, owners=owners), indent=2)+'\n')
    print(len(paths), len(errors), len(owners))
