#!/usr/bin/env python3
"""dualpass.py: "DualPass HD", one tool for every game. Python 3, standard library only. Contains no game data.
Pass 1 is Scale2x with a colour tolerance, twice. Pass 2 is the x2 model of Real-ESRGAN on the x2 picture of pass 1.

First half: the two passes on one picture, and the care around the graphics card. Second half, from class Art on: the whole pack. A game's tool
only reads its disc, and says what it found:

  import dualpass as d
  def read(source, only, say): return arts, sheets                  # see Art and Tool
  if __name__ == '__main__': d.run(d.Tool('My Game', 'my_hdpack.py', 1, 'my-texture-replacements', read, __doc__))

Pass 2 runs on Vulkan (or Metal). On Windows with an NVIDIA card it can also run on DirectML: dualpass_dml.py, by levraigreg's way; see directml().

Correct a fault HERE, never in a copy: every game takes this file and dualpass_dml.py from the framework."""
import argparse, collections, functools, itertools, math, os, re, struct, zlib, hashlib, multiprocessing, platform, shutil, subprocess, sys, tempfile, threading, time, zipfile

def png(path, w, h, rgba):
    raw = b''.join(b'\0' + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    def ck(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) +
                           ck(b'IDAT', zlib.compress(raw, 6)) + ck(b'IEND', b''))

def c16(v):
    if v == 0: return b'\0\0\0\0'
    r = (v & 31) << 3; g = ((v >> 5) & 31) << 3; b = ((v >> 10) & 31) << 3
    return bytes((r | r >> 5, g | g >> 5, b | b >> 5, 255))

PAD = 8          # border repeated around a picture for the AI stage, cut off afterwards
MODEL = 'realesr-animevideov3'
AI_URL = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/'
AI_ZIP = {       # size, SHA-256
    'macos': (51817124, 'e0ad05580abfeb25f8d8fb55aaf7bedf552c375b5b4d9bd3c8d59764d2cc333a'),
    'ubuntu': (46931474, 'e5aa6eb131234b87c0c51f82b89390f5e3e642b7b70f2b9bbe95b6a285a40c96'),
    'windows': (45474481, 'abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d')}
class NoAI(Exception): pass         # pass 2 cannot run on this computer
class NoDownload(NoAI): pass        # ... for now: worth another try later
def scale2x(px, w, h, near):
    """px: row-major values; near(a, b) true when two values look the same"""
    out = [0] * (w * h * 4); W = w * 2
    for y in range(h):
        r = y * w; up = r - w if y else r; dn = r + w if y < h - 1 else r; o = y * 2 * W; line = px[r:r + w]
        for i in (o, o + 1, o + W, o + W + 1): out[i:i + w * 2 - 1:2] = line
        for x, (b, k, d, f) in enumerate(zip(px[up:up + w], px[dn:dn + w], line[:1] + line[:-1], line[1:] + line[-1:])):
            if b != k and d != f and not near(b, k) and not near(d, f):
                i = o + x * 2
                if near(d, b): out[i] = d
                if near(b, f): out[i + 1] = f
                if near(d, k): out[i + W] = d
                if near(k, f): out[i + W + 1] = f
    if getattr(near, 'light', None): thin(px, out, w, h, near)
    return out

def thin(px, out, w, h, near):
    """a thin line that fades along its way: its texels are no longer near each other, the two beside it are, and they cut it at every joint.
    Where the two beside it do not go on, the line passes. In place, on the picture of scale2x"""
    W = w * 2; light = near.light; at = lambda x, y: px[y * w + x] if 0 <= x < w and 0 <= y < h else None
    for y in range(h - 1):
        for x in range(w - 1):
            a, b, c, d = px[y * w + x], px[y * w + x + 1], px[y * w + w + x], px[y * w + w + x + 1]
            for turn in (0, 1):                         # the line goes through b and c; then through a and d
                if turn: a, b, c, d = b, a, d, c
                if not near(a, d) or near(b, c): continue
                la, lb, lc, ld = light(a), light(b), light(c), light(d)
                if None in (la, lb, lc, ld) or not (min(lb, lc) > max(la, ld) or max(lb, lc) < min(la, ld)): continue
                s = 1 - 2 * turn; bx, cx = x + 1 - turn, x + turn; ax, dx = x + turn, x + 1 - turn
                on = lambda v: v is not None and light(v) is not None
                if on(at(ax - s, y - 1)) or on(at(dx + s, y + 2)): continue
                m = b if abs(lb - la) > abs(lc - la) else c
                out[(y * 2 + 1) * W + bx * 2 + turn] = b; out[(y * 2 + 2) * W + cx * 2 + 1 - turn] = c      # the line keeps its corners
                out[(y * 2 + 1) * W + ax * 2 + 1 - turn] = m; out[(y * 2 + 2) * W + dx * 2 + turn] = m      # and takes those beside the joint

def nearness(colour, tol=3.0, thin=False):
    """colour(value) -> 15 bit colour; 0 is transparent and only equal to itself. thin: scale2x keeps the thin lines that fade, see thin()"""
    memo = {}
    def lab(v): r, gg, b = v & 31, v >> 5 & 31, v >> 10 & 31; return 0.299 * r + 0.587 * gg + 0.114 * b, r - gg, b - gg
    def near(a, b):
        if a == b: return True
        k = (a, b) if a < b else (b, a); m = memo.get(k)
        if m is None:
            p, q = colour(a), colour(b)
            if (p == 0) != (q == 0): m = False
            else: p, q = lab(p), lab(q); m = abs(p[0] - q[0]) * 2 + (abs(p[1] - q[1]) + abs(p[2] - q[2])) / 2 <= tol
            memo[k] = m
        return m
    near.light = (lambda v: lab(colour(v))[0] if colour(v) else None) if thin else None
    return near

