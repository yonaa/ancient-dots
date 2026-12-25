"""Pack the Merdith 2021 results for the app, and carry PALEOMAP terrain over to Merdith's continents.
Land dot i sits at A(t) p0 in PALEOMAP and at B(t) p0 in Merdith, so terrain near it moves by B A^-1.
Each target cell borrows the move of its nearest land dot (within REACH); farther away there is no terrain.
Writes app/dots.json (rotations per plate, shelf sea, flooded dots), app/heights.webp, app/bounds.json.
Run build/merdith.py dots and bounds first. Then build/plates.py.
Usage: uv run --no-project --with pygplates --with numpy --with scipy --with pillow python3 build/pack_merdith.py
"""
import base64, glob, json, os, re
import numpy as np, pygplates as pg
from PIL import Image
from scipy.spatial import cKDTree

REACH = 6   # degrees
AGES = list(range(0, 501, 5))
b64 = lambda a: base64.b64encode(a.tobytes()).decode()
src = json.load(open('data/dots.json')); z = np.load('data/merdith/dots.npz')
p0 = np.array(src['pos']['0'], float); N = len(p0)
R8 = ['nam', 'sam', 'eur', 'afr', 'ara', 'ind', 'aus', 'ant']
xyz = lambda lo, la: np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], -1)
X0 = xyz(p0[:, 0], p0[:, 1])
rotB = pg.RotationModel(glob.glob('data/merdith/rot/*/*.rot')); rotA = pg.RotationModel(glob.glob('data/paleomap/rot/*/*.rot'))
pidB, pidA = z['pid'], np.array(json.load(open('data/paleomap/pid.json')))
last = np.minimum(100, z['begin'] // 5).astype(np.uint8)
plates = sorted(set(pidB.tolist())); ib = np.searchsorted(plates, pidB)
plA = sorted(set(pidA.tolist())); ia = np.searchsorted(plA, pidA)

def quat(rot, t, pid):
    r = rot.get_rotation(t, int(pid))
    if r.represents_identity_rotation(): return [1, 0, 0, 0]
    la, lo, w = r.get_lat_lon_euler_pole_and_angle_degrees()
    return [np.cos(np.radians(w) / 2), *(xyz(lo, la) * np.sin(np.radians(w) / 2))]
def mats(q):
    q = np.asarray(q, float); q /= np.linalg.norm(q, axis=1, keepdims=True); w, x, y, zz = q.T
    return np.stack([1 - 2 * (y * y + zz * zz), 2 * (x * y - w * zz), 2 * (x * zz + w * y), 2 * (x * y + w * zz), 1 - 2 * (x * x + zz * zz), 2 * (y * zz - w * x), 2 * (x * zz - w * y), 2 * (y * zz + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
def dem(t):   # [row 90..-90][lon -180..179], metres
    g = np.zeros((181, 360))
    for line in open(maps[t]):
        if line[0] in '-0123456789':
            lo, la, e = map(float, line.split(','))
            if lo < 180: g[round(90 - la), round(lo + 180)] = e
    g[0], g[180] = g[1].mean(), g[179].mean()   # the pole rows hold junk values
    return g
def look(g, v):
    lo, la = np.degrees(np.arctan2(v[:, 1], v[:, 0])), np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1)))
    return g[np.rint(90 - la).astype(int), np.rint(lo + 180).astype(int) % 360]
bits = lambda f: base64.b64encode(np.packbits(f, bitorder='little').tobytes()).decode()

maps = {int(re.search(r'_(\d+)Ma\.csv$', f).group(1)): f for f in glob.glob('data/dem/*.csv')}
M = 30000; i = np.arange(M); zf = 1 - 2 * (i + .5) / M; r = np.sqrt(1 - zf * zf); a = i * np.pi * (3 - np.sqrt(5))
fib = np.stack([r * np.cos(a), r * np.sin(a), zf], 1)   # same grid as the app
la, lo = np.meshgrid(90 - np.arange(181), np.arange(360) - 180, indexing='ij'); cells = xyz(lo.ravel().astype(float), la.ravel().astype(float))
Q, sea, wet = [], [], []; atlas = Image.new('L', (3600, 181 * 11)); cut = 2 * np.sin(np.radians(REACH) / 2)
dry0 = look(dem(0), X0) > -1   # coast cells that read as sea today are never flooded
for k, t in enumerate(AGES):
    q = np.array([quat(rotB, t, p) for p in plates]); Q.append(q); B = mats(q)[ib]; A = mats([quat(rotA, t, p) for p in plA])[ia]
    pB, pA = np.einsum('nij,nj->ni', B, X0), np.einsum('nij,nj->ni', A, X0); g = dem(t)
    use = np.flatnonzero((last >= k) & (pidA != 0) & (pidB != 0)); tree = cKDTree(pB[use]); back = A[use] @ B[use].transpose(0, 2, 1)
    def carry(v, far):
        d, j = tree.query(v); return np.where(d < cut, look(g, np.einsum('nij,nj->ni', back[np.minimum(j, len(use) - 1)], v)), far)
    s = carry(fib, -5000); sea.append(bits((s >= -200) & (s <= 0)))
    w = dry0 & (last >= k) & (look(g, pA) <= -1); wet.append(bits(w))
    h = np.clip(np.rint(carry(cells, 0) / 50), 0, 255).astype(np.uint8); atlas.paste(Image.frombytes('L', (360, 181), h.tobytes()), (k % 10 * 360, k // 10 * 181))
    if k % 10 == 0:
        chk = z['pos'][t // 10]; ok = ~np.isnan(chk[:, 0]); err = np.degrees(np.arccos(np.clip((xyz(chk[ok, 0], chk[ok, 1]) * pB[ok]).sum(1), -1, 1))).max()
        print(t, 'dots', len(use), 'max error vs model %.4f deg' % err, 'flooded', int(w.sum()), 'shelf', int(((s >= -200) & (s <= 0)).sum()), 'high cells', int((h > 40).sum()), 'source', int((g > 2000).sum()))
json.dump({'ages': AGES, 'reg': ''.join(str(R8.index(x)) for x in src['reg']), 'p0': b64(np.rint(p0 * 100).astype('<i2')), 'np': len(plates), 'plate': b64(ib.astype('<i2')), 'last': b64(last),
           'q': b64(np.rint(np.array(Q) * 32767).astype('<i2')), 'sea': sea, 'wet': wet, 'seaN': M}, open('app/dots.json', 'w'), separators=(',', ':'))
atlas.save('app/heights.webp', lossless=True, quality=100, method=6)
b = json.load(open('data/merdith/bounds.json')); n, flat = [], []
for t in AGES:
    pts = sorted(b[str(t)], key=lambda p: p[2]); n.append([sum(p[2] == c for p in pts) for c in range(4)]); flat += [v for p in pts for v in (round(p[0] * 10), round(p[1] * 10))]
json.dump({'n': n, 'p': b64(np.array(flat, '<i2'))}, open('app/bounds.json', 'w'), separators=(',', ':'))
for f in ('dots.json', 'heights.webp', 'bounds.json'): print(f, os.path.getsize('app/' + f) // 1024, 'KB')
