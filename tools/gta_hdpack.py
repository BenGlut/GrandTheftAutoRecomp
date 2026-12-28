#!/usr/bin/env python3
"""gta_hdpack.py - make an HD texture pack for Grand Theft Auto (Europe, SLES-00032) from your own disc.

  python3 tools/gta_hdpack.py [disc .cue or .bin] [--out PACK FOLDER] [--ai] [--jobs N] [--only ARCHIVE,...]

Run from a set-up kit it needs no argument: it reads the disc in disc/ and writes the pack where the launcher looks for
it, build-release/mods/texture-packs/SLES-00032-dualpass. The launcher runs it for you when you turn on "DualPass HD
textures (from your disc)" in its Mods page (OpenGL); this is the command line version.
Python 3.9 or newer, standard library only. Keep the pack on your machine: it is made from the game's artwork.

The game's textures are pages of 256 x 256 texels with 16 or 256 colours, in .VSR archives. An index gives the rectangle
and the palette of each tile, sprite and letter. Each one is enlarged 4 times on its own, so nothing bleeds between
neighbours. The result is stored as palette indices (one image per page, named after the CRC-32 of the page): it follows
every palette the game uses with it, such as the car and clothing colours.

Two passes ("DualPass HD"), shared with other games in dualpass.py: pass 1 is ours, made for these pictures; with --ai,
pass 2 (Real-ESRGAN, downloaded once, a graphics card with Vulkan or Metal) redraws them, and the result goes back to the
palette. These keep pass 1: the vehicles (the game draws a damaged one while it runs, with pass 1 only, so a hit car
would change its style); the roads (the tiles with the tint of the road surface, measured on the tiles that each city's
map lays on roads); any other tile that pass 2 moves further from the original (measured, tile by tile); and the pictures
that have no palette, such as the legal text.
"""
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dualpass as d

VERSION = 3                                              # raise it when the pictures change: the launcher then makes the pack again
SCALE = 4
PAGE_WIDTH = 256
# Pictures without a palette that stand in the programs: file, offset, width, height, CRC-32 (that is also their name in the pack).
STRAIGHT = [('SLES_000.32', 0x1088, 512, 240, 0x07bdda4e),   # the legal text of the start
            ('GTA.EXE', 0x2b030, 16, 16, 0xe4cb9653)]        # the empty box of the "load game" page
KIND_FOLDER, KIND_PAGE, KIND_INDEX, KIND_PALETTES = 22, 25, 26, 27
# The sprites of a city stand one kind after the other; the block SPRITE_NUMBERS says how many of each.
SPRITE_KINDS = ('arrow', 'digits', 'boat', 'box', 'bus', 'car', 'object', 'ped', 'speedo', 'tank', 'traffic_lights', 'train',
                'trdoors', 'bike', 'tram', 'wbus', 'wcar', 'ex', 'tumcar', 'tumtruck', 'ferry')
