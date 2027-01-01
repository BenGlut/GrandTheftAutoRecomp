#!/usr/bin/env python3
"""dualpass_dml.py: a second way to run pass 2 of dualpass.py, for NVIDIA cards on Windows: the same model on DirectML instead of Vulkan.
Contains no game data and no model: it reads the two model files that come with Real-ESRGAN, and nothing else is accepted (SHA-256).

  DirectML way: Gregware-p. The map from the ncnn files to an ONNX graph, the tiles, the transparency, the choice of the card through DXGI and the
  settings of ONNX Runtime are from their code, tested by them on an RTX 5090 where the Vulkan program returns empty pictures or loses the card.

dualpass.py calls find(). The work itself runs in a process of its own, one for a folder of pictures:
  dualpass_dml.py --cards                        the graphics cards that Windows names
  dualpass_dml.py --install FOLDER               download the two packages into FOLDER, a private folder: the system's Python is not touched
  dualpass_dml.py --run PACKAGES --models M --adapter N:LUID SRC DST     every PNG of SRC, twice as large, under the same name in DST

Packages: numpy and onnxruntime-directml, nothing else. onnxruntime-directml also names flatbuffers, packaging, protobuf and sympy, but its sources (1.24.4)
import them only in tools that we do not use; so the two wheels, which are zip files, are unpacked without pip. The graph is written here, byte by byte
(onnx is not needed), and the pictures are read and written by dualpass.py (pillow is not needed)."""
import argparse, collections, functools, hashlib, math, os, re, shutil, struct, sys, sysconfig, tempfile, time, zipfile
if __name__ == '__main__': sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # python -I leaves it out
import dualpass as d

NUMPY, ORT = '2.5.5', '1.24.4'
PYPI = 'https://files.pythonhosted.org/packages/'
def _pin(tag, *files): return tuple((name, PYPI + '%s/%s-%s-%s-%s-win_amd64.whl' % (path, name.replace('-', '_'), v, tag, tag), size, digest) for name, v, path, size, digest in files)
PINS = {         # by version of Python: (name, address, size, SHA-256), from the pages of PyPI
    'cp312': _pin('cp312', ('numpy', NUMPY, 'd1/71/b1ce51834c21020d189332979d38ba7350eb6cd7ca8c8ec424a663b0ca6f', 12580189, '919eb420662b0b4ba34889df503f3d5329775b0c1d5f7e5f5af4fba8315b1e30'),
                  ('onnxruntime-directml', ORT, '88/ea/33814eb0ec96775eda4c1d30b0d86e91d7d2cd0d84c66d3915aef0e06fa3', 25111930, 'f2ecb68b7b7b259d2ef3112ae760149f9b5a1e7c0fbb73d539da6250a648a614')),
    'cp313': _pin('cp313', ('numpy', NUMPY, '45/74/bb9161943fb65caf24e4bb04c788f5c7815e6cb78ac595e7f46781033c82', 12573354, 'e0608d1585557b68dcb6a70a41654f7536567960afad79d91752d2863b242b68'),
                  ('onnxruntime-directml', ORT, '60/53/2bd2696fac19cf8ca55496a0bcfe431f3aff9579eabbb0e231dc238acf6f', 25112253, '2f1031cb2281e5b27cca9efe0b9399317c7286e4d226f7a79d4ab79bbd94d19e')),
    'cp314': _pin('cp314', ('numpy', NUMPY, '74/e2/494516771374b43060c1b778b371cba53d576abd3aee1275eecd73896e3b', 12710543, '20145b11776d2f7570cd61351b156a51d3a341822282095baa819d87272bc710'),
                  ('onnxruntime-directml', ORT, 'b7/04/816932a3ade867a687e406716ca76e0774c6b921545b45818e3ebfcc54ce', 25571098, '51d86bb949488e572b00422f344990a4a81d982416d73b6c0e4ced2bcd423d19'))}
QUIET = 300      # seconds without a new picture before the process is stopped
OFFER = 'NVIDIA card: start the tool again with --directml to try its other way (38 MB, once). '

# ---- the card ------------------------------------------------------------------------------------------------------------------------------
NVIDIA, MICROSOFT, BASIC = 0x10de, 0x1414, 0x8c                # BASIC: Microsoft Basic Render Driver, the software adapter (WARP)
Card = collections.namedtuple('Card', 'index vendor device name luid')

