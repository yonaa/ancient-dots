"""Test set: ~5k land dots today, traced back through 10 ages with the PALEOMAP plate model (GPlates web service).
Usage: python3 -I make_dots.py <data_dir>   -> writes <data_dir>/dots.json
"""
import json, math, sys, time, urllib.request

D = sys.argv[1]
N = 40000  # sphere dots; ~29% fall on land
AGES = [0, 10, 20, 30, 40, 50, 66, 80, 100, 120, 150, 170, 195, 220, 250, 275, 300, 340, 370, 400, 450, 500]

polys = []
for f in json.load(open(f'{D}/coast0.json'))['features']:
    g = f['geometry']
    rings = [g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']]
    for r in rings:
        xs, ys = [p[0] for p in r], [p[1] for p in r]
        polys.append((min(xs), max(xs), min(ys), max(ys), r))

def inside(x, y, r):
    c, j = False, len(r) - 1
    for i in range(len(r)):
        xi, yi, xj, yj = r[i][0], r[i][1], r[j][0], r[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c

def land(x, y):
    return any(a <= x <= b and c <= y <= d and inside(x, y, r) for a, b, c, d, r in polys)

# even spread: Fibonacci sphere
pts = []
g = math.pi * (3 - math.sqrt(5))
for i in range(N):
    z = 1 - 2 * (i + .5) / N
    lat, lon = math.degrees(math.asin(z)), (math.degrees(i * g) + 180) % 360 - 180
    if land(lon, lat):
        pts.append((round(lon, 2), round(lat, 2)))
print('land dots', len(pts))

# rough modern region per dot, for colour (test only)
def region(x, y):
    if y < -60: return 'ant'
    if 66 <= x <= 92 and 5 <= y <= 30: return 'ind'
    if 110 <= x <= 155 and -45 <= y <= -10: return 'aus'
    if -20 <= x <= 52 and -36 <= y <= 37 and not (x > 34 and y > 12): return 'afr'
    if 34 <= x <= 60 and 12 <= y <= 32: return 'ara'
    if -82 <= x <= -34 and -56 <= y <= 13: return 'sam'
    if x < -30 and y > 7: return 'nam'
    return 'eur'

import os
old = json.load(open(f'{D}/dots.json')) if os.path.exists(f'{D}/dots.json') else {'pos': {}}
out = {'ages': AGES, 'reg': [region(*p) for p in pts], 'pos': {}}
out['pos'].update({int(k): v for k, v in old['pos'].items() if len(v) == len(pts)})  # keep cached ages if run dies
B = 250
for t in AGES:
    if str(t) in old['pos'] and len(old['pos'][str(t)]) == len(pts):
        out['pos'][t] = old['pos'][str(t)]; continue
    res = []
    for k in range(0, len(pts), B):
        q = ','.join(f'{x},{y}' for x, y in pts[k:k + B])
        u = f'https://gws.gplates.org/reconstruct/reconstruct_points/?points={q}&time={t}&model=PALEOMAP&return_null_points'
        for tr in range(4):
            try:
                c = json.loads(urllib.request.urlopen(u, timeout=60).read())['coordinates']
                break
            except Exception as e:
                print('retry', t, k, e); time.sleep(2 + tr * 3)
        else:
            raise SystemExit(f'failed at age {t}')
        res += [None if p is None else [round(p[0], 2), round(p[1], 2)] for p in c]
        time.sleep(.3)  # polite to the public service
    assert len(res) == len(pts)
    out['pos'][t] = res
    print(t, 'Mya done,', sum(p is None for p in res), 'without position')
    json.dump(out, open(f'{D}/dots.json', 'w'), separators=(',', ':'))  # save after each age
