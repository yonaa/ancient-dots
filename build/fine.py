"""Fine land dots for the test: same plate model, many more dots. Writes app/fine.bin.
Layout: land bits of the Fibonacci grid (M/8 bytes), then per land dot: plate u16, nearest coarse dot u16, last age u8, region u8,
then shelf bits (sea dots within 8 degrees of land, M/8 bytes) and per shelf dot the nearest coarse dot u16: it rides that dot's plate.
Usage: uv run --no-project --with pygplates --with numpy --with scipy --with pillow python3 build/fine.py
"""
import base64, glob, json, os, re
import numpy as np, pygplates as pg
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
M = 300000
d = json.load(open('app/dots.json')); b = lambda s, t: np.frombuffer(base64.b64decode(s), t)
i = np.arange(M); z = 1 - 2 * (i + .5) / M; r = np.sqrt(1 - z * z); a = i * np.pi * (3 - np.sqrt(5)); X = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
lo, la = np.degrees(np.arctan2(X[:, 1], X[:, 0])), np.degrees(np.arcsin(z))
K = 20; im = Image.new('1', (360 * K, 180 * K)); dr = ImageDraw.Draw(im)   # coast mask, 1/20 degree
for f in json.load(open('data/coast0.json'))['features']:
    g = f['geometry']
    for q in ([g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']]):
        dr.polygon([((x + 180) * K, (90 - y) * K) for x, y in q], fill=1)
mask = np.array(im); land = mask[np.clip(((90 - la) * K).astype(int), 0, 180 * K - 1), np.clip(((lo + 180) * K).astype(int), 0, 360 * K - 1)]
rot = pg.RotationModel(glob.glob('data/merdith/rot/*/*.rot')); parts = pg.PlatePartitioner(glob.glob('data/merdith/stat/*/*.gpml'), rot)
src = open('build/pack_merdith.py').read(); assert "plates = sorted(set(pidB.tolist()))" in src
zc = np.load('data/merdith/dots.npz'); plates = {p: k for k, p in enumerate(sorted(set(zc['pid'].tolist())))}; assert len(plates) == d['np']
p0 = b(d['p0'], '<i2').reshape(-1, 2) / 100; c = np.radians(p0); C = np.stack([np.cos(c[:, 1]) * np.cos(c[:, 0]), np.cos(c[:, 1]) * np.sin(c[:, 0]), np.sin(c[:, 1])], 1)
dist, near = cKDTree(C).query(X); shelf = ~land & (dist < 2 * np.sin(np.radians(8) / 2)); H = np.flatnonzero(shelf); cp, cl = b(d['plate'], '<i2'), b(d['last'], 'u1'); L = np.flatnonzero(land); pl, last, miss = [], [], 0
for k in L:
    s = parts.partition_point(pg.PointOnSphere(float(la[k]), float(lo[k]))); p = s.get_feature().get_reconstruction_plate_id() if s else 0
    if p in plates and s: pl.append(plates[p]); last.append(int(min(100, s.get_feature().get_valid_time()[0] // 5)))
    else: miss += 1; pl.append(cp[near[k]]); last.append(cl[near[k]])   # plate without a coarse dot: ride with the nearest one
reg = np.frombuffer(d['reg'].encode(), 'u1') - 48
out = np.packbits(land, bitorder='little').tobytes() + np.array(pl, '<u2').tobytes() + near[L].astype('<u2').tobytes() + np.array(last, 'u1').tobytes() + reg[near[L]].tobytes()
out += np.packbits(shelf, bitorder='little').tobytes() + b'\0' * (len(out) % 2) + near[H].astype('<u2').tobytes()
open('app/fine.bin', 'wb').write(out); print(len(H), 'shelf dots', len(L), 'land dots', miss, 'borrowed', len(out) // 1024, 'KB')
