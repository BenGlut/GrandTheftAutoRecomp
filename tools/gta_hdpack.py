#!/usr/bin/env python3
"""gta_hdpack.py - make an HD texture pack for Grand Theft Auto (Europe, SLES-00032) from your own disc.

  python3 tools/gta_hdpack.py [disc .cue or .bin] [--out PACK FOLDER] [--jobs N] [--only ARCHIVE,...] [--replace]

Run from a set-up kit it needs no argument: it reads the disc in disc/ and writes the pack where the launcher looks for
it, build-release/mods/texture-packs/SLES-00032. The launcher runs it for you when you turn on "HD textures (from your
disc)" in its Mods page (OpenGL); this is the command line version.
Python 3.9 or newer, standard library only. Keep the pack on your machine: it is made from the game's artwork.

The game's textures are pages of 256 x 256 texels with 16 or 256 colours, in .VSR archives. An index gives the rectangle
and the palette of each tile, sprite and letter. Each one is enlarged 4 times on its own, so nothing bleeds between
neighbours. The result is stored as palette indices (one image per page, named after the CRC-32 of the page): it follows
every palette the game uses with it, such as the car and clothing colours.
"""
import argparse
import multiprocessing
import os
import re
import shutil
import struct
import sys
import tempfile
import threading
import time
import zlib

VERSION = 2                                              # raise it when the pictures change: the launcher then makes the pack again
SCALE = 4
PAGE_WIDTH = 256
# Pictures without a palette that stand in the programs: file, offset, width, height, CRC-32 (that is also their name in the pack).
STRAIGHT = [('SLES_000.32', 0x1088, 512, 240, 0x07bdda4e),   # the legal text of the start
            ('GTA.EXE', 0x2b030, 16, 16, 0xe4cb9653)]        # the empty box of the "load game" page
KIND_FOLDER, KIND_PAGE, KIND_INDEX, KIND_PALETTES = 22, 25, 26, 27
PACK_DIR = 'gta-texture-replacements'
GAME_ID = 'SLES-00032'


# ---------------------------------------------------------------- disc

