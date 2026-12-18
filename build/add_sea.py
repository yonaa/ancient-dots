"""Add shallow-sea data from PALEOMAP PaleoDEMs (Scotese & Wright 2018) to app/dots.json.
  sea[k]: base64 bitmask over a fixed 18k Fibonacci grid, set where the age's DEM is 0 to -200 m (shelf sea)
  wet[k]: base64 bitmask over land dots, set where the dot's position at that age is under water
Usage: python3 -I add_sea.py <project_dir>   (run after pack.py)
"""
import base64, csv, glob, json, math, os, re, sys

P = sys.argv[1]
out = json.load(open(f'{P}/app/dots.json'))
maps = {}
for f in glob.glob(f'{P}/data/dem/*.csv'):
    maps[int(re.search(r'_(\d+)Ma\.csv$', f).group(1))] = f

def grid(f):
    g = [[0.0] * 180 for _ in range(360)]
    for r in csv.reader(open(f)):
        if not r or r[0].startswith('#'):
            continue
        lo, la, e = float(r[0]), float(r[1]), float(r[2])
        g[min(359, int(math.floor(lo + 180)))][min(179, int(math.floor(la + 90)))] = e
    return g

def elev(g, lo, la):
    return g[min(359, int(math.floor(lo + 180)))][min(179, max(0, int(math.floor(la + 90))))]

def bits(flags):
    b = bytearray((len(flags) + 7) // 8)
    for i, v in enumerate(flags):
        if v:
            b[i >> 3] |= 1 << (i & 7)
    return base64.b64encode(bytes(b)).decode()

M = 30000
gold = math.pi * (3 - math.sqrt(5))
fib = []
for i in range(M):
    z = 1 - 2 * (i + .5) / M
    fib.append(((math.degrees(i * gold) + 180) % 360 - 180, math.degrees(math.asin(z))))

out['sea'], out['wet'] = [], []
g0, p0 = grid(maps[0]), out['pos'][0]
dry0 = [elev(g0, p0[2 * i] / 10, p0[2 * i + 1] / 10) > -1 for i in range(len(out['reg']))]  # 1 deg coast cells read as sea: never flood those
for k, t in enumerate(out['ages']):
    m = min(maps, key=lambda a: abs(a - t))
    g = grid(maps[m])
    sea = [-200 <= elev(g, lo, la) <= 0 for lo, la in fib]
    pos = out['pos'][k]
    wet = [dry0[i] and pos[2 * i] != 9999 and elev(g, pos[2 * i] / 10, pos[2 * i + 1] / 10) <= -1 for i in range(len(out['reg']))]
    out['sea'].append(bits(sea)); out['wet'].append(bits(wet))
    print(f'{t:>3} Mya (map {m}): shelf-sea grid dots {sum(sea):>5}, flooded land dots {sum(wet):>5}')
out['seaN'] = M
json.dump(out, open(f'{P}/app/dots.json', 'w'), separators=(',', ':'))
print('size', os.path.getsize(f'{P}/app/dots.json'))