def read_png(path):
    """8 bit RGB / RGBA, not interlaced -> (w, h, channels, bytes)"""
    d = open(path, 'rb').read(); p = 8; z = b''
    while p < len(d):
        n = struct.unpack_from('>I', d, p)[0]; t = d[p + 4:p + 8]
        if t == b'IHDR': w, h, bits, kind, _, _, lace = struct.unpack_from('>IIBBBBB', d, p + 8)
        elif t == b'IDAT': z += d[p + 8:p + 8 + n]
        p += 12 + n
    if bits != 8 or kind not in (2, 6) or lace: raise ValueError('unexpected PNG format: ' + path)
    c = 3 if kind == 2 else 4; s = w * c; raw = zlib.decompress(z); out = bytearray(); prev = bytearray(s); low = int.from_bytes(b'\x7f' * s, 'little'); high = int.from_bytes(b'\x80' * s, 'little')
    for y in range(h):
        f = raw[y * (s + 1)]; r = bytearray(raw[y * (s + 1) + 1:(y + 1) * (s + 1)])
        if f == 2:                                    # all the bytes of the line in one addition, without the carries
            m = int.from_bytes(r, 'little'); n = int.from_bytes(prev, 'little'); r = bytearray((((m & low) + (n & low)) ^ ((m ^ n) & high)).to_bytes(s, 'little'))
        elif f:
            for k in range(c):
                line = r[k::c]; up = prev[k::c]
                if f != 3 and not any(line) and (f == 1 or up.count(up[0]) == w): r[k::c] = bytes(w) if f == 1 else up; continue      # the alpha of a page without holes
                if f == 1: r[k::c] = bytes([v & 255 for v in itertools.accumulate(line)]); continue
                p = q = 0; done = []
                if f == 3:
                    for v, o in zip(line, up): p = (v + (p + o) // 2) & 255; done.append(p)
                else:
                    for v, o in zip(line, up):        # p = left, o = above, q = above left
                        if o == q: p = (v + p) & 255
                        elif p == q: p = (v + o) & 255
                        else:
                            i = o - q; j = p - q; n = i + j
                            if i < 0: i = -i
                            if j < 0: j = -j
                            if n < 0: n = -n
                            p = (v + (p if i <= j and i <= n else o if j <= n else q)) & 255
                        q = o; done.append(p)
                r[k::c] = bytes(done)
        out += r; prev = r
    return w, h, c, bytes(out)

SOFT = .8                                             # how far the outline is smoothed, in texels (sigma)
_soft = [[math.exp(-((n - (k * .25 - .375)) / SOFT) ** 2 / 2) for n in (-2, -1, 0, 1, 2)] for k in range(4)]
_blocks = {}
def block(key):
    """the 4 x 4 pixels of the middle texel of 5 x 5 (25 bits, 1 = drawn): the outline as a smooth line. None: a line or a gap of one texel is near,
    which this would wipe out"""
    on = lambda x, y: key >> (y * 5 + x) & 1
    for y in (1, 2, 3):
        for x in (1, 2, 3):
            v = on(x, y)
            if on(x - 1, y) != v != on(x + 1, y) or on(x, y - 1) != v != on(x, y + 1): return None
    out = []
    for wy in _soft:
        row = [sum(wy[y] * on(x, y) for y in range(5)) for x in range(5)]
        out.append(bytes(2 * sum(a * b for a, b in zip(wx, row)) > sum(wx) * sum(wy) for wx in _soft))
    return out
def smooth(solid, big, w, h):
    """Scale2x only rounds corners: a line that is nearly upright keeps one step for each texel. Lay a smooth outline over it, in place"""
    g = [[solid[min(max(y, 0), h - 1) * w + min(max(x, 0), w - 1)] for x in range(-2, w + 2)] for y in range(-2, h + 2)]
    bits = [[sum(r[x + i] << i for i in range(5)) for x in range(w)] for r in g]; full = (1 << 25) - 1
    for y in range(h):
        five = bits[y:y + 5]
        for x in range(w):
            key = five[0][x] | five[1][x] << 5 | five[2][x] << 10 | five[3][x] << 15 | five[4][x] << 20
            if key == 0 or key == full: continue
            if key not in _blocks: _blocks[key] = block(key)
            b = _blocks[key]
            if b:
                for r in range(4): at = (y * 4 + r) * w * 4 + x * 4; big[at:at + 4] = b[r]

def outline(col, w, h):
    """one byte for each pixel at x4: 0 empty, 1 drawn, 2 drawn over an empty texel beside a see-through colour (bit 15). The framework reads that
    bit from the original texel; an empty one has none, so the picture says it there with a transparency of 127."""
    eq = lambda m, n: m == n; solid = [c != 0 for c in col]
    if all(solid): return None
    big = bytearray(scale2x(scale2x(solid, w, h, eq), w * 2, h * 2, eq))
    smooth(solid, big, w, h)
    if any(c & 0x8000 for c in col):
        for i, c in enumerate(col):
            x, y = i % w, i // w
            if c or not any(col[r * w + q] & 0x8000 for r in range(max(y - 1, 0), min(y + 2, h)) for q in range(max(x - 1, 0), min(x + 2, w))): continue
            for r in range(y * 4, y * 4 + 4): at = r * w * 4 + x * 4; big[at:at + 4] = big[at:at + 4].replace(b'\1', b'\2')
    return big

def backdrop(col, w, h):
    """The artists smoothed some drawings on a plain background and cut that background out: the texels at the edge are mixtures of the
    drawing and that colour. Returns the background (15 bit colour), or None when no single colour explains the edge."""
    if all(col) or len(set(col)) < 3: return None
    rgb = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31); far = lambda a, b: sum((p - q) ** 2 for p, q in zip(a, b)) ** .5
    edge = {(x, y) for y in range(h) for x in range(w) if col[y * w + x] and
            any(0 <= u < w and 0 <= v < h and not col[v * w + u] for u, v in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))}
    pairs = []                                        # an edge texel, and the average of the drawing just inside it
    for x, y in sorted(edge):
        for r in (1, 2):
            near = [rgb(col[v * w + u]) for v in range(max(0, y - r), min(h, y + r + 1)) for u in range(max(0, x - r), min(w, x + r + 1))
                    if col[v * w + u] and (u, v) not in edge]
            if near: pairs.append((rgb(col[y * w + x]), [sum(c[k] for c in near) / len(near) for k in range(3)])); break
    n = len(pairs); gaps = [far(e, i) for e, i in pairs]; total = sum(gaps)
    if n < 12 or total < 1.5 * n or sum(d > 2 for d in gaps) < .55 * n: return None
    best = None
    flat = [(*e, *i) for e, i in pairs]
    for c in sorted({(0, 0, 0), (31, 31, 31)} | {e for e, _ in pairs}):
        left = 0; c0, c1, c2 = c; most = best[0] if best else math.inf        # what remains when each edge texel is moved to the nearest mixture of its inside and c
        for e0, e1, e2, i0, i1, i2 in flat:
            v0 = c0 - i0; v1 = c1 - i1; v2 = c2 - i2; m = v0 * v0 + v1 * v1 + v2 * v2
            t = ((e0 - i0) * v0 + (e1 - i1) * v1 + (e2 - i2) * v2) / m if m else 0
            if t < 0: t = 0
            elif t > 1: t = 1
            left += ((e0 - (i0 + t * v0)) ** 2 + (e1 - (i1 + t * v1)) ** 2 + (e2 - (i2 + t * v2)) ** 2) ** .5
            if left >= most: break                    # it can only grow
        if best is None or left < best[0]: best = left, c
    if best[0] > .4 * total: return None
    return best[1][0] | best[1][1] << 5 | best[1][2] << 10 or 0x8000

def fill(col, w, h):
    """give transparent texels a colour, so that the model does not draw a dark or dashed outline: the background that the drawing was
    smoothed on, else the colour of the nearest opaque texel"""
    back = backdrop(col, w, h)
    if back: return [c or back for c in col]
    have = [c != 0 for c in col]; todo = [i for i, a in enumerate(have) if not a]
    for _ in range(2 * PAD):
        new = []; rest = []
        for i in todo:
            x, y = i % w, i // w
            for j, ok in ((i - 1, x > 0), (i + 1, x < w - 1), (i - w, y > 0), (i + w, y < h - 1)):
                if ok and have[j]: new.append((i, col[j])); break
            else: rest.append(i)
        for i, c in new: col[i] = c; have[i] = True
        todo = rest
        if not new: break
    return col

