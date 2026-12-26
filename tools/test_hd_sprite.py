#!/usr/bin/env python3
"""test_hd_sprite.py DISC.cue - the C code that enlarges a car while the game runs (mods/plugins/gta_hd_sprite.c) must give the
same bytes as gta_hdpack.py. Every vehicle of the three cities, as it is and with its damage and doors laid over it."""
import ctypes
import os
import struct
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gta_hdpack as tool


def entries(archive):
    count = struct.unpack_from('<I', archive, 0x18)[0]
    at = archive.index(b'TRTS', 0x38 + 40 * count) + 8
    for i in range(count):
        offset, size, name, index, kind = struct.unpack_from('<IIHHH', archive, 0x38 + 40 * i)
        start = at + struct.unpack_from('<I', archive, at + 4 + 4 * name)[0]
        yield archive[start:archive.index(b'\0', start)].decode(), offset + 8, size, index, kind


def vehicles(archive):
    """(sprite number, width, height, texels, colours, [deltas]) for each vehicle that has deltas."""
    listed = list(entries(archive))
    by_index = {e[3]: e for e in listed}
    part = {n: archive[o:o + s] for n, o, s, _, _ in listed if n in ('CAR_INFO', 'DELTA_INFO')}
    folder, rects = '', []
    for name, offset, size, _, kind in listed:
        if kind == tool.KIND_FOLDER:
            folder = name
        if kind == tool.KIND_INDEX and folder == 'SPRITE_GFX':
            rects = [struct.unpack_from('<4B3H', archive, offset + 12 * i) for i in range(size // 12)]
    info, deltas, i = part['CAR_INFO'], part['DELTA_INFO'], 2
    while i + 16 <= len(info):
        n, (s, o, s2, o2) = info[i - 1], struct.unpack_from('<IIII', info, i)
        if not (0 < n <= 33 and 0 < s < 4000 and o < len(deltas) and (o + s == o2 or n < 3) and s2 < 4000):
            i += 2
            continue
        start, found = i - 2, []
        while len(found) < n:
            s, o = struct.unpack_from('<II', info, i)
            if not s or o + s > len(deltas):
                break
            found.append(deltas[o:o + s])
            i += 8
        number = 56 + struct.unpack_from('<H', info, start - 0x5a + 6)[0]     # 56: the first car among the sprites
        w, h, x, y, page, palette, colour = rects[number]
        if page not in by_index or palette not in by_index:
            continue
        at = by_index[page][1]
        px = [archive[at + (y + r) * 128 + (x + c) // 2] >> (x + c) % 2 * 4 & 15 for r in range(h) for c in range(w)]
        yield number, w, h, px, struct.unpack_from('<16H', archive, by_index[palette][1] + 2 * colour), found


def lay(px, wide, h, delta):
    i = 0
    while i < len(delta):
        x, y, n = delta[i:i + 3]
        for j in range(n):
            if x + j < wide and y < h:
                px[y * wide + x + j] = delta[i + 3 + j // 2] >> j % 2 * 4 & 15
        i += 3 + (n + 1) // 2


def by_tool(px, wide, w, h, colours):
    part = [v for r in range(h) for v in px[r * wide:r * wide + w]]
    part = tool.smooth(tool.scale2x(part, w, h, tool.looks_like(colours)), w * 2, h * 2, colours, 2)
    out = bytearray(v for y in range(h * 4) for x in range(wide * 4) for v in (lambda t: (t, 0, 0, 255 if t else 0))(px[y // 4 * wide + x // 4]))
    for y in range(h * 4):
        for x in range(w * 4):
            v = part[y * w * 4 + x]
            at = (y * wide * 4 + x) * 4
            out[at:at + 4] = (v, 0, 0, 255 if colours[v] else 0)
    return bytes(out)


def main():
    disc = tool.Disc(sys.argv[1])
    with tempfile.TemporaryDirectory() as folder:
        lib = os.path.join(folder, 'sprite.so')
        subprocess.run([os.environ.get('CC', 'cc'), '-O2', '-ffp-contract=off', '-shared', '-fPIC', '-o', lib,
                        os.path.join(HERE, '..', 'mods', 'plugins', 'gta_hd_sprite.c'), '-lm'], check=True)
        make = ctypes.CDLL(lib).gta_hd_sprite
        done = bad = 0
        slowest = total = 0.0
        step = int(os.environ.get('STEP', '1'))
        for name in ('NYC.VSR', 'MIAMI.VSR', 'SANB.VSR'):
            for k, (number, w, h, base, colours, deltas) in enumerate(vehicles(disc.read(*disc.files[name]))):
                if k % step:
                    continue
                wide = (w + 3) // 4 * 4
                for mask in (0, 1, 0b1001010, 0b10000111111):           # whole, one dent, a door with dents, everything
                    px = [v for r in range(h) for v in base[r * w:(r + 1) * w] + [0] * (wide - w)]
                    for i, delta in enumerate(deltas):
                        if mask >> i & 1:
                            lay(px, wide, h, delta)
                    words = struct.unpack('<%dH' % (wide // 4 * h), bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2)))
                    out = ctypes.create_string_buffer(wide * h * 64)
                    start = time.perf_counter()
                    ok = make((ctypes.c_uint16 * len(words))(*words), wide // 4, w, h, (ctypes.c_uint16 * 16)(*colours), out)
                    took = time.perf_counter() - start
                    slowest, total, done = max(slowest, took), total + took, done + 1
                    if not ok or out.raw != by_tool(px, wide, w, h, colours):
                        bad += 1
                        print('%s sprite %d (%dx%d) deltas %s: not the same' % (name, number, w, h, bin(mask)))
    print('%d pictures, %d not the same; C: %.2f ms each, %.2f ms at most' % (done, bad, total / max(done, 1) * 1000, slowest * 1000))
    sys.exit(bool(bad) or not done)


if __name__ == '__main__':
    main()