VEHICLES = {'boat', 'bus', 'car', 'tank', 'train', 'trdoors', 'bike', 'tram', 'wbus', 'wcar'}
# A road tile: this share of its dots has the tint of the road surface, within this distance (share of red and of blue).
ROAD_SHARE, ROAD_TINT = 0.3, 0.03
# A tile keeps pass 1 when pass 2, brought back to the original size, is this much further from the original than pass 1.
AWAY = (float(os.environ.get('GTA_HD_AWAY', '1.0')), float(os.environ.get('GTA_HD_AWAY_PLUS', '0.0')))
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
    """Yields (bits per texel, height, page bytes, [(x, y, w, h, palette, is_tile, is_vehicle, ground)]) for each
    texture page. ground: 0 = not a top tile, 1 = a top tile, 2 = one that the city's map lays on a road block."""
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

    vehicles, at = set(), 0                              # the numbers of the sprites that are vehicles
    for offset, size, name, _, _, _, _ in entries:
        if text(name) == b'SPRITE_NUMBERS':
            for kind, n in zip(SPRITE_KINDS, struct.unpack_from('<%dH' % (size // 2), archive, offset)):
                if kind in VEHICLES:
                    vehicles.update(range(at, at + n))
                at += n
    road, side = set(), None                             # the numbers of the tiles that the map lays on road blocks
    for offset, size, name, _, _, _, _ in entries:       # the style's HEADER (28 bytes) counts the wall tiles first
        if size == 28 and text(name) == b'HEADER':
            side = struct.unpack_from('<H', archive, offset + 6)[0]
    for offset, size, name, _, _, _, _ in entries:       # BLOCK_INFO: 8 bytes a block, type in bits 4-6, top tile last
        if text(name) == b'BLOCK_INFO' and side is not None:
            road.update(side + archive[i + 7] for i in range(offset, offset + size - 7, 8)
                        if archive[i] >> 4 & 7 == 2 and archive[i + 7])
    parts, tiles, sprites = {}, False, False
    for offset, size, name, _, kind, _, _ in entries:
        if kind == KIND_FOLDER:
            tiles, sprites = text(name) == b'TILE_GFX', text(name) == b'SPRITE_GFX'
        if kind != KIND_INDEX:
            continue
        for i in range(struct.unpack_from('<I', archive, offset - 4)[0] // 12):
            w, h, x, y, page, palette, colour = struct.unpack_from('<4B3H', archive, offset + 12 * i)
            if page not in by_index or palette not in by_index:
                continue                                 # an empty glyph
            rect = (x, y, w or 256, h or 256)
            seen = parts.setdefault(page, {}).setdefault(rect, [palette, colour, tiles, False, 0])
            seen[3] |= sprites and i in vehicles
            if tiles and side is not None and i >= side:     # the walls come first, then the tops
                seen[4] = max(seen[4], 2 if i in road else 1)
    for page, rects in parts.items():
        offset, size, _, _, _, height, bits = by_index[page]
        if bits not in (4, 8):
            continue
        todo = []
        for (x, y, w, h), (palette, colour, tile, vehicle, ground) in sorted(rects.items()):
            start, length = by_index[palette][0] + 2 * colour, by_index[palette][1] - 2 * colour
            n = min(1 << bits, length // 2)
            colours = struct.unpack_from('<%dH' % n, archive, start) + (0,) * ((1 << bits) - n)
            todo.append((x, y, min(w, 256 - x), min(h, height - y), colours, tile, vehicle, ground))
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


def first_pass(a):
    """pass 1 of this game, x4 -> rows of palette indices. Tiles and 256-colour pictures are smoothed; sprites and letters
    keep their outlines crisp. A car that the game damages while it runs is enlarged the same way (gta_hd_sprite.c)."""
    w, h, colours, part = a.w, a.h, a.pal, list(a.px)
    tile, bits = a.more
    if tile or bits == 8:
        part = smooth(part, w, h, colours, SCALE, undither(part, w, h, colours))
    else:
        part = smooth(scale2x(part, w, h, looks_like(colours)), w * 2, h * 2, colours, SCALE // 2)
    return [bytes(part[r * w * SCALE:(r + 1) * w * SCALE]) for r in range(h * SCALE)]


def plain(a):
    """dualpass.py asks every drawing for its pass 1: it gets ours."""
    return d.Kept(a, first_pass(a))


def distance(a, rows):
    """how far a picture x4 is from the drawing, once brought back to its size: the mean difference of its dots"""
    w, h, colours = a.w, a.h, a.pal
    rgb = [(v & 31, v >> 5 & 31, v >> 10 & 31) if v else None for v in colours]
    total = 0.0
    for y in range(h):
        for x in range(w):
            seen = [rgb[rows[y * SCALE + j][x * SCALE + i]] for j in range(SCALE) for i in range(SCALE)]
            seen = [c for c in seen if c]
            own = rgb[a.px[y * w + x]]
            if own is None or len(seen) * 2 < SCALE * SCALE:
                total += 0.0 if (own is None) == (len(seen) * 2 < SCALE * SCALE) else 16.0
                continue
            r, g, b = (sum(c[k] for c in seen) / len(seen) - own[k] for k in range(3))
            total += abs(.299 * r + .587 * g + .114 * b) + (abs(r - g) + abs(b - g)) / 2
    return total / (w * h)


def mark_roads(tiles, laid):
    """sets a.road on the tiles of a city that have the tint of its road surface (NYC blue-grey, the two others olive and
    green-blue). The tint is measured on the plain tiles that the city's map lays on road blocks."""
    def tint(v):
        r, g, b = v & 31, v >> 5 & 31, v >> 10 & 31
        total = r + g + b
        return (r / total, b / total, total) if total else (9.0, 9.0, 0)
    means = []
    for a in laid:
        if all(a.pal[v] for v in a.px):
            seen = [tint(a.pal[v]) for v in a.px]
            means.append((sum(t[0] for t in seen) / len(seen), sum(t[1] for t in seen) / len(seen)))
    if not means:
        return
    red, blue = (sorted(m[k] for m in means)[len(means) // 2] for k in (0, 1))
    for a in tiles:
        near = 0
        for v in a.px:
            r, b, total = tint(a.pal[v])
            near += 6 <= total <= 66 and abs(r - red) <= ROAD_TINT and abs(b - blue) <= ROAD_TINT
        a.road = near >= ROAD_SHARE * len(a.px)


def compare(job):
    """-> (number, distance of pass 1, distance of pass 2, rows of pass 1, rows of pass 2)"""
    k, a, kept = job
    one, two = first_pass(a), kept.rows()
    return k, distance(a, one), distance(a, two), one, two


def keep_first(arts, hd, say, pool, p0, p1):
    """the last word on pass 2: the roads keep pass 1, and so does a tile that pass 2 moves further from the original"""
    jobs = [(k, arts[k], v) for k, v in hd.items() if v is not None and arts[k].more[0]]
    report = []
    for k, one, two, first, second in say.pool(pool.imap_unordered(compare, jobs), len(jobs), p0, p1, 'Comparing the two passes'):
        kept = arts[k].road or two > one * AWAY[0] + AWAY[1]
        if kept:
            hd[k] = None                                 # dualpass.py then takes pass 1
        if os.environ.get('GTA_HD_REPORT'):
            a = arts[k]
            report.append((k, a.w, a.h, a.pal, bytes(a.px), one, two, first, second, kept, a.road))
    both = sum(v is not None for v in hd.values())
    print('gta_hdpack: %d drawings with both passes, %d with pass 1 only' % (both, len(arts) - both), file=sys.stderr)
    if os.environ.get('GTA_HD_REPORT'):
        import pickle
        with open(os.environ['GTA_HD_REPORT'], 'wb') as f:
            pickle.dump(sorted(report), f)


def read(source, only, say):
    disc = Disc(source)
    if 'SLES_000.32' not in disc.files:
        raise ValueError('This is not Grand Theft Auto (Europe), SLES-00032.')
    only = {n.strip().upper() for n in (only or '').split(',') if n.strip()}
    arts, sheets = [], {}
    for name, (sector, size) in sorted(disc.files.items()):
        if not name.endswith('.VSR') or (only and name[:-4] not in only):
            continue
        archive = disc.read(sector, size)
        if archive[:4] != b'3RSV':
            continue
        tiles, laid = [], []
        for bits, height, data, rects in pages(archive):
            crc = zlib.crc32(data)
            if crc in sheets:
                continue
            px = [v for b in data for v in (b & 15, b >> 4)] if bits == 4 else list(data)
            places = {}
            for x, y, w, h, colours, tile, vehicle, ground in rects:
                part = [v for r in range(y, y + h) for v in px[r * PAGE_WIDTH + x:r * PAGE_WIDTH + x + w]]
                if tile:
                    part = fill_pinholes(part, w, h, colours)
                places[x, y, w, h] = len(arts)
                # follow: pass 2 goes back to the palette; small: pass 1 only
                arts.append(d.Art(w, h, bytes(part), tuple(colours), flat=not tile, follow=1, small=vehicle, more=(tile, bits)))
                arts[-1].road = False
                if ground:
                    tiles.append(arts[-1])                  # only a top tile can be a road
                    if ground == 2:
                        laid.append(arts[-1])
            sheets[crc] = dict(w=64 if bits == 4 else 128, h=height, data=data, put={}, index=(0 if bits == 4 else 1, places))
        mark_roads(tiles, laid)
    if not arts:
        raise ValueError('No textures found on this disc.')
    return arts, sheets


d.plain = plain
TOOL = d.Tool('Grand Theft Auto', 'gta_hdpack.py', VERSION, PACK_DIR, read, __doc__, blend=keep_first,
              only=('--only', 'archives to read, for tests: NYC,GAMEFONT'))
TOOL.ours = r'[0-9a-f]{8}-([0-9a-f]{8}|index|0)\.png'


def add_straight(disc, out):
    """the pictures without a palette (pass 1 only), written beside the pack that dualpass.py made"""
    folder, made = os.path.join(out, PACK_DIR), os.path.join(out, TOOL.made)
    if d.info(TOOL, out)[0] != VERSION:                  # no pack of this version was made: nothing to add to
        return
    stamp = os.path.getmtime(made)
    image = Disc(disc)
    for name, offset, w, h, crc in STRAIGHT:
        path = os.path.join(folder, '%08x-0.png' % crc)
        data = image.read(*image.files[name])[offset:offset + w * h * 2] if name in image.files else b''
        if zlib.crc32(data) != crc or os.path.exists(path):
            continue
        write_png(path + '.part', w * SCALE, h * SCALE, straight(struct.unpack('<%dH' % (w * h), data), w, h))
        os.utime(path + '.part', (stamp, stamp))         # as old as the pack: not a picture that the player changed
        os.replace(path + '.part', path)


def main():
    # Run from a set-up kit it needs no argument.
    kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    argv = [a for a in sys.argv[1:] if a != '--replace']
    skip, disc = False, None
    for a in argv:
        if skip:
            skip = False
        elif a in ('--out', '--jobs', '--only', '--gpu', '--ai-cache'):
            skip = True
        elif not a.startswith('-') and os.path.isfile(a) and a.lower().endswith(('.cue', '.bin', '.img', '.iso', '.chd')):
            disc = a
    if '-h' not in argv and '--help' not in argv:
        if not disc:
            folder = os.path.join(kit, 'disc')
            cues = sorted(f for f in (os.listdir(folder) if os.path.isdir(folder) else []) if f.lower().endswith('.cue'))
            if len(cues) != 1:
                sys.exit('give the path of your disc image (.cue)')
            disc = os.path.join(folder, cues[0])
            argv.insert(0, disc)
        if '--out' not in argv:
            if not os.path.isdir(os.path.join(kit, 'build-release')):
                sys.exit('no build-release folder here: finish the first start of the kit, or give --out')
            argv += ['--out', os.path.join(kit, 'build-release', 'mods', 'texture-packs', GAME_ID + '-dualpass')]
    sys.argv[1:] = argv
    d.run(TOOL)
    add_straight(disc, argv[argv.index('--out') + 1])


if __name__ == '__main__':
    main()