def means(ch, stride, at, w, h, cell):
    """the average colour of every cell x cell square of a w x h picture, in three planes"""
    out = {}
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            cw, n = min(cell, w - x), min(cell, h - y)
            out[x // cell, y // cell] = [sum(sum(p[at + r * stride + x:at + r * stride + x + cw]) for r in range(y, y + n)) / (cw * n) for p in ch]
    return out

SHIFT = [bytes([min(max(v + d, 0), 255) for v in range(256)]) for d in range(-64, 65)]
def keep_colour(b, stride, at, w, h, want):
    """the model moves flat colours by a few levels, which shows where two tiles meet: give every 16 x 16 texel square its average
    colour back. The correction changes smoothly from one square to the next (steps of 4 texels)."""
    off = {c: [p - q for p, q in zip(want[c], m)] for c, m in means(b, stride, at, w, h, 64).items()}
    for (cx, cy), o in off.items():
        for sy in range(4):
            for sx in range(4):
                x, y = cx * 64 + sx * 16, cy * 64 + sy * 16; cw, n = min(16, w - x), min(16, h - y)
                if cw <= 0 or n <= 0: continue
                fx, fy = (sx - 1.5) / 4, (sy - 1.5) / 4; dx, dy = (1 if fx > 0 else -1), (1 if fy > 0 else -1); fx, fy = abs(fx), abs(fy)
                p, q, r = off.get((cx + dx, cy), o), off.get((cx, cy + dy), o), off.get((cx + dx, cy + dy), o)
                for k in range(3):
                    d = round((o[k] * (1 - fx) + p[k] * fx) * (1 - fy) + (q[k] * (1 - fx) + r[k] * fx) * fy)
                    if not d: continue
                    t = SHIFT[min(max(d, -64), 64) + 64]; m = b[k]
                    for i in range(at + y * stride + x, at + (y + n) * stride + x, stride): m[i:i + cw] = m[i:i + cw].translate(t)

DAMAGED = {16: 55, 8: 70}     # largest average difference (8 bit levels) in a square of so many pixels of src: 8 x 8 and 4 x 4 texels
def damaged(b, W, src, pad=2 * PAD, see=None):
    """true when the model's picture does not look like the picture it was given. Some graphics cards return noise or stripes for a part
    of a picture and report no error. Every pixel is compared with the one it was made from, by squares. Measured on the finished
    pictures of two games: good ones stay under 49 in squares of 8 x 8 texels and under 65 in squares of 4 x 4, where a few thin lines
    weigh more; noise starts at 62 in the large ones. The small squares find a damaged patch that a large one hides in its average.
    see: the source pixels that count (the others are transparent)"""
    sw, sh, sc, sb = src; large = {}
    for y0 in range(pad, sh - pad, 8):
        for x0 in range(pad, sw - pad, 8):
            err = n = 0; full = xs = range(x0, min(x0 + 8, sw - pad))
            for y in range(y0, min(y0 + 8, sh - pad)):
                q = y * sw * sc; r = y * 2 * W
                if see: xs = [x for x in full if see[y * sw + x]]
                for k in range(3):
                    p = b[k]
                    for x in xs:
                        i = r + x * 2; v = sb[q + x * sc + k]; err += abs(p[i] - v) + abs(p[i + 1] - v) + abs(p[i + W] - v) + abs(p[i + W + 1] - v)
                n += len(xs)
            if n >= 16 and err > DAMAGED[8] * 12 * n: return True
            at = (x0 - pad) // 16, (y0 - pad) // 16; e, m = large.get(at, (0, 0)); large[at] = e + err, m + n
    return any(m >= 16 and e > DAMAGED[16] * 12 * m for e, m in large.values())

class Report:
    """progress on the terminal, or one "@fraction text" line at a time for the launcher (--launcher), which closes our stdin to cancel"""
    def __init__(self, launcher):
        self.launcher, self.t0, self.last, self.stop, self.card = launcher, time.time(), 0, False, None
        if launcher:
            self.cancel_fd = 0
            if os.name == 'nt':
                # A pending read on the launcher's pipe can stall Windows workers at startup.
                # Keep the pipe for cancellation and let workers inherit NUL as stdin.
                self.cancel_fd = os.dup(0)
                with open(os.devnull, 'rb') as devnull:
                    os.dup2(devnull.fileno(), 0)
            threading.Thread(target=self.watch, daemon=True).start()
    def watch(self):
        while os.read(self.cancel_fd, 64): pass
        self.stop = True
    def check(self):
        if self.stop: raise KeyboardInterrupt
    def __call__(self, part, text, first=False):
        self.check()
        if self.launcher and (first or time.time() - self.last > .25):
            self.last = time.time(); print('@%.3f %s' % (part, text), flush=True)
        elif first: print('%4d s  %s' % (time.time() - self.t0, text), flush=True)
    def pool(self, it, n, a, b, text):
        """results of an imap, with progress from a to b"""
        self(a, text, True); out = []
        while True:
            try: out.append(it.next(timeout=.3))
            except StopIteration: return out
            except multiprocessing.TimeoutError: pass
            self(a + (b - a) * len(out) / max(n, 1), '%s: %d of %d' % (text, len(out), n))
    def run(self, cmd, state, stop=None, **kw):
        """run a program, calling state() while it works; it never outlives us, and ends at once when it prints the words stop"""
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **kw)
        said = []
        def listen():
            for line in p.stderr:
                said.append(line)
                if stop and stop in line and p.poll() is None: p.kill()
        t = threading.Thread(target=listen, daemon=True); t.start()
        try:
            while p.poll() is None: state(); time.sleep(.2)
        finally:
            if p.poll() is None: p.kill(); p.wait()
        t.join(5); return p.returncode, b''.join(said).decode(errors='replace')

def find_ai(folder):
    exe = next((os.path.join(os.path.abspath(folder), n) for n in ('realesrgan-ncnn-vulkan', 'realesrgan-ncnn-vulkan.exe') if os.path.isfile(os.path.join(folder, n))), None)
    return exe if exe and all(os.path.isfile(os.path.join(folder, 'models', MODEL + '-x2' + e)) for e in ('.bin', '.param')) else None

def fetch(url, path, size, digest, say, text, name):
    """download one file and check it; name: what the player reads when it fails"""
    have = lambda: os.path.getsize(path) if os.path.exists(path) else 0
    say(0, text, True)
    if not shutil.which('curl'): raise NoDownload('curl is needed to download ' + name)
    code, err = say.run(['curl', '-fsSL', '--retry', '2', '--connect-timeout', '20', '--speed-limit', '1000', '--speed-time', '30', '-o', path, url], lambda: say(.1 * have() / size, text))
    if code: raise NoDownload(name + ' could not be downloaded: ' + err.strip())
    with open(path, 'rb') as f: ok = hashlib.sha256(f.read()).hexdigest() == digest
    if not ok: raise NoDownload('the %s download is damaged' % name)

def get_ai(cache, say):
    """Real-ESRGAN from its own release page, checked, kept in cache for the next time"""
    folder = os.path.join(cache, 'realesrgan-ncnn-vulkan-20220424'); exe = find_ai(folder)
    if exe: return exe
    kind = {'Darwin': 'macos', 'Linux': 'ubuntu', 'Windows': 'windows'}.get(platform.system())
    if kind not in AI_ZIP or (kind == 'ubuntu' and platform.machine() not in ('x86_64', 'AMD64')): raise NoAI('Real-ESRGAN has no download for this system')
    size, digest = AI_ZIP[kind]; url = AI_URL + 'realesrgan-ncnn-vulkan-20220424-%s.zip' % kind; os.makedirs(cache, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='download-', dir=cache) as tmp:
        z = os.path.join(tmp, 'ai.zip'); fetch(url, z, size, digest, say, 'Downloading Real-ESRGAN (%d MB, once)' % round(size / 1e6), 'Real-ESRGAN')
        new = os.path.join(tmp, 'new'); os.makedirs(os.path.join(new, 'models'))
        with zipfile.ZipFile(z) as a:
            for n in a.namelist():
                b = os.path.basename(n)
                if b.startswith(MODEL + '-x2.'): to = os.path.join(new, 'models', b)
                elif b.startswith(('realesrgan-ncnn-vulkan', 'README', 'LICENSE')) or b.lower().endswith('.dll'): to = os.path.join(new, b)
                else: continue
                with open(to, 'wb') as f: f.write(a.read(n))
        exe = find_ai(new)
        if not exe: raise NoAI('unexpected content in the Real-ESRGAN download')
        os.chmod(exe, 0o755); shutil.rmtree(folder, ignore_errors=True); os.rename(new, folder)
    return find_ai(folder)

LOST = b'failed -4'          # what Real-ESRGAN prints when the graphics card stopped (VK_ERROR_DEVICE_LOST); it then returns noise and still ends with 0
SECOND = re.compile(r'Intel(?!.* Arc\(TM\) [AB]\d)|Radeon(\(TM\))?( Vega \d+| \d+M)? Graphics|llvmpipe|SwiftShader|Microsoft', re.I)     # chips that help a real card
def last(code, text): return next((v.strip()[-200:] for v in reversed(text.split('\n')) if v.strip()), 'it stopped with code %d and no message' % code)

def directml():
    """dualpass_dml.py on Windows, else None: every other system has the Vulkan way only"""
    if platform.system() != 'Windows': return None
    try: import dualpass_dml
    except ImportError: return None                   # a kit without it
    return dualpass_dml

def ask_ai(exe, card, src, dst, say, state):
    """card: a number of the Vulkan program, None = its own choice, or the Way of dualpass_dml.py"""
    if hasattr(card, 'ask'): return card.ask(exe, src, dst, say, state)
    return say.run([exe, '-i', os.path.abspath(src), '-o', os.path.abspath(dst), '-n', MODEL, '-s', '2', '-f', 'png'] + (['-g', str(card)] if card is not None else []),
                   state, LOST, cwd=os.path.dirname(exe))

def cards(exe, say, tmp):
    """the graphics cards that Real-ESRGAN finds, [(number, name)], real cards first; [] when it names none. It is given nothing to do."""
    src, dst = (os.path.join(tmp, d) for d in ('none', 'none-out')); os.makedirs(src, exist_ok=True); os.makedirs(dst, exist_ok=True)
    text = ask_ai(exe, None, src, dst, say, lambda: None)[1]
    found = dict((int(n), name) for n, name in re.findall(r'^\[(\d+) (.+?)\]\s+queueC', text, re.M))
    return sorted(found.items(), key=lambda c: (bool(SECOND.search(c[1])), c[0]))

