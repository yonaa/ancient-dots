"""Ocean floor dots: born where the plates part, carried by their plate, gone at a trench or under a continent (Merdith et al. 2021).
Writes app/flow.json. A dot is one or more segments: plate, place in that plate's present-day frame, first and last 5 My step,
and whether it is born (bit 14) or ends (bit 15) there; a segment without those bits joins its neighbour.
Usage: uv run --no-project --with pygplates --with numpy --with scipy python3 build/flow.py
"""
import base64, glob, json, os
import numpy as np, pygplates as pg
from scipy.spatial import cKDTree
SP = 2.0   # degrees between dots
M = 'data/merdith'; rot = pg.RotationModel(glob.glob(M + '/rot/*/*.rot')); topo = [f for g in glob.glob(M + '/topo/*/*.gpml') for f in pg.FeatureCollection(g)]
d = json.load(open('app/dots.json')); b = lambda s, t: np.frombuffer(base64.b64decode(s), t); ch = lambda g: 2 * np.sin(np.radians(g) / 2)
p0 = np.radians(b(d['p0'], '<i2').reshape(-1, 2) / 100); C = np.stack([np.cos(p0[:, 1]) * np.cos(p0[:, 0]), np.cos(p0[:, 1]) * np.sin(p0[:, 0]), np.sin(p0[:, 1])], 1)
cp, cl = b(d['plate'], '<i2'), b(d['last'], 'u1'); Q = b(d['q'], '<i2').reshape(101, -1, 4) / 32767
def mats(q):
    w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
def quat(t, pid):
    r = rot.get_rotation(t, int(pid))
    if r.represents_identity_rotation(): return np.array([1., 0, 0, 0])
    la, lo, w = np.radians(r.get_lat_lon_euler_pole_and_angle_degrees()); return np.array([np.cos(w / 2), *(np.sin(w / 2) * np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]))])
R = {}
def rm(n, pid):
    if (n, pid) not in R: R[n, pid] = mats(quat(n * 5, pid)[None])[0]
    return R[n, pid]
N = int(4 * np.pi / np.radians(SP) ** 2); i = np.arange(N); z = 1 - 2 * (i + .5) / N; r = np.sqrt(1 - z * z); a = i * np.pi * (3 - np.sqrt(5)); G = np.stack([r * np.cos(a), r * np.sin(a), z], 1)
seg, live, bad, step = [], [], 0, []   # seg: [plate, place, first, last, born, ends]
for n in range(100, -1, -1):
    part = pg.PlatePartitioner(topo, rot, reconstruction_time=n * 5)
    def plate(v):
        s = part.partition_point(pg.PointOnSphere(*(v / np.linalg.norm(v)))); return s.get_feature().get_reconstruction_plate_id() if s else None
    k = cl >= n; land = cKDTree(np.einsum('nij,nj->ni', mats(Q[n])[cp[k]], C[k])); pos, keep = np.zeros((0, 3)), []
    if live:
        E = np.array([rm(n, seg[j][0]) @ seg[j][1] for j in live]); dry = land.query(E)[0] > ch(1.2); taken = np.zeros(len(E), bool); tree = cKDTree(E)
        for a_, b_ in sorted(tree.query_pairs(ch(SP * .4))):   # two dots on one spot: a plate slid under, the younger stays
            if not taken[a_]: taken[b_] = True
        for x, (j, v) in enumerate(zip(live, E)):
            p = plate(v)
            if not dry[x] or taken[x] or p is None: seg[j][5] = 1; continue
            if p != seg[j][0]:
                old = seg[j]; back = rm(n + 1, p) @ rm(n, p).T @ v; moved = np.degrees(np.arccos(np.clip(back @ (rm(n + 1, old[0]) @ old[1]), -1, 1)))
                if moved > 1.0: old[5] = 1; continue   # now on a plate that moves differently: it went down the trench
                old[3] = n; seg.append([p, rm(n, p).T @ v, n, n, 0, 0]); j = len(seg) - 1
            seg[j][3] = n; keep.append(j); pos = None
        pos = E[[x for x, j in enumerate(live) if seg[j][5] == 0]] if keep else np.zeros((0, 3))
        step.append(len(keep) / len(live))
    free = G[land.query(G)[0] > ch(1.2)]
    if len(pos): free = free[cKDTree(pos).query(free)[0] > ch(SP * .8)]
    for v in free:
        p = plate(v)
        if p is None: bad += 1; continue
        seg.append([p, rm(n, p).T @ v, n, n, 1 if n < 100 else 0, 0]); keep.append(len(seg) - 1)
    live = keep
    if n % 20 == 0: print(n * 5, 'live', len(live), 'new', len(free), flush=True)
ids = sorted({s[0] for s in seg}); A = np.array([s[1] for s in seg]); life = np.array([s[2] - s[3] + 1 for s in seg])
pl = np.array([ids.index(s[0]) | s[4] << 14 | s[5] << 15 for s in seg], '<u2'); lo, la = np.degrees(np.arctan2(A[:, 1], A[:, 0])), np.degrees(np.arcsin(np.clip(A[:, 2], -1, 1)))
e = lambda x: base64.b64encode(x.tobytes()).decode()
json.dump({'np': len(ids), 'q': e(np.rint(np.array([[quat(n * 5, p) for p in ids] for n in range(101)]) * 32767).astype('<i2')), 'pl': e(pl), 'x': e(np.rint(np.stack([lo, la], 1) * 100).astype('<i2')), 's': e(np.array([s[2] for s in seg], 'u1')), 'e': e(np.array([s[3] for s in seg], 'u1'))}, open('app/flow.json', 'w'), separators=(',', ':'))
print('segments', len(seg), 'plates', len(ids), 'no plate', bad, 'carried on per step %.2f' % np.mean(step), 'mean segment', life.mean() * 5, 'My', os.path.getsize('app/flow.json') // 1024, 'KB')