def adapters():
    """the graphics cards in the order of DXGI, which is the order that DirectML counts in (not the one of Vulkan)"""
    import ctypes as ct
    ptr, u32 = ct.c_void_p, ct.c_uint32
    class Desc(ct.Structure):
        _fields_ = [('label', ct.c_wchar * 128), ('vendor', u32), ('device', u32), ('subsystem', u32), ('revision', u32), ('memory', ct.c_size_t * 3), ('luid', ct.c_uint64)]
    def call(obj, slot, *types): return ct.WINFUNCTYPE(u32, ptr, *types)(ct.cast(obj, ct.POINTER(ct.POINTER(ptr))).contents[slot])
    dxgi = ct.WinDLL('dxgi.dll', winmode=0x800)                # from System32 only
    factory = ptr(); out = []
    if dxgi.CreateDXGIFactory(bytes.fromhex('ec66717bc721ae44b21ac9ae321ae369'), ct.byref(factory)): raise OSError('CreateDXGIFactory failed')
    try:
        for n in range(64):
            card = ptr(); hr = call(factory, 7, u32, ct.POINTER(ptr))(factory, n, ct.byref(card))      # EnumAdapters
            if hr == 0x887a0002: break                         # no more
            if hr: raise OSError('EnumAdapters failed')
            try:
                desc = Desc()
                if call(card, 8, ct.POINTER(Desc))(card, ct.byref(desc)): raise OSError('GetDesc failed')
                out.append(Card(n, desc.vendor, desc.device, desc.label.strip(), desc.luid))
            finally: call(card, 2)(card)
    finally: call(factory, 2)(factory)
    return out

def choose(cards):
    """-> (the first NVIDIA card, how many there are), or None"""
    mine = [c for c in cards if c.vendor == NVIDIA]; return (mine[0], len(mine)) if mine else None

def nvidia():
    """choose() on this computer; None too when Windows does not answer: the Vulkan way then stays"""
    try: return choose(adapters())
    except (OSError, AttributeError, ValueError): return None

# ---- the packages --------------------------------------------------------------------------------------------------------------------------
def tag():
    """the name of this Python in PINS, or None"""
    if sysconfig.get_platform() != 'win-amd64' or sysconfig.get_config_var('Py_GIL_DISABLED'): return None
    name = 'cp%d%d' % sys.version_info[:2]; return name if name in PINS else None
def folder(cache): return os.path.join(os.path.abspath(cache), 'directml-%s-%s' % (ORT, tag()))
def pinned(): return ''.join('%s %s\n' % (url.rsplit('/', 1)[1], digest) for _, url, _, digest in PINS[tag()])
def ready(cache):
    """install() ended well there, with the packages that this version wants"""
    try:
        with open(os.path.join(folder(cache), 'packages.txt')) as f: return bool(tag()) and f.read() == pinned()
    except OSError: return False

def unpack(wheel, to):
    """a wheel is a zip file whose names start from the folder of the packages"""
    with zipfile.ZipFile(wheel) as z:
        for n in z.namelist():
            m = re.match(r'[^/]+\.data/(\w+)/(.*)', n); name = m[2] if m else n
            if n.endswith('/') or m and m[1] not in ('purelib', 'platlib'): continue
            parts = name.split('/')
            if '..' in parts or '' in parts or '\\' in name or ':' in name: raise zipfile.BadZipFile('unexpected name: ' + n)
            path = os.path.join(to, *parts); os.makedirs(os.path.dirname(path), exist_ok=True)
            with z.open(n) as a, open(path, 'wb') as b: shutil.copyfileobj(a, b)