def try_card(exe, card, say, tmp):
    """one small made-up picture first: a card that fails can blank the player's screen, so it must not get thousands. -> None, or what is wrong"""
    src, dst = (os.path.join(tmp, 'try-%s' % d) for d in ('src', 'dst'))
    for d in (src, dst): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    n = 288; b = bytearray()
    for y in range(n):
        for x in range(n):
            ring = ((x - 144) ** 2 + (y - 144) ** 2) // 1600
            b += bytes((230, 60, 40) if ring % 3 == 1 else (40 + x // 3, 170 - y // 4, 90) if ring % 3 else (30, 60, 100 + y // 3)) + b'\xff'
    png(os.path.join(src, 'test.png'), n, n, bytes(b)); out = os.path.join(dst, 'test.png')
    code, err = ask_ai(exe, card, src, dst, say, lambda: say.check())
    if LOST.decode() in err: return 'the graphics card stopped (Vulkan error -4)'
    if code or not os.path.exists(out): return 'Real-ESRGAN failed: ' + last(code, err)
    try: W, H, c, p = read_png(out)
    except (OSError, ValueError, zlib.error, struct.error): return 'the test picture cannot be read'
    return 'the test picture came back damaged' if (W, H) != (n * 2, n * 2) or damaged([p[k::c] for k in range(3)], W, (n, n, 4, bytes(b))) else None


# ---- the pack -------------------------------------------------------------------------------------------------------------------------------
PAGE = 1024      # the AI works on pages of this size, filled with drawings
REACH = 12       # lines of a neighbour that both passes see around a drawing
crc_words = lambda p: zlib.crc32(struct.pack('<%dH' % len(p), *p))

class Art:
    """a drawing: w, h, its palette indices (row-major), its palette (15 bit colours).
    around: what lies beside it in the game, so that both passes go on over the joint. None = its border is repeated. Four sides (left, right, top,
    bottom), each None or a list of lines of colours, the nearest first. Or all the colours of the drawing with its surroundings, m texels wide.
    small: too few dots for the AI, pass 1 only. flat: give every part its average colour back after the AI (not for tiles: it shows the joints).
    line: a function(art) that draws the outline in its own way, as outline() cut into rows; None = the usual one. more: free, for the game's tool.
    follow = 1: the AI's picture too is drawn back to the entries of the palette, so that the sheet's index picture follows every palette (a fade, a
    flash): put may stay empty. follow = 16: the same, for a drawing that takes several palettes of 16, one for each part (the skin of a car):
    px = part * 16 + entry, pal = these palettes one after the other; no dot takes the entry of another part. Not with blend(). Give a palette whose colours differ well: entries that look the same are told apart by the texels around.
    For a sheet only. kinds: see back(). redraw: the same for one picture a texture, see texture()"""
    redraw = thin = False; kinds = None
    def __init__(self, w, h, px, pal, around=None, m=0, small=False, flat=True, line=None, more=None, follow=0):
        self.w, self.h, self.px, self.pal, self.around, self.m, self.small, self.flat, self.line, self.more, self.follow = w, h, px, pal, around, m, small, flat, line, more, follow

class Tool:
    """name, file: of the game and of its tool. version: raise it when the pictures change, the launcher then makes the pack again. images: folder in
    the pack. read(source, only, say) -> (arts, sheets); it raises OSError or ValueError with a sentence for the player when the disc is not right.
    sheets: {CRC-32 of what the game uploads: dict(w, h, data = the bytes, w in 16 bit words,
      put = {(mode, palette): {(x, y, w, h): number of the art}}, mode 0: 16 colours, 1: 256, 2: 16 bits a dot, palette None (see direct()),
      index = (mode, {place: number}): the picture that follows every palette, or None. A large drawing covers the small ones; a third value, {place: number}
        too, is laid over all of them (what one skin changes on a drawing that several share),
      away = {mode: bytes}: see other_kind(); optional,
      finish = a function(path) called on each picture of this sheet once it is written, in the worker that wrote it: a smaller file, for one.
        Defined at the top of a module; optional)}
    first: the game's own pass 1, a function(art) -> its picture x4 as rows of palette indices, used in place of plain(). Defined at the top of a module.
    only: (option, help) to make a part of the pack, for a test. blend(arts, hd, say, pool, p0, p1): last touch on the AI's pictures, in place.
    shades: 256 bytes, the levels that the AI's pictures keep: fewer take less memory in the game. few: fewer arts than this = not this game
    config: for an engine pack with one picture a texture (replacements/texupload-...): the text of its config.yaml. sheets is then a list of
      (file name, number of the art, palette or None for the art's own, see-through): several names may take one art, each with its palette (see texture() and holes())
    thin: pass 1 keeps the thin slanting lines that fade along their way, see thin(). It changes the pictures: look at them, then raise version"""
    def __init__(self, name, file, version, images, read, doc='', only=None, blend=None, shades=None, few=1, config=None, thin=False, first=None):
        self.name, self.file, self.version, self.images, self.read, self.doc, self.only, self.blend, self.shades, self.few = name, file, version, images, read, doc, only, blend, shades, few
        self.short, self.config, self.thin, self.first = file.split('_')[0], config, thin, first
        self.made, self.ours = ('Hashes.ini', r'[0-9a-f]{8}-([0-9a-f]{8}|index)\.png') if config is None else ('made.txt', r'texupload-.*\.png')

def edge(a):
    """texels around a drawing"""
    return a.m if a.m else REACH if a.around and any(a.around) else PAD

def wide(a):
    """the colours of a drawing with its surroundings: the neighbours where there are some, else its border repeated"""
    if a.m: return list(a.around)
    e = edge(a); w, h = a.w, a.h; col = [a.pal[i] for i in a.px]; left, right, top, bottom = a.around or (None,) * 4; out = []; clamp = lambda v, n: min(max(v, 0), n - 1)
    for y in range(-e, h + e):
        r = clamp(y, h)
        if y < 0 and top: mid = top[-1 - y]
        elif y >= h and bottom: mid = bottom[y - h]
        else: mid = col[r * w:(r + 1) * w]
        out += [left[k][r] for k in range(e - 1, -1, -1)] if left and 0 <= y < h else [mid[0]] * e
        out += mid; out += [right[k][r] for k in range(e)] if right and 0 <= y < h else [mid[-1]] * e
    return out

def inside(big, W, a, n, step=1):
    """cut the border off a picture n times larger -> rows"""
    e = edge(a); return [big[(y * W + e * n) * step:(y * W + (e + a.w) * n) * step] for y in range(e * n, (e + a.h) * n)]

def plain(a):
    """pass 1, x4 -> rows of palette indices"""
    e = edge(a); W, H = a.w + 2 * e, a.h + 2 * e; pal = a.pal
    # a value is an index of the palette, or 1000 + a colour of a neighbour
    val = [1000 + c for c in wide(a)]; own_side = lambda s: not a.m and not (a.around and a.around[s])
    side = [own_side(s) for s in range(4)]
    for y in range(-e, a.h + e):
        if 0 <= y < a.h or side[2 + (y >= a.h)]:
            r = min(max(y, 0), a.h - 1) * a.w; o = (y + e) * W; line = a.px[r:r + a.w]; val[o + e:o + e + a.w] = line
            if side[0]: val[o:o + e] = [line[0]] * e
            if side[1]: val[o + e + a.w:o + W] = [line[-1]] * e
    near = nearness(lambda v: v - 1000 if v >= 1000 else pal[v], thin=a.thin); big = scale2x(scale2x(val, W, H, near), W * 2, H * 2, near); memo = {}
    def own(v):                                       # a neighbour's colour that came in: the nearest one of this palette
        if v < 1000: return v
        if v not in memo:
            c = v - 1000; f = lambda q: (q & 31, q >> 5 & 31, q >> 10 & 31); r = f(c)
            memo[v] = min(set(a.px), key=lambda i: ((pal[i] == 0) != (c == 0), sum((p - q) ** 2 for p, q in zip(f(pal[i]), r))))
        return memo[v]
    one = {v: own(v) for v in set(big)}.__getitem__; rows = [bytes(map(one, r)) for r in inside(big, W * 4, a, 4)]
    return Kept(a, back(a, rows)) if a.follow else rows

class Kept:
    """rows of palette entries, small in memory: a game may have thousands of them"""
    def __init__(self, a, rows): self.w, self.data = a.w * 4, zlib.compress(b''.join(rows), 1)
    def rows(self, pal=None):
        """-> rows of entries (0 to 15 when the art has parts), or of RGBA dots in this palette"""
        b = zlib.decompress(self.data); rows = [b[i:i + self.w] for i in range(0, len(b), self.w)]
        return rows if pal is None else dyed([bytes(v % len(pal) for v in r) for r in rows], pal)

def back(a, rows):
    """a picture x4 -> its rows of palette entries, each dot inside the part of its own texel. rows: of entries (pass 1), or of RGBA dots (the AI's).
    Only entries that the drawing uses in this part are taken: the others may hold any colour in another palette.
    a.kinds: a value for each entry; a dot then takes only an entry of the same value as one of the texels around (lamps that have a colour by night only), and none when all of them are empty in every palette"""
    w, h, px, pal = a.w, a.h, bytes(a.px), a.pal; step = len(rows[0]) // (w * 4); parts = a.follow == 16; part = [v >> 4 if parts else 0 for v in px]
    use = {}; rgb = [c16(c or 0x8000)[:3] for c in pal]; memo = {}; out = []
    for v, q in zip(px, part): use.setdefault(q, set()).add(v)
    void = {q: next((i for i in (sorted(u) + (list(range(q * 16, min(q * 16 + 16, len(pal)))) if parts else [])) if not pal[i]), None) for q, u in use.items()}; full = {q: [i for i in sorted(u) if pal[i]] or sorted(u) for q, u in use.items()}
    best = {}; like = {}; kinds = a.kinds; mine = {q: set(u) for q, u in full.items()}; cost = lambda i, c: 2 * (rgb[i][0] - c[0]) ** 2 + 4 * (rgb[i][1] - c[1]) ** 2 + 3 * (rgb[i][2] - c[2]) ** 2
    def find(q, near, c):
        """the nearest colour; one that is not in the texels around must be nearer by 6 levels"""
        some = kinds and frozenset(kinds[i] for i in near)
        if (q, some) not in like: like[q, some] = [i for i in full[q] if not some or kinds[i] in some] or (full[q] if void[q] is None else [void[q]])
        one = best.get((q, some, c)) or best.setdefault((q, some, c), min((cost(i, c), i) for i in like[q, some]))
        return one[1] if one[1] in near else min([(cost(i, c), i) for i in near if i in mine[q]] + [(one[0] + 324, one[1])])[1]
    if step == 4:                                     # the AI's dots, as whole words
        mask, seen = (int.from_bytes(v, sys.byteorder) for v in (b'\xfc\xfc\xfc\0', b'\0\0\0\xff')); words = [memoryview(r).cast('I') for r in rows]; around = {}
        for y in range(h):
            lines = [bytearray(w * 4) for _ in range(4)]; pairs = list(zip(lines, words[y * 4:y * 4 + 4])); beside = range(max(y - 1, 0), min(y + 2, h))
            for x in range(w):
                q = part[y * w + x]; hole = void[q]; o = x * 4; key = q, b''.join([px[r * w + max(x - 1, 0):r * w + min(x + 2, w)] for r in beside])
                if key not in around: near = frozenset(v for v in key[1] if not parts or v >> 4 == q); around[key] = near, memo.setdefault((q, near), {})
                near, known = around[key]
                for line, word in pairs:
                    for n in range(o, o + 4):
                        v = word[n]
                        if hole is not None and not v & seen: line[n] = hole; continue
                        e = known.get(v & mask)
                        if e is None: e = known[v & mask] = find(q, near, tuple(v.to_bytes(4, sys.byteorder)[:3]))
                        line[n] = e
            out += [bytes(l) for l in lines]
        return out
    for y in range(h):
        lines = [bytearray(w * 4) for _ in range(4)]
        for x in range(w):
            at = y * w + x; q = part[at]; near = None
            for k in range(4):
                line = rows[y * 4 + k]; o = x * 4
                cell = line[o:o + 4]
                if not parts or all(v >> 4 == q for v in cell): lines[k][o:o + 4] = cell; continue
                for n in range(o, o + 4):
                    v = line[n]
                    if v >> 4 == q: lines[k][n] = v; continue
                    c = rgb[v]; empty = not pal[v]
                    if empty and void[q] is not None: lines[k][n] = void[q]; continue
                    if near is None: near = frozenset(px[r * w + t] for r in range(max(y - 1, 0), min(y + 2, h)) for t in range(max(x - 1, 0), min(x + 2, w)) if part[r * w + t] == q)
                    key = q, near, c[0] >> 2, c[1] >> 2, c[2] >> 2
                    if key not in memo: memo[key] = find(q, near, c)
                    lines[k][n] = memo[key]
        out += [bytes(l) for l in lines]
    return out

def before(a):
    """pass 1 at x2 on the padded colours -> RGB rows for a page of the AI"""
    e = edge(a); W, H = a.w + 2 * e, a.h + 2 * e; big = scale2x(fill(wide(a), W, H), W, H, nearness(lambda v: v)); tab = {v: c16(v)[:3] for v in set(big)}
    return [b''.join([tab[v] for v in big[y * W * 2:(y + 1) * W * 2]]) for y in range(H * 2)]

def after(job):
    """the AI's picture of one drawing, padded, RGB x4 -> RGBA rows, with its average colours and a sharp transparency"""
    a, rgb = job; e = edge(a); W, H = a.w + 2 * e, a.h + 2 * e; b = [bytearray(rgb[k::3]) for k in range(3)]; col = wide(a); look = [c16(v) for v in fill(list(col), W, H)]
    look = [v for r in inside(look, W, a, 1) for v in r]; o = e * 4
    if a.flat: keep_colour(b, W * 4, o * W * 4 + o, a.w * 4, a.h * 4, means([bytes([v[k] for v in look]) for k in range(3)], a.w, 0, a.w, a.h, 16))
    if a.line: draw = a.line(a)
    else: draw = outline(col, W, H); draw = draw and inside(draw, W * 4, a, 4)
    rows = []
    for y in range(a.h * 4):
        r = bytearray(b'\xff' * (a.w * 16)); s = (y + o) * W * 4 + o
        for k in range(3): r[k::4] = b[k][s:s + a.w * 4]
        if draw:
            for x, v in enumerate(draw[y]):
                if not v: r[x * 4:x * 4 + 4] = b'\0\0\0\0'
                elif v == 2: r[x * 4 + 3] = 127     # see-through, over a texel that is empty on the disc
        rows.append(bytes(r))
    return rows

def pages(arts):
    """place every padded drawing on pages, x2 -> [[(number, x, y)]]"""
    out = []; x = y = row = 0; now = []
    for n in sorted((n for n in range(len(arts)) if not arts[n].small), key=lambda n: (-arts[n].h - 2 * edge(arts[n]), -arts[n].w)):
        w, h = (arts[n].w + 2 * edge(arts[n])) * 2, (arts[n].h + 2 * edge(arts[n])) * 2
        if w > PAGE or h > PAGE: raise ValueError('a drawing of %d x %d is larger than a page' % (arts[n].w, arts[n].h))
        if x + w > PAGE: x = 0; y += row; row = 0
        if y + h > PAGE: out.append(now); now = []; x = y = row = 0
        now.append((n, x, y)); x += w; row = max(row, h)
    return out + [now] if now else out

def write_page(job):
    path, items = job; b = bytearray(b'\x80\x80\x80\xff' * (PAGE * PAGE))
    for a, x, y in items:
        w = (a.w + 2 * edge(a)) * 2
        for r, row in enumerate(before(a)):
            s = ((y + r) * PAGE + x) * 4
            for k in range(3): b[s + k:s + k + w * 4:4] = row[k::3]
    png(path, PAGE, PAGE, bytes(b)); return 1

def read_page(job):
    """-> [(number, RGBA rows or None when the card returned a damaged picture)]"""
    src, dst, items = job; W, H, c, b = read_png(dst); sw, sh, sc, sb = read_png(src); out = []
    if (W, H) != (PAGE * 2, PAGE * 2): raise ValueError('unexpected size: ' + dst)
    for n, a, x, y in items:
        w, h = (a.w + 2 * edge(a)) * 2, (a.h + 2 * edge(a)) * 2
        cut = lambda d, S, c, m: b''.join(d[((y * m + r) * S + x * m) * c:((y * m + r) * S + (x + w) * m) * c] for r in range(h * m))
        big, small = cut(b, W, c, 2), cut(sb, sw, sc, 1)
        if c == 4:                                                           # a slice for each colour: one object a dot held 300 MB for one large screen
            o = bytearray(len(big) // 4 * 3)
            for k in range(3): o[k::3] = big[k::4]
            big = bytes(o)
        out.append((n, None if damaged([big[k::3] for k in range(3)], w * 2, (w, h, sc, small), 2 * edge(a)) else Kept(a, back(a, after((a, big)))) if a.follow else after((a, big))))
    return out

def other_kind(w, h, mode, kinds, near=None):
    """for a sheet's away: 1 for each texel that only drawings of the other kind (16 or 256 colours) use, by the game's own tables. Read in this kind
    it is noise. A texel that both kinds use, or that no table names, stays 0. kinds: (places of 16 colours, of 256); near: the same, to keep"""
    W = w * (2 if mode else 4); m = bytearray(W * h)
    def mark(places, v):
        for x, y, pw, ph in places:
            for r in range(y, y + ph): m[r * W + x:r * W + x + pw] = v * pw
    mark([((x + 1) // 2, y, (x + pw) // 2 - (x + 1) // 2, ph) if mode else (x * 2, y, pw * 2, ph) for x, y, pw, ph in kinds[1 - mode]], b'\1')
    mark((near or kinds)[mode], b'\0'); return bytes(m)

def opposite(col, w, h):
    """(across, down): do two opposite edges of a texture join? The game then repeats it, and both passes must go on over the joint"""
    def join(line, inward, other):
        def diff(a, b):
            d = [sum(abs((p >> s & 31) - (q >> s & 31)) for s in (0, 5, 10)) * 8 / 3 for p, q in zip(a, b) if p and q]
            return sum(d) / len(d) if len(d) * 2 >= len(a) else None
        E = [col[y * w + x] for x, y in line]
        if sum(v == 0 for v in E) * 2 > len(E): return False
        g = diff(E, [col[(y + inward[1]) * w + x + inward[0]] for x, y in line]); o = diff(E, [col[(y + other[1]) * w + x + other[0]] for x, y in line])
        return o is not None and o <= max(1.3 * (g or 0), 10)
    if col.count(0) * 10 > w * h: return False, False
    return w >= 8 and join([(0, y) for y in range(h)], (1, 0), (w - 1, 0)), h >= 8 and join([(x, 0) for x in range(w)], (0, 1), (0, h - 1))

def direct(w, h, px, arts, size=64):
    """a picture of 16 bits a dot, px = its colours, cut into drawings of at most 256 colours that see each other -> put, for mode 2. The dots that are
    0 stay empty: give 0x8000 for black where the game shows the picture without drawing it"""
    put = {}; todo = [(x, y, min(size, w - x), min(size, h - y)) for y in range(0, h, size) for x in range(0, w, size)]
    while todo:
        x, y, tw, th = todo.pop(0); col = [c for r in range(y, y + th) for c in px[r * w + x:r * w + x + tw]]; pal = sorted(set(col))
        if len(pal) > 256: a, b = tw - tw // 2, th - th // 2; todo += [(x + i, y + j, m, n) for j, n in ((0, b), (b, th - b)) for i, m in ((0, a), (a, tw - a))]; continue
        at = {c: n for n, c in enumerate(pal)}; clamp = lambda v, n: min(max(v, 0), n - 1); xs = [clamp(v, w) for v in range(x - REACH, x + tw + REACH)]
        put[x, y, tw, th] = len(arts)
        arts.append(Art(tw, th, bytes(at[c] for c in col), tuple(pal), [px[clamp(r, h) * w + v] for r in range(y - REACH, y + th + REACH) for v in xs], REACH, flat=False))
    return put

def solid(a): return None
def around(w, h, across, down): return [y % h if down else min(max(y, 0), h - 1) for y in range(-PAD, h + PAD)], [x % w if across else min(max(x, 0), w - 1) for x in range(-PAD, w + PAD)]
def texture(w, h, px, pal, redraw=False):
    """the Art of a texture that stands alone: wrapped where it repeats, its holes filled for the AI, its outline kept apart in more.
    redraw: a palette that a straight line cannot follow (see follow()) takes the AI's picture drawn back to the entries, instead of keeping pass 1"""
    px = tuple(px); col = [pal[i] for i in px]; joins = opposite(col, w, h); iy, ix = around(w, h, *joins)
    a = Art(w, h, px, pal, [v or 0x8000 for v in (lambda f: [f[y * w + x] for y in iy for x in ix])(filled(col, w, h))], PAD, line=solid, more=joins); a.redraw = redraw; return a
def filled(col, w, h): return fill(list(col), w, h) if col.count(0) not in (0, w * h) else col
def holes(px, pal):
    """which of its entries are empty: two palettes may share an art only when this is the same for both"""
    return tuple(i for i in sorted(set(px)) if not pal[i])

def texture_1(job):
    """pass 1 of a texture, one picture for each of its names -> for each, the alpha of its dots"""
    a, out, names = job; w, h = a.w, a.h; W, H = w + 2 * PAD, h + 2 * PAD; iy, ix = around(w, h, *a.more); col = [a.pal[i] for i in a.px]; pad = lambda t: [t[y * w + x] for y in iy for x in ix]
    # a value is an entry of the palette, or 256 + the place of a hole: what fills it is not a colour of the palette, and follows each palette
    full = filled(col, w, h); near = nearness(lambda v: a.pal[v] if v < 256 else full[v - 256], thin=a.thin)
    big = scale2x(scale2x(pad([i if c else 256 + n for n, (i, c) in enumerate(zip(a.px, col))]), W, H, near), W * 2, H * 2, near); big = [v for r in inside(big, W * 4, a, 4) for v in r]
    used = sorted(set(big)); few = len(used) <= 256; line = outline(pad(col), W, H); line = line and [m for r in inside(line, W * 4, a, 4) for m in r]; alphas = []
    if few: at = {v: n for n, v in enumerate(used)}; big = bytes([at[v] for v in big]); draw = lambda t: big.translate(bytes([t[v] for v in used]).ljust(256, b'\0'))
    else: draw = lambda t: bytes([t[v] for v in big])
    for name, pal, semi in names:
        look = pal or a.pal; full = filled([look[i] for i in a.px], w, h); tab = {v: look[v] if v < 256 else full[v - 256] for v in used}; alpha = draw({v: 143 if semi and c & 0x8000 else 255 for v, c in tab.items()})
        if line: alpha = bytes([0 if not m else 127 if semi and m == 2 else v for m, v in zip(line, alpha)])
        rgba = bytearray(len(big) * 4); rgba[3::4] = alpha; rgb = {v: c16(c or 0x8000) for v, c in tab.items()}
        for k in range(3): rgba[k::4] = draw({v: c[k] for v, c in rgb.items()})
        write_texture(os.path.join(out, name), a, rgba); alphas.append(zlib.compress(alpha, 1))
    return alphas

def write_texture(path, a, rgba):
    """a dot that is not seen is black: the engine blends its colour in at the edge"""
    alpha = rgba[3::4]
    if 0 in alpha:
        mask = alpha.translate(b'\0' + b'\1' * 255)
        for k in range(3): rgba[k::4] = bytes(map(int.__mul__, rgba[k::4], mask))
    png(path, a.w * 4, a.h * 4, bytes(rgba))

def follow(a, pal):
    """the same texture in another palette (a fade, a light): -> for each channel 256 levels that turn one into the other, or None when a straight line
    does not do it within 10 levels: such a texture keeps pass 1 in that palette"""
    use = collections.Counter(a.px); pair = [(c16(a.pal[i] or 0x8000), c16(pal[i] or 0x8000), n) for i, n in use.items() if a.pal[i] and pal[i]]; out = []
    for k in range(3):
        n = sum(m for *_, m in pair) or 1; x = sum(p[k] * m for p, _, m in pair) / n; y = sum(q[k] * m for _, q, m in pair) / n
        v = sum((p[k] - x) ** 2 * m for p, _, m in pair); f = sum((p[k] - x) * (q[k] - y) * m for p, q, m in pair) / v if v else 0
        if any(abs(y + f * (p[k] - x) - q[k]) > 10 for p, q, _ in pair): return None
        out.append(bytes(min(max(round(y + f * (c - x)), 0), 255) for c in range(256)))
    return out

def told_apart(a, pal):
    """can the AI's picture be drawn back to entries for this palette? Not when two entries look the same in the drawing's own and differ in this one"""
    f = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31); far = lambda p, q: max(abs(i - j) for i, j in zip(f(p), f(q))); use = [i for i in sorted(set(a.px)) if a.pal[i]]
    return not any(far(a.pal[i], a.pal[j]) < 2 and far(pal[i], pal[j]) > 3 for n, i in enumerate(use) for j in use[:n])

def texture_2(job):
    """pass 2 of a texture in each of its palettes -> how many pictures were written"""
    a, out, names, alphas, rows, shades = job; b = b''.join(rows); n = 0; entries = None
    for (name, pal, _), alpha in zip(names, alphas):
        level = [None] * 3 if pal is None or pal == a.pal else follow(a, pal)
        if level is None:
            if not a.redraw or not told_apart(a, pal): continue
            entries = entries or back(a, rows); level = [None] * 3; rgba = bytearray(b''.join(dyed(entries, pal)))
        else: rgba = bytearray(b)
        rgba[3::4] = zlib.decompress(alpha)
        for k in range(3):
            if level[k]: rgba[k::4] = rgba[k::4].translate(level[k])
            if shades: rgba[k::4] = rgba[k::4].translate(shades)
        write_texture(os.path.join(out, name), a, rgba); n += 1
    return n

NOTHING = b'\0' * 16
def write_sheet(job):
    """one picture of a sheet: base = the sheet with square texels, then the drawings, the largest last. The places in away stay empty"""
    path, w, h, data, mode, pal, put, away = job; tw = w * (4, 2, 1)[mode]; W = tw * 4; size = 4 if pal or mode == 2 else 1; rows = []
    if mode == 2: px = struct.unpack('<%dH' % (w * h), data); tab = {c: c16(c) for c in set(px)}
    else: px = data if mode else bytes(v for b in data for v in (b & 15, b >> 4)); tab = None if pal is None else [c16(c) for c in pal]
    for y in range(h):
        r = px[y * tw:(y + 1) * tw]
        if tab is None: r = b''.join([bytes((v,)) * 4 for v in r])
        elif away: r = b''.join([NOTHING if o else tab[v] * 4 for v, o in zip(r, away[y * tw:(y + 1) * tw])])
        else: r = b''.join([tab[v] * 4 for v in r])
        rows += [bytearray(r) for _ in range(4)]
    for (x, y, aw, ah), art in [q[:2] for q in sorted(put, key=lambda p: (len(p) > 2, p[0][2] * p[0][3]))]:
        if isinstance(art, Kept): art = art.rows(pal) if pal or mode else [bytes(v & 15 for v in r) for r in art.rows()]
        for r, row in enumerate(art): rows[y * 4 + r][x * 4 * size:(x + aw) * 4 * size] = row
    b = b''.join(rows)
    if size == 1: v = bytearray(b'\0\0\0\xff' * len(b)); v[::4] = b; b = bytes(v)
    png(path, W, h * 4, b); return 1

def finished(job):
    """write_sheet, then the sheet's own last step on the file it wrote (a smaller picture, for one)"""
    finish, sheet = job; made = write_sheet(sheet)
    if finish: finish(sheet[0])
    return made

def dyed(rows, pal):
    if isinstance(rows, Kept): return rows         # its colours are given when the sheet is written
    tab = [c16(c) for c in pal]; return [b''.join([tab[v] for v in r]) for r in rows]
def laid(index, rows): return [(k, rows[n]) for k, n in index[1].items()] + [(k, rows[n], 'over') for over in index[2:] for k, n in over.items()]
def sheet_job(out, crc, s, mode, pal, put): return os.path.join(out, '%08x-%s.png' % (crc, '00000000' if mode == 2 else 'index' if pal is None else '%08x' % crc_words(pal))), s['w'], s['h'], s['data'], mode, pal, put, pal and s.get('away', {}).get(mode)

def own_pass_1(first, a):
    rows = first(a); return Kept(a, rows) if a.follow else rows

def pack_1(arts, sheets, out, say, pool, p0, p1, last=True, first=None):
    """the index pictures, and one picture for each palette that no index picture serves -> the drawings, as rows of palette indices.
    One picture a texture: the pictures -> for each art, (its names, their alphas)"""
    if isinstance(sheets, list):
        names = [[] for _ in arts]
        for name, n, pal, semi in sheets: names[n].append((name, pal, semi))
        return list(zip(names, say.pool(pool.imap(texture_1, [(a, out, m) for a, m in zip(arts, names)]), len(arts), p0, p1, 'Pass 1: clean-up')))
    rows = say.pool(pool.imap(functools.partial(own_pass_1, first) if first else plain, arts), len(arts), p0, p0 + (p1 - p0) * .8, 'Pass 1: clean-up'); jobs = []
    for crc, s in sheets.items():
        index = s.get('index'); finish = s.get('finish') if last else None       # pass 2 writes these pictures again
        if index: jobs.append((finish, sheet_job(out, crc, s, index[0], None, laid(index, rows))))
        jobs += [(finish, sheet_job(out, crc, s, m, pal, [(k, dyed(rows[n], pal or arts[n].pal)) for k, n in put.items()])) for (m, pal), put in s['put'].items() if not index or m != index[0]]
    say.pool(pool.imap_unordered(finished, jobs), len(jobs), p0 + (p1 - p0) * .8, p1, 'Pass 1: pictures'); return rows

def whole(path):
    """a PNG that was written to its end"""
    try:
        with open(path, 'rb') as f: f.seek(-12, 2); return f.read() == b'\0\0\0\0IEND\xaeB`\x82'
    except OSError: return False
def left(folder, names):
    """empty the folder of what is not one of these finished pictures; returns the ones that stay"""
    os.makedirs(folder, exist_ok=True); have = set()
    for f in os.listdir(folder):
        if f in names and whole(os.path.join(folder, f)): have.add(f)
        else: os.remove(os.path.join(folder, f))
    return have

def pack_2(tool, exe, arts, sheets, rows, out, say, tmp, pool, p0, p1, p2, gpu=None, way=None):
    """-> (pictures, damaged drawings, what failed or None, note or None). way: DirectML instead of the Vulkan program, which then is not started at all"""
    src = os.path.join(tmp, 'src'); os.makedirs(src); page = pages(arts); name = lambda i: '%04d.png' % i
    stay = os.path.join(os.path.dirname(os.path.abspath(tmp)), 'tools', 'unfinished')      # the AI's pages outlive a run that is stopped: the next one asks only for the others
    names = []; n = len(say.pool(pool.imap_unordered(write_page, [(os.path.join(src, name(i)), [(arts[k], x, y) for k, x, y in p]) for i, p in enumerate(page)]), len(page), p0, p1, 'Preparing pass 2'))
    for i in range(n):                                # a page is known by what is on it
        with open(os.path.join(src, name(i)), 'rb') as f: key = hashlib.sha256(f.read()).hexdigest()[:32] + '.png'
        os.replace(os.path.join(src, name(i)), os.path.join(src, key)); names.append(key)
    n = len(set(names)); say(p1, 'Pass 2: testing the graphics card', True); found = [] if way else cards(exe, say, tmp); what = []
    if way: todo = [(way, way.title)]
    elif gpu is not None: todo = [(gpu, dict(found).get(gpu, 'graphics card %d' % gpu))]
    else: todo = found[:1] + [c for c in found if c[1] != found[0][1]][:1] or [(None, 'the graphics card')]
    for turn, (card, title) in enumerate(todo):
        if turn: say(p1, 'Pass 2: testing ' + title, True)
        dst = os.path.join(stay, hashlib.sha256((MODEL + ' ' + title).encode()).hexdigest()[:12]); why = try_card(exe, card, say, tmp); hd = {}
        if not why:
            have = left(dst, set(names)); done = lambda: len(os.listdir(dst)); say(p1, 'Pass 2: AI' + (': %d of %d pages are there from the run before' % (len(have), n) if have else ''), True)
            ask = os.path.join(tmp, 'ask-%d' % turn); os.makedirs(ask); code, err = 0, ''
            for f in set(names) - have: os.rename(os.path.join(src, f), os.path.join(ask, f))
            if len(have) < n: code, err = ask_ai(exe, card, ask, dst, say, lambda: say(p1 + (p2 - p1) * done() / n, 'Pass 2: AI: %d of %d' % (done(), n)))
            for f in os.listdir(ask): os.rename(os.path.join(ask, f), os.path.join(src, f))
            if LOST.decode() in err: why = 'the graphics card stopped (Vulkan error -4) after %d of %d pictures' % (done(), n)
            elif code or done() != n: why = 'Real-ESRGAN failed (%d of %d pictures): %s' % (done(), n, last(code, err))
            else:
                for part in say.pool(pool.imap_unordered(read_page, [(os.path.join(src, names[i]), os.path.join(dst, names[i]), [(k, arts[k], x, y) for k, x, y in p]) for i, p in enumerate(page)]), len(page), p2, p2 + (.95 - p2) * .6, 'Finishing'): hd.update(part)
                bad = sum(v is None for v in hd.values())           # before the kept ones are taken out
                if bad * 20 > max(len(arts), 20): why = 'the graphics card returned damaged pictures (%d of %d)' % (bad, len(arts))
        if not why: break
        what.append((title, why)); print('pass 2 on %s: %s' % (title, why), file=sys.stderr, flush=True)
    else: shutil.rmtree(stay, ignore_errors=True); return 0, 0, '. '.join('%s: %s' % w for w in what) + ('' if way else '. Pass 2 needs a graphics card with Vulkan or Metal'), None
    if tool.blend: tool.blend(arts, hd, say, pool, p2 + (.95 - p2) * .6, p2 + (.95 - p2) * .7)
    note = '%s was used, because %s failed: %s' % (title, what[0][0], what[0][1]) if what else None
    if isinstance(sheets, list):
        jobs = ((arts[k], out, *rows[k], hd[k], tool.shades) for k in hd if hd[k]); total = sum(v is not None for v in hd.values())
        made = say.pool(pool.imap_unordered(texture_2, jobs), total, p2 + (.95 - p2) * .7, .98, 'Pass 2: pictures'); say.card = title; return sum(made), bad, None, note
    for k, v in hd.items():
        if isinstance(v, Kept): rows[k] = v; hd[k] = None
    def art(k, pal):
        if hd.get(k): return [r.translate(tool.shades) for r in hd[k]] if tool.shades else hd[k]
        return dyed(rows[k], pal or arts[k].pal)
    jobs = ((s.get('finish'), sheet_job(out, crc, s, m, pal, [(k, art(q, pal)) for k, q in put.items()])) for crc, s in sheets.items() for (m, pal), put in s['put'].items())
    again = [(crc, s) for crc, s in sheets.items() if s.get('index') and any(isinstance(rows[n], Kept) for places in s['index'][1:] for n in places.values())]   # their index picture is made from the AI's
    jobs = itertools.chain(jobs, ((s.get('finish'), sheet_job(out, crc, s, s['index'][0], None, laid(s['index'], rows))) for crc, s in again))
    total = sum(len(s['put']) for s in sheets.values()) + len(again); say.pool(pool.imap_unordered(finished, jobs), total, p2 + (.95 - p2) * .7, .98, 'Pass 2: pictures'); say.card = title
    return total, bad, None, note

def head(tool, out):
    try:
        with open(os.path.join(out, tool.made), encoding='utf-8', errors='replace') as f: return f.read(400)
    except OSError: return ''
def is_ours(tool, out): return 'made by ' + tool.file in head(tool, out)
def info(tool, out):
    """(version, passes) of a pack that this tool made, else (0, 0)"""
    m = re.search(r'version=(\d+) passes=(\d)', head(tool, out)); return (int(m[1]), int(m[2])) if m and is_ours(tool, out) else (0, 0)
def untouched(tool, folder):
    """true when the pack is as this tool left it: no other file and no picture newer than the file that says how it was made, which is written last"""
    try:
        t = os.stat(os.path.join(folder, tool.made)).st_mtime + 2
        return all(re.fullmatch(tool.ours, e.name) and e.stat().st_mtime <= t for e in os.scandir(os.path.join(folder, tool.images)))
    except OSError: return False
def write_ini(tool, folder, passes, failed=False, gpu=None, card=None):
    if tool.config is not None:
        with open(os.path.join(folder, 'config.yaml'), 'w') as f: f.write(tool.config)
    with open(os.path.join(folder, tool.made), 'w') as f:
        f.write('; %s HD textures, made by %s from your own disc\n; version=%d passes=%d%s gpu=%s\n' % (tool.name, tool.file, tool.version, passes, ' ai=failed' if failed else '', 'auto' if gpu is None else gpu))
        if card: f.write('; pass 2 on: %s\n' % card)

def build(tool, a, say, tmp, pool):
    """make the pictures in tmp/new; returns (number of passes, why pass 2 is missing or not complete, or None, worth another try)"""
    new = os.path.join(tmp, 'new'); os.makedirs(new); exe = why = way = None; again = False; dml = directml() if a.ai else None
    if a.ai:
        try:
            cache = a.ai_cache or os.path.join(a.out, 'tools'); exe = find_ai(a.ai) if a.ai != 'download' else get_ai(cache, say)
            if not exe: sys.exit('no realesrgan-ncnn-vulkan with models/%s-x2.bin in %s' % (MODEL, a.ai))
            if dml and (a.directml or a.gpu is None): way = dml.find(cache, a.directml, say)      # --gpu names a card of the Vulkan program
        except NoAI as e: exe = None; why = str(e); again = isinstance(e, NoDownload)
    if why and a.launcher and is_ours(tool, a.out): return 0, why, again     # a pass 1 pack is already there
    say(.1, 'Reading the disc', True)
    try:
        arts, sheets = tool.read(a.source, a.only, say)
        for x in arts: x.thin = tool.thin
    except (OSError, ValueError, struct.error) as e: sys.exit(str(e))
    if len(arts) < tool.few and not a.only: sys.exit('only %d drawings found: is this %s (Europe)?' % (len(arts), tool.name))
    rows = pack_1(arts, sheets, new, say, pool, .12, .4 if exe else .97, not exe, tool.first)
    if not exe: return 1, why, again
    n, bad, err, note = pack_2(tool, exe, arts, sheets, rows, new, say, tmp, pool, .4, .5, .75, a.gpu, way)
    if err:                                           # the pictures of pass 1 are the pack: give them their last step
        if not isinstance(sheets, list):
            for f in os.listdir(new): say.check(); finish = sheets[int(f[:8], 16)].get('finish'); finish and finish(os.path.join(new, f))
    if err: return 1, (dml.OFFER if dml and not way and dml.nvidia() else '') + err, False
    note = [note] if note else []
    if bad: note.append('%d of %d drawings came back damaged from the graphics card and keep pass 1' % (bad, len(arts)))
    return 2, '. '.join(note) or None, False

def main(tool):
    p = argparse.ArgumentParser(description=tool.doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('source'); p.add_argument('--out', required=True); p.add_argument('--ai', nargs='?', const='download')
    p.add_argument('--gpu', type=int, help='graphics card for pass 2: 0, 1, 2... (default: the first real one, then another one when that one fails)')
    p.add_argument('--ai-cache', help='where the downloaded Real-ESRGAN is kept (default: <pack dir>/tools)')
    p.add_argument('--directml', action='store_true', help='Windows with an NVIDIA card: run pass 2 on DirectML; its packages are downloaded once (38 MB), beside Real-ESRGAN')
    if tool.only: p.add_argument(tool.only[0], dest='only', help=tool.only[1])
    p.add_argument('--launcher', action='store_true', help=argparse.SUPPRESS); p.set_defaults(only=None)
    p.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) // 2)); a = p.parse_args(); out = os.path.join(a.out, tool.images); say = Report(a.launcher)
    if os.path.isdir(out) and os.listdir(out) and not is_ours(tool, a.out): sys.exit(out + ' holds a pack that this tool did not make: choose another folder, or move it away')
    os.makedirs(a.out, exist_ok=True); prefix = tool.short + '-hd-'
    for d in os.listdir(a.out):                       # left by a run that was cut short
        if d.startswith(prefix): shutil.rmtree(os.path.join(a.out, d), ignore_errors=True)
    with tempfile.TemporaryDirectory(prefix=prefix, dir=a.out) as tmp, multiprocessing.Pool(a.jobs) as pool:
        passes, why, again = build(tool, a, say, tmp, pool)
        if why: why = ('Pass 2 left out: ' if passes < 2 else '') + ' '.join(why.split())
        if why and not a.launcher: print(why, file=sys.stderr)
        if passes:
            say(.99, 'Installing the pack', True); new = os.path.join(tmp, 'new')
            if os.path.isdir(out):                    # pictures that the player changed are kept aside
                os.rename(out, os.path.join(tmp, 'old') if untouched(tool, a.out) else os.path.join(a.out, 'your-pictures-%d' % time.time()))
            os.rename(new, out); write_ini(tool, a.out, passes, why and passes < 2 and not again, a.gpu, say.card)
            if passes == 2: shutil.rmtree(os.path.join(a.out, 'tools', 'unfinished'), ignore_errors=True)   # the AI's pages: kept until here, for a run that is stopped
    n = len(os.listdir(out)); text = '%d HD pictures, %s' % (n, 'pass 1 and pass 2 (AI)' + (' on ' + say.card if say.card else '') if passes == 2 else 'pass 1 only')
    if why: text += '. ' + why[:240]
    with open(os.path.join(a.out, 'status.txt'), 'w') as f: f.write(text + '\n')
    say(1, text, True)

def run(tool):
    try: main(tool)
    except KeyboardInterrupt: sys.exit('stopped')
