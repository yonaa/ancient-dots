"""Land dots and plate boundaries from the Merdith et al. 2021 plate model (CC BY 4.0, paleomagnetic frame).
Reads data/merdith (zips from repo.gplates.org/webdav/pmm/merdith2021) and data/dots.json (today's dots, PALEOMAP).
Writes data/merdith/dots.npz: pos[age][dot] lon/lat every 10 My, and data/merdith/bounds.json: boundary points every 5 My.
Usage: uv run --no-project --with pygplates --with numpy python3 build/merdith.py dots|bounds <project_dir>
"""
import collections, glob, json, math, sys
import numpy as np, pygplates as pg

MODE, P = sys.argv[1:3]
M = f'{P}/data/merdith'
rot = pg.RotationModel(glob.glob(f'{M}/rot/*/*.rot'))
AGES, BAGES, STEP = range(0, 501, 10), range(0, 501, 5), 1.1   # degrees between boundary points
TYPES = ['ridge', 'transform', 'sub']

if MODE == 'dots':
    pts = json.load(open(f'{P}/data/dots.json'))['pos']['0']
    fs = [pg.Feature() for _ in pts]
    for i, (f, (x, y)) in enumerate(zip(fs, pts)):
        f.set_geometry(pg.PointOnSphere(y, x)); f.set_name(str(i))
    parts = pg.PlatePartitioner(glob.glob(f'{M}/stat/*/*.gpml'), rot)
    N = len(pts); pid = np.zeros(N, int); begin = np.zeros(N)
    pos = np.full((len(AGES), N, 2), np.nan)
    for i, f in enumerate(fs):
        s = parts.partition_point(f.get_geometry())
        if s:
            pid[i] = s.get_feature().get_reconstruction_plate_id(); begin[i] = min(9999, s.get_feature().get_valid_time()[0])
    for k, t in enumerate(AGES):
        R = {p: rot.get_rotation(t, int(p)) for p in set(pid) if p}
        for i, f in enumerate(fs):
            if pid[i] and begin[i] >= t:
                pos[k, i] = (R[pid[i]] * f.get_geometry()).to_lat_lon()[::-1]
        if t % 50 == 0: print(t, 'without position', int(np.isnan(pos[k, :, 0]).sum()))
    np.savez_compressed(f'{M}/dots.npz', ages=list(AGES), pos=pos, pid=pid, begin=begin)
    for name, x, y in [('London', -.1, 51.5), ('Mumbai', 72.9, 19.1)]:
        s = parts.partition_point(pg.PointOnSphere(y, x)); q = rot.get_rotation(300, s.get_feature().get_reconstruction_plate_id()) * pg.PointOnSphere(y, x)
        print(name, 300, [round(v, 4) for v in q.to_lat_lon()[::-1]])
else:
    topo = [f for f in sum((list(pg.FeatureCollection(g)) for g in glob.glob(f'{M}/topo/*/*.gpml')), [])]
    out, seen = {}, collections.Counter()
    for t in BAGES:
        res, sh = [], []
        pg.resolve_topologies(topo, rot, res, t, sh)
        pts = []
        for s in sh:
            n = s.get_feature().get_feature_type().get_name()
            if n in ('MidOceanRidge', 'ContinentalRift'): k = 0
            elif n in ('Transform', 'FractureZone'): k = 1
            elif n in ('SubductionZone', 'OrogenicBelt'): k = 2
            else: k = 3   # not classified in the model
            for sub in s.get_shared_sub_segments():
                g = sub.get_resolved_geometry(); seen[n, k] += g.get_arc_length()
                pts += [(round(q.to_lat_lon()[1], 1), round(q.to_lat_lon()[0], 1), k) for q in g.to_uniform_points(math.radians(STEP))] if hasattr(g, 'to_uniform_points') else [(round(q.to_lat_lon()[1], 1), round(q.to_lat_lon()[0], 1), k) for q in g.to_tessellated(math.radians(STEP)).get_points()]
        out[t] = sorted(set(pts))
        if t % 50 == 0: print(t, 'plates', len(res), 'points', len(out[t]), dict(collections.Counter(p[2] for p in out[t])))
    json.dump(out, open(f'{M}/bounds.json', 'w'), separators=(',', ':'))
    print({f'{a} ({k})': round(v) for (a, k), v in seen.most_common(12)})