class Disc:
    """ISO 9660 reader for the data track (raw 2352-byte sectors or plain 2048-byte ones)."""

    def __init__(self, path):
        if path.lower().endswith('.cue'):
            path = self.first_file(path)
        self.f = open(path, 'rb')
        self.f.seek(0)
        raw = self.f.read(12) == b'\0' + b'\xff' * 10 + b'\0'
        self.size, self.skip = (2352, 24) if raw else (2048, 0)
        volume = self.read(16, 2048)
        if volume[1:6] != b'CD001':
            sys.exit('%s: not a PlayStation disc image (use the .cue or the first .bin track)' % path)
        self.files = {}
        self.walk(*self.extent(volume[156:190]))

    @staticmethod
    def first_file(cue):
        with open(cue, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line.upper().startswith('FILE'):
                    name = line.split('"')[1] if '"' in line else line.split()[1]
                    return os.path.join(os.path.dirname(cue), name)
        sys.exit('%s: no FILE line' % cue)

    @staticmethod
    def extent(record):
        return struct.unpack_from('<I', record, 2)[0], struct.unpack_from('<I', record, 10)[0]

    def read(self, sector, size):
        out = []
        for i in range((size + 2047) // 2048):
            self.f.seek((sector + i) * self.size + self.skip)
            out.append(self.f.read(2048))
        return b''.join(out)[:size]

    def walk(self, sector, size):
        data, i = self.read(sector, size), 0
        while i < len(data):
            n = data[i]
            if n == 0:
                i = (i // 2048 + 1) * 2048
                continue
            record = data[i:i + n]
            name = record[33:33 + record[32]].decode('ascii', 'replace').split(';')[0]
            if name not in ('\0', '\x01'):
                if record[25] & 2:
                    self.walk(*self.extent(record))
                else:
                    self.files[name.upper()] = self.extent(record)
            i += n


# ---------------------------------------------------------------- .VSR archives

def pages(archive):
    """Yields (bits per texel, height, page bytes, [(x, y, w, h, palette, is_tile)]) for each texture page."""
    count = struct.unpack_from('<I', archive, 0x18)[0]
    if 0x38 + 40 * count > len(archive):
        return                                           # GTAMOG.VSR has another layout and no textures
    entries = []
    for i in range(count):
        offset, size, name, index, kind = struct.unpack_from('<IIHHH', archive, 0x38 + 40 * i)
        width, height, bits = struct.unpack_from('<III', archive, 0x38 + 40 * i + 24)
        entries.append((offset + 8, size, name, index, kind, height, bits))
    if not any(e[4] == KIND_INDEX for e in entries):
        return                                           # sounds, texts, demos
    by_index = {e[3]: e for e in entries}
    names_at = archive.index(b'TRTS', 0x38 + 40 * count) + 8     # the string table follows the directory

    def text(name):
        at = names_at + struct.unpack_from('<I', archive, names_at + 4 + 4 * name)[0]
        return archive[at:archive.index(b'\0', at)]

    parts, tiles = {}, False
    for offset, size, name, _, kind, _, _ in entries:
        if kind == KIND_FOLDER:
            tiles = text(name) == b'TILE_GFX'
        if kind != KIND_INDEX:
            continue
        for i in range(struct.unpack_from('<I', archive, offset - 4)[0] // 12):
            w, h, x, y, page, palette, colour = struct.unpack_from('<4B3H', archive, offset + 12 * i)
            if page not in by_index or palette not in by_index:
                continue                                 # an empty glyph
            rect = (x, y, w or 256, h or 256)
            parts.setdefault(page, {}).setdefault(rect, (palette, colour, tiles))
    for page, rects in parts.items():
        offset, size, _, _, _, height, bits = by_index[page]
        if bits not in (4, 8):
            continue
        todo = []
        for (x, y, w, h), (palette, colour, tile) in sorted(rects.items()):
            start, length = by_index[palette][0] + 2 * colour, by_index[palette][1] - 2 * colour
            n = min(1 << bits, length // 2)
            colours = struct.unpack_from('<%dH' % n, archive, start) + (0,) * ((1 << bits) - n)
            todo.append((x, y, min(w, 256 - x), min(h, height - y), colours, tile))
        yield bits, height, archive[offset:offset + size], todo


# ---------------------------------------------------------------- enlarging (palette index in, palette index out)

def looks_like(colours, tolerance=3.0):
    memo = {}

    def lab(v):
        r, g, b = v & 31, v >> 5 & 31, v >> 10 & 31
        return .299 * r + .587 * g + .114 * b, r - g, b - g

    def near(a, b):
        if a == b:
            return True
        key = (a, b) if a < b else (b, a)
        same = memo.get(key)
        if same is None:
            p, q = colours[a], colours[b]
            if (p == 0) != (q == 0):
                same = False
            else:
                p, q = lab(p), lab(q)
                same = abs(p[0] - q[0]) * 2 + (abs(p[1] - q[1]) + abs(p[2] - q[2])) / 2 <= tolerance
            memo[key] = same
        return same
    return near


def scale2x(px, w, h, near):
    """Scale2x with a colour tolerance: turns staircases into diagonals."""
    out, wide = [0] * (w * h * 4), w * 2
    for y in range(h):
        row = y * w
        up = row - w if y else row
        down = row + w if y < h - 1 else row
        o = y * 2 * wide
        for x in range(w):
            e = px[row + x]
            b, k = px[up + x], px[down + x]
            d = px[row + x - 1] if x else e
            f = px[row + x + 1] if x < w - 1 else e
            e0 = e1 = e2 = e3 = e
            if b != k and d != f and not near(b, k) and not near(d, f):
                if near(d, b): e0 = d
                if near(b, f): e1 = f
                if near(d, k): e2 = d
                if near(k, f): e3 = f
            i = o + x * 2
            out[i], out[i + 1], out[i + wide], out[i + wide + 1] = e0, e1, e2, e3
    return out


def taps(scale):
    """Mitchell-Netravali filter: four (source offset, weight) pairs for each position inside a source texel."""
    b = c = 1 / 3

    def k(x):
        x = abs(x)
        if x < 1:
            return ((12 - 9 * b - 6 * c) * x ** 3 + (-18 + 12 * b + 6 * c) * x * x + 6 - 2 * b) / 6
        if x < 2:
            return ((-b - 6 * c) * x ** 3 + (6 * b + 30 * c) * x * x + (-12 * b - 48 * c) * x + 8 * b + 24 * c) / 6
        return 0.0
    out = []
    for i in range(scale):
        at = (i + .5) / scale - .5
        first = int(at // 1) - 1
        out.append([(first + j, k(at - first - j)) for j in range(4)])
    return out


def fill_pinholes(px, w, h, colours):
    """Lone transparent texels in an almost solid tile (the black of the original palette) take the darkest colour around
    them: once the rest is smooth they would stand out as black dots. Fences and trees have more holes and stay as they are."""
    holes = [i for i, v in enumerate(px) if not colours[v]]
    if not holes or len(holes) * 16 > len(px):
        return px
    out = list(px)
    for i in holes:
        x, y = i % w, i // w
        ring = [px[j * w + k] for j in range(max(y - 1, 0), min(y + 2, h)) for k in range(max(x - 1, 0), min(x + 2, w))]
        ring = [v for v in ring if colours[v]]
        if len(ring) >= 5:
            out[i] = min(ring, key=lambda v: .299 * (colours[v] & 31) + .587 * (colours[v] >> 5 & 31) + .114 * (colours[v] >> 10 & 31))
    return out


def undither(px, w, h, colours, reach=3.6):
    """Colours as (r, g, b, coverage), each texel averaged with the neighbours of nearly the same colour: the dithering of
    the 16-colour originals melts into gradients, real edges stay."""
    rgb = [(v & 31, v >> 5 & 31, v >> 10 & 31, 1.0 if v else 0.0) for v in colours]
    share, out = {}, []

    def weight(a, b):
        if not colours[a] or not colours[b]:
            return 0.0
        p, q = rgb[a], rgb[b]
        off = .299 * abs(p[0] - q[0]) + .587 * abs(p[1] - q[1]) + .114 * abs(p[2] - q[2])
        off += .15 * (abs(p[0] - p[1] - q[0] + q[1]) + abs(p[2] - p[1] - q[2] + q[1]))
        return max(0.0, 1 - off / reach)
    ring = [(-1, -1, .5), (0, -1, 1), (1, -1, .5), (-1, 0, 1), (1, 0, 1), (-1, 1, .5), (0, 1, 1), (1, 1, .5)]
    for y in range(h):
        for x in range(w):
            me = px[y * w + x]
            r, g, b, cover = rgb[me]
            total = 1.0
            for dx, dy, k in ring:
                other = px[min(max(y + dy, 0), h - 1) * w + min(max(x + dx, 0), w - 1)]
                if other == me:
                    f = k
                else:
                    f = share.get((me, other))
                    if f is None:
                        f = share[me, other] = weight(me, other)
                    f *= k
                if f:
                    q = rgb[other]
                    r += q[0] * f; g += q[1] * f; b += q[2] * f; total += f
            out.append((r / total, g / total, b / total, cover))
    return out


def smooth(px, w, h, colours, scale, texels=None):
    """Interpolates the colours, then goes back to the palette: to a colour found around the texel or, with 16 colours,
    to another palette entry when that one is clearly closer (the artist's own colour ramps)."""
    weights = taps(scale)
    rgb = [(v & 31, v >> 5 & 31, v >> 10 & 31, 1.0 if v else 0.0) for v in colours]
    others = [i for i, v in enumerate(colours) if v] if len(colours) <= 16 else []
    clear = colours.index(0) if 0 in colours else 0
    texels = texels or [rgb[v] for v in px]
    rows = []
    for y in range(h):
        line, row = texels[y * w:(y + 1) * w], []
        for x in range(w):
            for pairs in weights:
                r = g = b = c = 0.0
                for o, k in pairs:
                    q = line[min(max(x + o, 0), w - 1)]
                    k *= q[3]
                    r += q[0] * k; g += q[1] * k; b += q[2] * k; c += k
                row.append((r, g, b, c))
        rows.append(row)
    out, memo = [], {}
    for y in range(h):
        lines = [px[min(max(y + o, 0), h - 1) * w:][:w] for o in (-1, 0, 1)]
        around = []
        for x in range(w):
            near = set()
            for line in lines:
                near.update(line[max(x - 1, 0):x + 2])
            around.append(tuple(sorted(i for i in near if colours[i])))
        for pairs in weights:
            (r0, k0), (r1, k1), (r2, k2), (r3, k3) = [(rows[min(max(y + o, 0), h - 1)], k) for o, k in pairs]
            for x in range(w * scale):
                near = around[x // scale]
                a, b, c, d = r0[x], r1[x], r2[x], r3[x]
                cover = a[3] * k0 + b[3] * k1 + c[3] * k2 + d[3] * k3
                if cover < .5 or not near:
                    out.append(clear)
                    continue
                if len(near) == 1 and not others:
                    out.append(near[0])
                    continue
                red = (a[0] * k0 + b[0] * k1 + c[0] * k2 + d[0] * k3) / cover
                green = (a[1] * k0 + b[1] * k1 + c[1] * k2 + d[1] * k3) / cover
                blue = (a[2] * k0 + b[2] * k1 + c[2] * k2 + d[2] * k3) / cover
                key = (int(red * 2), int(green * 2), int(blue * 2), near)
                best = memo.get(key)
                if best is None:
                    least = 1e9
                    for i in others or near:
                        q = rgb[i]
                        off = .299 * (q[0] - red) ** 2 + .587 * (q[1] - green) ** 2 + .114 * (q[2] - blue) ** 2
                        if i not in near:
                            off = off * 3 + .15
                        if off < least:
                            least, best = off, i
                    memo[key] = best
                out.append(best)
    return out


def straight(words, w, h):
    """A picture without a palette (16 bits a texel): the colours interpolated, then moved towards the darkest or the lightest
    texel around, so that letters which were smooth already get a sharper edge instead of a wider blur. Returns RGBA bytes."""
    rgb = {v: ((v & 31) * 255 / 31, (v >> 5 & 31) * 255 / 31, (v >> 10 & 31) * 255 / 31) for v in set(words)}
    light = {v: .299 * c[0] + .587 * c[1] + .114 * c[2] for v, c in rgb.items()}
    solid = {v: bytes((int(c[0] + .5), int(c[1] + .5), int(c[2] + .5), 255 if v else 0)) for v, c in rgb.items()}
    weights, out = taps(SCALE), bytearray()
    for y in range(h):
        lines = [words[min(max(y + o, 0), h - 1) * w:][:w] for o in range(-2, 3)]
        rows = [bytearray() for _ in weights]
        for x in range(w):
            xs = [min(max(x + o, 0), w - 1) for o in range(-2, 3)]
            near = {line[i] for line in lines[1:4] for i in xs[1:4]}
            if len(near) == 1 or (0 in near and len(near) == 2):                 # flat, or cut out of nothing: no blend
                texel = solid[lines[2][x]] * SCALE
                for row in rows:
                    row += texel
                continue
            low, high = min(near, key=light.get), max(near, key=light.get)
            a, b, span = rgb[low], rgb[high], light[high] - light[low]
            for row, down in zip(rows, weights):
                for across in weights:
                    level = sum(light[lines[j + 2][xs[i + 2]]] * k * m for j, k in down for i, m in across)
                    t = min(max(((level - light[low]) / span - .5) * 1.7 + .5, 0), 1) if span else 0
                    row += bytes((int(a[0] + (b[0] - a[0]) * t + .5), int(a[1] + (b[1] - a[1]) * t + .5),
                                  int(a[2] + (b[2] - a[2]) * t + .5), 255 if lines[2][x] else 0))
        for row in rows:
            out += row
    return bytes(out)


# ---------------------------------------------------------------- pack

def write_png(path, w, h, rgba):
    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    raw = b''.join(b'\0' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) +
                chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def make_page(job):
    path, bits, height, data, rects = job
    if bits == 16:
        wide = rects[0][2]
        write_png(path, wide * SCALE, height * SCALE, straight(struct.unpack('<%dH' % (wide * height), data), wide, height))
        return
    px = [v for b in data for v in (b & 15, b >> 4)] if bits == 4 else list(data)
    wide = PAGE_WIDTH * SCALE
    # Texels outside every rectangle keep their value, simply enlarged.
    image = bytearray()
    for y in range(height):
        line = b''.join(bytes((v, 0, 0, 255 if v else 0)) * SCALE for v in px[y * PAGE_WIDTH:(y + 1) * PAGE_WIDTH])
        image += line * SCALE
    for x, y, w, h, colours, tile in rects:
        part = [v for r in range(y, y + h) for v in px[r * PAGE_WIDTH + x:r * PAGE_WIDTH + x + w]]
        if tile or bits == 8:
            part = fill_pinholes(part, w, h, colours) if tile else part
            part = smooth(part, w, h, colours, SCALE, undither(part, w, h, colours))
        else:                                            # sprites and letters: keep the outlines crisp
            part = smooth(scale2x(part, w, h, looks_like(colours)), w * 2, h * 2, colours, SCALE // 2)
        texel = [bytes((i, 0, 0, 255 if v else 0)) for i, v in enumerate(colours)]
        for r in range(h * SCALE):
            at = ((y * SCALE + r) * wide + x * SCALE) * 4
            image[at:at + w * SCALE * 4] = b''.join([texel[v] for v in part[r * w * SCALE:(r + 1) * w * SCALE]])
    write_png(path, wide, height * SCALE, bytes(image))


class Report:
    """Progress on the terminal or, with --launcher, one "@fraction text" line at a time; the launcher closes our stdin to
    cancel. From Micro Machines V3 (mmv3_hdpack.py); its fix for Windows is by Gregware-p."""

    def __init__(self, launcher):
        self.launcher, self.last, self.stop = launcher, 0.0, False
        if launcher:
            self.cancel_fd = 0
            if os.name == 'nt':
                # A pending read on the launcher's pipe can stall the workers when they start on Windows: keep the pipe
                # for the cancel and let the workers inherit NUL.
                self.cancel_fd = os.dup(0)
                with open(os.devnull, 'rb') as devnull:
                    os.dup2(devnull.fileno(), 0)
            threading.Thread(target=self.watch, daemon=True).start()

    def watch(self):
        while os.read(self.cancel_fd, 64):
            pass
        self.stop = True

    def __call__(self, part, text, first=False):
        if self.stop:
            raise KeyboardInterrupt
        if self.launcher:
            if first or time.time() - self.last > .25:
                self.last = time.time()
                print('@%.3f %s' % (part, text), flush=True)
        elif first:
            print(text, flush=True)
        else:
            print('\r' + text, end='', flush=True)


def is_ours(out):
    """True for a pack of this tool, whole or cut short; False when anything else is there."""
    try:
        with open(os.path.join(out, 'Hashes.ini'), encoding='utf-8', errors='replace') as f:
            return 'made by gta_hdpack.py' in f.read(400)
    except OSError:
        folder = os.path.join(out, PACK_DIR)
        return all(re.fullmatch(r'[0-9a-f]{8}-(index|0)\.png(\.part)?', n) for n in os.listdir(folder))


def main():
    kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('disc', nargs='?', help='your disc image: the .cue, or the first .bin track')
    p.add_argument('--out', help='pack folder')
    p.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2))
    p.add_argument('--only', default='', help='archives to read, for tests: NYC,GAMEFONT')
    p.add_argument('--replace', action='store_true', help='write over a pack made before')
    p.add_argument('--launcher', action='store_true', help=argparse.SUPPRESS)
    a = p.parse_args()
    disc = a.disc
    if not disc:
        folder = os.path.join(kit, 'disc')
        cues = sorted(f for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.lower().endswith('.cue'))
        if len(cues) != 1:
            p.error('give the path of your disc image (.cue)')
        disc = os.path.join(folder, cues[0])
    out = a.out
    if not out:
        if not os.path.isdir(os.path.join(kit, 'build-release')):
            p.error('no build-release folder here: finish the first start of the kit, or give --out')
        out = os.path.join(kit, 'build-release', 'mods', 'texture-packs', GAME_ID)
    if not os.path.isfile(disc):
        p.error('%s: no such file' % disc)
    say = Report(a.launcher)
    if a.launcher:
        say(0, 'Reading the disc', True)
    image = Disc(disc)
    if 'SLES_000.32' not in image.files:
        sys.exit('This is not Grand Theft Auto (Europe), SLES-00032.')
    folder = os.path.join(out, PACK_DIR)
    if os.path.isdir(folder) and os.listdir(folder):
        if not is_ours(out):
            sys.exit('%s holds a pack that this tool did not make: move it away, or choose another folder.' % folder)
        if not a.replace and not a.launcher:
            sys.exit('%s already holds a pack. Add --replace to make it again.' % folder)
    only = {n.strip().upper() for n in a.only.split(',') if n.strip()}
    jobs = {}
    for name, (sector, size) in sorted(image.files.items()):
        if not name.endswith('.VSR') or (only and name[:-4] not in only):
            continue
        archive = image.read(sector, size)
        if archive[:4] != b'3RSV':
            continue
        for bits, height, data, rects in pages(archive):
            name = '%08x-index.png' % zlib.crc32(data)
            jobs.setdefault(name, (name, bits, height, data, rects))
    if not jobs:
        sys.exit('No textures found.')
    for name, offset, w, h, crc in [] if only else STRAIGHT:
        data = image.read(*image.files[name])[offset:offset + w * h * 2] if name in image.files else b''
        if zlib.crc32(data) == crc:
            name = '%08x-0.png' % crc
            jobs[name] = (name, 16, h, data, [(0, 0, w, h)])
    os.makedirs(out, exist_ok=True)
    for name in os.listdir(out):                         # left by a run that was cut short
        if name.startswith('gta-hd-'):
            shutil.rmtree(os.path.join(out, name), ignore_errors=True)
    todo = sorted(jobs.values(), key=lambda j: -sum(r[2] * r[3] for r in j[4]))
    start = time.time()
    if not a.launcher:
        say(0, '%d texture pages, about a minute with %d processes' % (len(todo), a.jobs), True)
    # Everything is made in a folder of its own and put in place at the end: a run that stops leaves the old pack as it was.
    with tempfile.TemporaryDirectory(prefix='gta-hd-', dir=out) as tmp, multiprocessing.Pool(a.jobs) as pool:
        new, done = os.path.join(tmp, 'new'), 0
        os.mkdir(new)
        results = pool.imap_unordered(make_page, [(os.path.join(new, j[0]),) + j[1:] for j in todo])
        while done < len(todo):
            try:
                results.next(timeout=.3)
                done += 1
            except multiprocessing.TimeoutError:
                pass
            say(.02 + .97 * done / len(todo), 'Making the HD pack: %d of %d' % (done, len(todo)))
        # Without Hashes.ini the pack counts as unfinished, until the last line below.
        if os.path.exists(os.path.join(out, 'Hashes.ini')):
            os.remove(os.path.join(out, 'Hashes.ini'))
        if os.path.isdir(folder):
            os.rename(folder, os.path.join(tmp, 'old'))
        os.rename(new, folder)
    text = '%d HD pictures' % len(todo)
    with open(os.path.join(out, 'status.txt'), 'w', encoding='ascii') as f:
        f.write(text + '\n')
    with open(os.path.join(out, 'Hashes.ini'), 'w', encoding='ascii') as f:
        f.write('; Grand Theft Auto HD textures, made by gta_hdpack.py from your own disc\n; version=%d\n' % VERSION)
    if a.launcher:
        say(1, text, True)
    else:
        print('\nDone in %d s: %s' % (time.time() - start, out))


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit('stopped')
