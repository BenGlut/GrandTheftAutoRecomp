"""selftest_launcher.py: run gta_hdpack.py the way the launcher does (stdin held open) on a made-up disc of 48 texture pages: a cancel, a whole
pack, a cancel over that pack, then a folder that holds somebody else's pack. No game data. Used by the checks and the kit tests."""
import os, struct, subprocess, sys, tempfile, time
here = os.path.dirname(os.path.abspath(__file__)); TOOL = os.path.join(os.path.dirname(here), 'gta_hdpack.py'); IMG = 'gta-texture-replacements'; N = 48


def archive():
    """A .VSR archive: a TILE_GFX folder, one palette, N pages of 256 x 256 texels in 256 colours, each cut in 16 tiles."""
    entries, blobs = [], []                              # entries: (kind, index, name, blob, height, bits)
    pal = struct.pack('<256H', 0, *[0x8000 | (n * 2114) & 0x7fff for n in range(1, 256)])
    entries += [(22, 0, 0, b'', 0, 0), (27, 1, 0, pal, 0, 0)]
    rects = b''.join(struct.pack('<4B3H', 64, 64, x, y, 2 + k, 1, 0) for k in range(N) for y in range(0, 256, 64) for x in range(0, 256, 64))
    entries += [(25, 2 + k, 0, bytes((x * 7 + y * 3 + k * 5 + (x * y * k >> 5)) & 255 for y in range(256) for x in range(256)), 256, 8) for k in range(N)]
    entries.append((26, 2 + N, 0, rects, 0, 0))
    names = b'TRTS' + bytes(4) + struct.pack('<II', 1, 8) + b'TILE_GFX\0' + bytes(3)
    at, table = 0x38 + 40 * len(entries) + len(names), b''
    for kind, index, name, blob, height, bits in entries:
        table += struct.pack('<IIHHH', at, len(blob), name, index, kind).ljust(24, b'\0') + struct.pack('<III', 256, height, bits) + bytes(4)
        blobs.append(struct.pack('<II', 0, len(blob)) + blob); at += len(blobs[-1])
    return (b'3RSV'.ljust(0x18, b'\0') + struct.pack('<I', len(entries))).ljust(0x38, b'\0') + table + names + b''.join(blobs)


def disc(path):
    """A plain ISO 9660 image with the game's program name and that archive."""
    files = {b'SLES_000.32;1': b'x', b'TEST.VSR;1': archive()}; sector, root, body = 19, b'', b''

    def record(name, start, size, flags):
        r = struct.pack('<BBIIII7xBBBHHB', 0, 0, start, 0, size, 0, flags, 0, 0, 1, 0, len(name)) + name
        r += bytes(len(r) & 1); return bytes([len(r)]) + r[1:]
    for name, data in files.items():
        root += record(name, sector, len(data), 0); data = data.ljust((len(data) + 2047) // 2048 * 2048, b'\0'); body += data; sector += len(data) // 2048
    root = record(b'\0', 18, 2048, 2) + record(b'\1', 18, 2048, 2) + root
    volume = (b'\1CD001\1'.ljust(156, b'\0') + record(b'\0', 18, 2048, 2)).ljust(2048, b'\0')
    with open(path, 'wb') as f: f.write(bytes(16 * 2048) + volume + b'\xffCD001\1'.ljust(2048, b'\0') + root.ljust(2048, b'\0') + body)


def start(src, out):
    return subprocess.Popen([sys.executable, '-I', '-B', TOOL, src, '--out', out, '--launcher'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def cancel(src, out):
    p = start(src, out)
    for line in p.stdout:
        if b'Making the HD pack: ' in line and b': 0 of' not in line: break
    else: raise SystemExit('the pack was finished before the cancel')
    t = time.time(); p.stdin.close(); rc = p.wait(20); return rc, time.time() - t


def pictures(out):
    return {n: open(os.path.join(out, IMG, n), 'rb').read() for n in sorted(os.listdir(os.path.join(out, IMG)))}


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as t:
        src, out = os.path.join(t, 'made up.iso'), os.path.join(t, 'pack'); disc(src)
        rc, s = cancel(src, out); left = os.path.isdir(out) and os.listdir(out); print('cancel: rc %d after %.1f s, left behind: %r' % (rc, s, left)); assert rc != 0 and not left
        t0 = time.time(); p = start(src, out); last = [line for line in p.stdout][-1]; rc = p.wait(60); one = pictures(out)
        print('whole run: rc %d, %d pictures, %.1f s, last %r' % (rc, len(one), time.time() - t0, last)); assert rc == 0 and len(one) == N and last.startswith(b'@1.000')
        assert all(d[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', d[16:24]) == (1024, 1024) for d in one.values()) and os.path.isfile(os.path.join(out, 'Hashes.ini'))
        rc, s = cancel(src, out); kept = pictures(out) == one and sorted(os.listdir(out)) == ['Hashes.ini', IMG, 'status.txt']; print('cancel over a whole pack: rc %d after %.1f s, pack kept: %s' % (rc, s, kept)); assert rc != 0 and kept
        other = os.path.join(t, 'other'); os.makedirs(os.path.join(other, IMG)); open(os.path.join(other, IMG, 'mine.png'), 'w').close(); p = start(src, other); p.communicate(timeout=60)
        print('pack of another tool: rc %d, kept: %r' % (p.returncode, os.listdir(os.path.join(other, IMG)))); assert p.returncode != 0 and os.listdir(os.path.join(other, IMG)) == ['mine.png']
    print('launcher check: OK')
