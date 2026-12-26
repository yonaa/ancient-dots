"""Plate boundary dots that keep their identity through time (Merdith et al. 2021). Writes app/tracks.json.
Going forward from 500 Mya in 5 My steps, each dot moves with its boundary section, then snaps to the nearest new
boundary of the same type. No boundary within reach: the dot ends there. Gaps get new dots, crowded ones are thinned.
Usage: uv run --no-project --with pygplates --with numpy --with scipy python3 build/tracks.py
"""
import base64, glob, json, os
import numpy as np, pygplates as pg
from scipy.spatial import cKDTree
STEP, DENSE, REACH = .8, .15, 3.0   # degrees: dot spacing, line sampling, furthest snap from the expected place
M = 'data/merdith'; rot = pg.RotationModel(glob.glob(M + '/rot/*/*.rot')); topo = [f for g in glob.glob(M + '/topo/*/*.gpml') for f in pg.FeatureCollection(g)]
KIND = {'MidOceanRidge': 0, 'ContinentalRift': 0, 'Transform': 1, 'FractureZone': 1, 'SubductionZone': 2, 'OrogenicBelt': 2}
ch = lambda deg: 2 * np.sin(np.radians(deg) / 2); xyz = lambda g: np.array([p.to_xyz() for p in g.get_points()])

def load(t):
    res, sh = [], []; pg.resolve_topologies(topo, rot, res, t, sh); X, F, K, geo = [], [], [], {}
    for s in sh:
        f = s.get_feature(); i = f.get_feature_id().get_string(); k = KIND.get(f.get_feature_type().get_name(), 3); ts = s.get_topological_section()
        if isinstance(ts, pg.ReconstructedFeatureGeometry): geo[i] = xyz(ts.get_reconstructed_geometry())
        for sub in s.get_shared_sub_segments():
            g = sub.get_resolved_geometry()
            if not isinstance(g, pg.PolylineOnSphere): continue
            v = xyz(pg.PolylineOnSphere(g).to_tessellated(np.radians(DENSE))); X.append(v); F += [i] * len(v); K += [k] * len(v)
    return np.concatenate(X), np.array(F), np.array(K), geo

def motion(a, b):   # rotation that carries a section from one step to the next
    if a is None or b is None or a.shape != b.shape: return np.eye(3), False
    u, _, w = np.linalg.svd(b.T @ a); R = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ w))]) @ w
    return R, np.abs(a @ R.T - b).max() < .002

tr, live, prev, stat = [], [], None, []   # track: [kind, first step, positions]; live: (track, section)
for n in range(100, -1, -1):
    X, F, K, geo = load(n * 5); new = []; dead = 0
    if live:
        P = np.array([tr[i][2][-1] for i, _ in live]); S = np.array([s for _, s in live]); T = np.array([tr[i][0] for i, _ in live]); E = P.copy()
        for s in set(S): R, ok = motion(prev.get(s), geo.get(s)); m = S == s; E[m] = P[m] @ R.T
        best = np.full(len(P), -1)
        for s in set(S) & set(F):   # same section first
            m, c = np.flatnonzero(S == s), np.flatnonzero(F == s); d, j = cKDTree(X[c]).query(E[m]); hit = (d < ch(REACH)) & (K[c[j]] == T[m]); best[m[hit]] = c[j[hit]]
        for k in range(4):
            m, c = np.flatnonzero((best < 0) & (T == k)), np.flatnonzero(K == k)
            if len(m) and len(c): d, j = cKDTree(X[c]).query(E[m]); hit = d < ch(REACH); best[m[hit]] = c[j[hit]]
        keep = {k: np.zeros((0, 3)) for k in range(4)}
        for (i, _), b in zip(live, best):   # older tracks first
            k = tr[i][0]
            if b < 0 or (len(keep[k]) and (keep[k] @ X[b]).max() > np.cos(np.radians(STEP * .55))): dead += 1; continue
            keep[k] = np.vstack([keep[k], X[b]]); tr[i][2].append(X[b]); new.append((i, F[b]))
        stat.append((len(live) - dead) / len(live))
    else: keep = {k: np.zeros((0, 3)) for k in range(4)}
    for b in range(len(X)):   # fill the gaps
        k = K[b]
        if not len(keep[k]) or (keep[k] @ X[b]).max() < np.cos(np.radians(STEP * .95)):
            keep[k] = np.vstack([keep[k], X[b]]); new.append((len(tr), F[b])); tr.append([int(k), n, [X[b]]])
    live = sorted(new); prev = geo
    if n % 20 == 0: print(n * 5, 'dots', len(live), 'line covered %.3f' % np.mean([(keep[k] @ x).max() > np.cos(np.radians(STEP)) for x, k in zip(X, K)]))
L = np.array([len(t[2]) for t in tr]); A = np.concatenate([np.array(t[2]) for t in tr])
jump = np.concatenate([np.degrees(np.arccos(np.clip((np.array(t[2])[1:] * np.array(t[2])[:-1]).sum(1), -1, 1))) for t in tr if len(t[2]) > 1])
print('tracks', len(tr), 'followed to the next step %.2f (lowest %.2f)' % (np.mean(stat), min(stat)), 'median life', np.median(np.repeat(L, L)) * 5, 'My; move per step, degrees: median %.2f 99%% %.2f max %.2f' % (np.median(jump), np.percentile(jump, 99), jump.max()))
b64 = lambda a: base64.b64encode(a.tobytes()).decode(); lo, la = np.degrees(np.arctan2(A[:, 1], A[:, 0])), np.degrees(np.arcsin(np.clip(A[:, 2], -1, 1)))
json.dump({'k': ''.join(str(t[0]) for t in tr), 's': b64(np.array([t[1] for t in tr], 'u1')), 'l': b64(L.astype('u1')), 'p': b64(np.rint(np.stack([lo, la], 1) * 100).astype('<i2'))}, open('app/tracks.json', 'w'), separators=(',', ':'))
print(os.path.getsize('app/tracks.json') // 1024, 'KB')