def runtime():
    """is the C++ runtime of Microsoft there? onnxruntime needs it, and it is not ours to install"""
    return all(os.path.isfile(os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', n)) for n in ('msvcp140.dll', 'vcruntime140_1.dll'))

def install(cache, say):
    """the explicit step: download the two packages, check them, unpack them into a private folder in cache. No pip, no elevation, nothing outside cache"""
    if not tag(): raise d.NoAI('the DirectML way needs Python 3.12, 3.13 or 3.14 for 64 bit Windows')
    if not runtime(): raise d.NoAI('the DirectML way needs the "Visual C++ Redistributable" (x64) of Microsoft: install it, then try again')
    pins = PINS[tag()]; home = folder(cache); text = 'Downloading the DirectML packages (%d MB, once)' % round(sum(p[2] for p in pins) / 1e6)
    try:
        os.makedirs(cache, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='download-', dir=cache) as tmp:
            new = os.path.join(tmp, 'new'); os.makedirs(new)
            for name, url, size, digest in pins:
                z = os.path.join(tmp, name + '.whl'); d.fetch(url, z, size, digest, say, '%s: %s' % (text, name), name); unpack(z, new)
            with open(os.path.join(new, 'packages.txt'), 'w', newline='\n') as f: f.write(pinned())
            shutil.rmtree(home, ignore_errors=True); os.rename(new, home)
    except (OSError, zipfile.BadZipFile) as e: raise d.NoAI('the DirectML packages could not be installed: %s' % e)
    return home

# ---- what dualpass.py sees -----------------------------------------------------------------------------------------------------------------
class Quiet(Exception): pass
class Way:
    """stands for a card of the Vulkan program: ask() gives it a folder of pictures"""
    def __init__(self, packages, card, count):
        self.packages, self.card = packages, card; self.title = card.name + ' (DirectML%s)' % (', the first of %d NVIDIA cards' % count if count > 1 else '')
    def ask(self, exe, src, dst, say, state):
        """like dualpass.ask_ai() -> (code, text). One process, one try"""
        seen = [-1, 0]
        def watch():
            state(); n = len(os.listdir(dst))
            if n != seen[0]: seen[:] = n, time.time()
            elif time.time() - seen[1] > QUIET: raise Quiet
        cmd = [sys.executable, '-I', '-S', os.path.abspath(__file__), '--run', self.packages, '--models', os.path.join(os.path.dirname(exe), 'models'),
               '--adapter', '%d:%x' % (self.card.index, self.card.luid), os.path.abspath(src), os.path.abspath(dst)]
        try: return say.run(cmd, watch, env=dict(os.environ, OPENBLAS_NUM_THREADS='1'))
        except Quiet: return 1, 'DirectML: no new picture for %d seconds, stopped' % QUIET
        except OSError as e: return 1, 'DirectML: cannot start: %s' % e

def find(cache, want, say):
    """-> the Way for this computer, or None: keep the Vulkan way. want: the player asked for this way, so the packages may be downloaded"""
    found = nvidia()
    if not found: return None
    if not ready(cache):
        if not want: return None
        install(cache, say)
    return Way(folder(cache), *found)

# ---- the model as an ONNX graph ------------------------------------------------------------------------------------------------------------
PARAM = 'b88ff4f00ebf019a7fdac17fdd45a7fd3665d37509efc5baf2e4da2e24420a04'
BIN = '548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d'
SHAPE = [(64, 3)] + [(64, 64)] * 16 + [(48, 64)]              # (out, in) of the 18 convolutions of 3 x 3; all but the last have a PReLU behind them
Layer = collections.namedtuple('Layer', 'out into kernel bias slope')     # three times bytes of little-endian floats; slope None: no PReLU

def layers(data, shape):
    """the weights in an ncnn .bin: kernels as half floats, which become floats here, the rest as floats"""
    out = []; p = 0
    def take(kind, n):
        nonlocal p
        size = struct.calcsize('<%d%s' % (n, kind)); b = data[p:p + size]; p += size
        if len(b) != size: raise ValueError('the model file is too short')
        return b if kind == 'f' else struct.pack('<%df' % n, *struct.unpack('<%de' % n, b))
    for i, (n, c) in enumerate(shape):
        if data[p:p + 4] != b'\x47\x6b\x30\x01': raise ValueError('half floats expected in the model file')
        p += 4; out.append(Layer(n, c, take('e', n * c * 9), take('f', n), take('f', n) if i < len(shape) - 1 else None))
    if p != len(data): raise ValueError('the model file is too long')
    return out

def model(folder):
    """the layers of the one model that this file knows"""
    read = {}
    for end, digest in (('.param', PARAM), ('.bin', BIN)):
        with open(os.path.join(folder, d.MODEL + '-x2' + end), 'rb') as f: read[end] = f.read()
        if hashlib.sha256(read[end]).hexdigest() != digest: raise ValueError('unexpected model file ' + d.MODEL + '-x2' + end)
    return layers(read['.bin'], SHAPE)

# Protocol buffers, as much as an ONNX file needs: a number is field << 3 and a varint, all else is field << 3 | 2, a length and the bytes.
# The numbers of the fields are those of onnx.proto.
def varint(v):
    out = bytearray()
    while v > 127: out.append(v & 127 | 128); v >>= 7
    return bytes(out + bytes((v,)))
def num(field, v): return varint(field << 3) + varint(v)
def put(field, b): b = b.encode() if isinstance(b, str) else b; return varint(field << 3 | 2) + varint(len(b)) + b
def attribute(name, v):
    if isinstance(v, int): return put(1, name) + num(3, v) + num(20, 2)
    if isinstance(v, str): return put(1, name) + put(4, v) + num(20, 3)
    return put(1, name) + b''.join(num(8, n) for n in v) + num(20, 7)
def node(kind, into, out, **more): return b''.join(put(1, n) for n in into) + put(2, out) + put(3, out) + put(4, kind) + b''.join(put(5, attribute(k, v)) for k, v in more.items())
def tensor(name, shape, floats): return b''.join(num(1, n) for n in shape) + num(2, 1) + put(8, name) + put(9, floats)
def picture(name, h, w): return put(1, name) + put(2, put(1, num(1, 1) + put(2, b''.join(put(1, num(1, n)) for n in (1, 3, h, w)))))

def graph(model, h, w):
    """the bytes of the ONNX file for pictures of h x w: "rgb" (1, 3, h, w), 0 to 1 -> "result" (1, 3, 2h, 2w)"""
    nodes, tensors = [], []; v = 'rgb'
    def const(name, shape, floats): tensors.append(tensor(name, shape, floats)); return name
    def op(kind, into, out, **more): nodes.append(node(kind, into, out, **more)); return out
    for i, m in enumerate(model):
        v = op('Conv', [v, const('W%d' % i, (m.out, m.into, 3, 3), m.kernel), const('B%d' % i, (m.out,), m.bias)], 'C%d' % i, pads=[1] * 4, kernel_shape=[3, 3])
        if m.slope is not None: v = op('PRelu', [v, const('S%d' % i, (m.out, 1, 1), m.slope)], 'P%d' % i)
    up = op('DepthToSpace', [v], 'shuffle', blocksize=4, mode='CRD')
    skip = op('Resize', ['rgb', '', const('scale', (4,), struct.pack('<4f', 1, 1, 4, 4))], 'skip', mode='nearest', coordinate_transformation_mode='asymmetric', nearest_mode='floor')
    full = op('Add', [up, skip], 'sum')
    # ncnn's cubic at half size: samples at 2i + 0.5, A = -0.75. The outermost pixels are wrong, and always cut off
    f = (-3, 19, 19, -3); half = struct.pack('<48f', *[a * b / 1024 for _ in range(3) for a in f for b in f])
    op('Conv', [full, const('cubic', (3, 1, 4, 4), half)], 'result', group=3, kernel_shape=[4, 4], pads=[1] * 4, strides=[2, 2])
    g = b''.join(put(1, n) for n in nodes) + put(2, d.MODEL + '-x2') + b''.join(put(5, t) for t in tensors) + put(11, picture('rgb', h, w)) + put(12, picture('result', h * 2, w * 2))
    return num(1, 8) + put(7, g) + put(8, put(1, '') + num(2, 13))      # IR version 8, operators version 13

# ---- the pictures --------------------------------------------------------------------------------------------------------------------------
PAD, LIMIT, HALO = 10, 384, 20      # reflected pixels at the edge of a picture; largest side of a tile; what a tile sees over a cut
def windows(n):
    """cut a side of n pixels -> [(first pixel in the padded side, the end; first pixel of the result, the end; first pixel in the tile's result, the end)]"""
    width = min(n, LIMIT - 2 * PAD); count = 1 + math.ceil((n - width) / (LIMIT - 2 * HALO)); starts = [i * (n - width) // max(1, count - 1) for i in range(count)]
    cuts = [0] + [(a + b + width) // 2 for a, b in zip(starts, starts[1:])] + [n]
    return [(s, s + width + 2 * PAD, a * 2, b * 2, 2 * (a - s + PAD), 2 * (b - s + PAD)) for s, a, b in zip(starts, cuts, cuts[1:])]

np = ort = None                     # they are not there on most computers: see load()
def load(packages):
    global np, ort
    sys.path.insert(0, packages)
    import numpy, onnxruntime
    if (numpy.__version__, onnxruntime.__version__) != (NUMPY, ORT): raise RuntimeError('unexpected packages: numpy %s, onnxruntime %s' % (numpy.__version__, onnxruntime.__version__))
    np, ort = numpy, onnxruntime

def quantize(x): return np.clip(x + .5, 0, 255).astype(np.uint8)
def alpha2(a):
    """transparency twice as large: bicubic, half-pixel centres, the edge repeated"""
    if a.min() == a.max(): return np.full((a.shape[0] * 2, a.shape[1] * 2), a[0, 0], np.uint8)
    a = a.astype(np.float32)
    for axis in (1, 0):
        t = np.arange(a.shape[axis] * 2, dtype=np.float32) * .5 - .25; u = np.floor(t).astype(int); v = 0
        for j in (-1, 0, 1, 2):
            r = np.abs(t - u - j); k = np.where(r < 1, 1.25 * r ** 3 - 2.25 * r ** 2 + 1, -.75 * r ** 3 + 3.75 * r ** 2 - 6 * r + 3).astype(np.float32)
            v = v + a.take(u + j, axis=axis, mode='clip') * (k if axis else k[:, None])
        a = v
    return quantize(a)

DML = 'DmlExecutionProvider'
class Engine:
    """card: a Card, or None for the processor (a test only). One session for each size of tile"""
    def __init__(self, model, card): self.model, self.card = model, card; self.session = functools.lru_cache(maxsize=10)(self.start)
    def start(self, h, w):
        """-> a function: tile (1, 3, h, w) -> (1, 3, 2h, 2w)"""
        o = ort.SessionOptions(); o.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL; o.log_severity_level = 3
        if self.card:
            if self.card not in adapters(): raise RuntimeError('the graphics card changed')
            if DML not in ort.get_available_providers(): raise RuntimeError('this onnxruntime has no DirectML')
            o.enable_mem_pattern = False; o.intra_op_num_threads = 1; o.add_session_config_entry('session.disable_cpu_ep_fallback', '1')     # all on the card, or an error
            way = [(DML, {'device_id': str(self.card.index)})]
        else: way = ['CPUExecutionProvider']
        s = ort.InferenceSession(graph(self.model, h, w), o, providers=way, enable_fallback=False); s.disable_fallback()
        if s.get_providers()[:1] != [DML if self.card else way[0]]: raise RuntimeError('unexpected providers: %s' % s.get_providers())
        return lambda x: s.run(['result'], {'rgb': x})[0]
    def upscale(self, px):
        """(h, w, 3 or 4) bytes -> (2h, 2w, 4) bytes"""
        h, w, c = px.shape; rgb = np.pad(px[:, :, :3], ((PAD, PAD), (PAD, PAD), (0, 0)), mode='reflect'); out = np.empty((h * 2, w * 2, 4), np.uint8); done = 0
        for y0, y1, Y0, Y1, v0, v1 in windows(h):
            for x0, x1, X0, X1, u0, u1 in windows(w):
                x = np.ascontiguousarray(rgb[y0:y1, x0:x1].transpose(2, 0, 1)[None], np.float32) / 255; y = self.session(*x.shape[2:])(x)
                if y.shape != (1, 3, x.shape[2] * 2, x.shape[3] * 2) or not np.isfinite(y).all(): raise ValueError('the card returned a picture that is not one')
                out[Y0:Y1, X0:X1, :3] = quantize(y[0, :, v0:v1, u0:u1].transpose(1, 2, 0) * 255)
        out[:, :, 3] = alpha2(px[:, :, 3]) if c == 4 else 255
        return out

def convert(engine, src, dst):
    """the folder of pictures, in one go; the first fault ends it"""
    for name in sorted(n for n in os.listdir(src) if n.lower().endswith('.png')):
        w, h, c, b = d.read_png(os.path.join(src, name)); out = engine.upscale(np.frombuffer(b, np.uint8).reshape(h, w, c)); d.png(os.path.join(dst, name), w * 2, h * 2, out.tobytes())

def software(cards):
    """for a test only: the adapter without a card. ONNX Runtime 1.24.4 refuses it by its sources, see .github/workflows/directml.yml"""
    return next((c for c in cards if (c.vendor, c.device) == (MICROSOFT, BASIC)), None)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--cards', action='store_true'); p.add_argument('--install', metavar='FOLDER'); p.add_argument('--run', metavar='PACKAGES'); p.add_argument('--models'); p.add_argument('--adapter')
    p.add_argument('src', nargs='?'); p.add_argument('dst', nargs='?'); a = p.parse_args()
    try:
        if a.cards:
            for c in adapters(): print('%d  %04x:%04x  %s' % (c.index, c.vendor, c.device, c.name))
        elif a.install: print(install(a.install, d.Report(False)))
        elif a.run and a.models and a.adapter and a.src and a.dst:
            index, luid = a.adapter.split(':'); card = next((c for c in adapters() if (c.index, c.luid, c.vendor) == (int(index), int(luid, 16), NVIDIA)), None)
            if not card: raise RuntimeError('the graphics card changed')
            load(a.run); convert(Engine(model(a.models), card), a.src, a.dst)
        else: p.error('--cards, --install, or --run with its folders')
    except Exception as e:           # one line for the player, whatever it is: pass 1 is kept
        text = ' '.join(str(e).split()); lost = re.search(r'887A00(05|06|07|20)', text, re.I)
        sys.exit('DirectML: ' + ('the graphics card stopped (%s)' % lost[0] if lost else (text or type(e).__name__)[:170]))
if __name__ == '__main__': main()
