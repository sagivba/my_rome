"""Create two original geometric PNG fixtures using Python's standard library."""
from pathlib import Path
from struct import pack
import sys
from zlib import compress, crc32


def chunk(kind, data):
    return pack('>I', len(data)) + kind + data + pack('>I', crc32(kind + data))


def pixels(which, x, y):
    if which == 'Coast':
        if (x - 40) ** 2 + (y - 20) ** 2 < 9 ** 2:
            return 233, 248, 242
        if y > 35 and ((y - 35 + abs(x - 33) // 5) % 11) < 4:
            return 142, 222, 209
        return 20, 99, 102
    if (x - 17) ** 2 + (y - 21) ** 2 < 8 ** 2:
        return 255, 231, 188
    if y >= 36 + abs(x - 39) // 2:
        return 236, 164, 104
    return 129, 59, 32


def image(which):
    size = 64
    lines = [b'\0' + bytes(channel for x in range(size) for channel in pixels(which, x, y))
             for y in range(size)]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', pack('>2I5B', size, size, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', compress(b''.join(lines))) + chunk(b'IEND', b''))


if __name__ == '__main__':
    directory = Path(sys.argv[1]) / 'assets/images'
    directory.mkdir(parents=True, exist_ok=True)
    for design in ('Coast', 'Desert'):
        (directory / f'Synthetic-{design}.png').write_bytes(image(design))
