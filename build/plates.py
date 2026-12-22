"""Build app/plates.json: today's plate boundaries + PALEOMAP crust block per land dot.
  b:    flat ints [lon*10, lat*10, type index, speed mm/yr, ...], one dot per ~60 km along
        Bird 2003 PB2002 boundary steps (peterbird.name, PB2002_steps.dat.txt)
  types: Bird class codes, in the order of the type index
  pid:  PALEOMAP plate id per land dot (index as app/dots.json), from the GPlates web service
        reconstruct/assign_points_plate_ids at the dot's present position (0 = none)
  col:  colour index per dot (base36 char), greedy colouring so touching blocks differ
  seam: base64 bitmask, dot has a neighbour (< SEAM_KM today) on another block, thinned to one per THIN_KM
Downloads are cached in data/plates/ (gitignored).
Usage: python3 -I plates.py <project_dir>
"""
import base64, json, math, os, re, sys, urllib.request

P = sys.argv[1]
C = f'{P}/data/plates'
os.makedirs(C, exist_ok=True)
TYPES = ['OSR', 'CRB', 'OTF', 'CTF', 'SUB', 'OCB', 'CCB']
SEAM_KM = 140   # land dot grid spacing is ~115 km (40k Fibonacci sphere)
THIN_KM = 170   # kept seam dots are at least this far apart, so seams read as lines


def get(url, name):
    f = f'{C}/{name}'
    if not os.path.exists(f):
        req = urllib.request.Request(url, headers={'User-Agent': 'ancient-dots-build'})
        open(f, 'wb').write(urllib.request.urlopen(req, timeout=120).read())
    return open(f, encoding='utf-8').read()


# 1. boundaries
b, n_steps = [], 0
for line in get('http://peterbird.name/oldFTP/PB2002/PB2002_steps.dat.txt', 'PB2002_steps.dat.txt').splitlines():
    t = line.split()
    m = re.search(r'\b(' + '|'.join(TYPES) + r')\b', line)
    if len(t) < 9 or not m:
        continue
    n_steps += 1
    lo1, la1, lo2, la2, km, v = map(float, (t[2], t[3], t[4], t[5], t[6], t[8]))
    if lo2 - lo1 > 180: lo2 -= 360
    if lo1 - lo2 > 180: lo2 += 360
    k = max(1, round(km / 60))
    for s in range(k):
        w = (s + .5) / k
        lo = (lo1 + (lo2 - lo1) * w + 180) % 360 - 180
        b += [round(lo * 10), round((la1 + (la2 - la1) * w) * 10), TYPES.index(m.group(1)), round(abs(v))]
assert n_steps == 5819, n_steps

# 2. crust blocks
dots = json.load(open(f'{P}/app/dots.json'))
p0 = dots['pos'][0]
N = len(dots['reg'])
ll = [(p0[2 * i] / 10, p0[2 * i + 1] / 10) for i in range(N)]
pid = []
for s in range(0, N, 250):
    q = ','.join(f'{lo},{la}' for lo, la in ll[s:s + 250])
    r = json.loads(get(f'https://gws.gplates.org/reconstruct/assign_points_plate_ids?points={q}&model=PALEOMAP', f'pid_{s}.json'))
    pid += [x or 0 for x in r]
assert len(pid) == N

xyz = [(math.cos(math.radians(la)) * math.cos(math.radians(lo)), math.cos(math.radians(la)) * math.sin(math.radians(lo)), math.sin(math.radians(la))) for lo, la in ll]
cmin = math.cos(SEAM_KM / 6371)
seam, adj = [0] * N, {}
for i in range(N):   # ponytail: O(N^2) scan (~66M pairs, under a minute); bucket by lat band if N grows
    xi, yi, zi = xyz[i]
    for j in range(i + 1, N):
        if pid[i] != pid[j]:
            xj, yj, zj = xyz[j]
            if xi * xj + yi * yj + zi * zj > cmin:
                seam[i] = seam[j] = 1
                adj.setdefault(pid[i], set()).add(pid[j]); adj.setdefault(pid[j], set()).add(pid[i])
n_raw, tmin, kept = sum(seam), math.cos(THIN_KM / 6371), []
for i in range(N):   # greedy thinning: drop a seam dot if a kept one is closer than THIN_KM
    if seam[i]:
        xi, yi, zi = xyz[i]
        if any(xi * xyz[k][0] + yi * xyz[k][1] + zi * xyz[k][2] > tmin for k in kept):
            seam[i] = 0
        else:
            kept.append(i)
colour, NC = {}, 8   # NC = app palette size
for p in sorted(set(pid), key=lambda p: -len(adj.get(p, ()))):
    used = {colour.get(q) for q in adj.get(p, ())}
    free = [c for c in range(NC) if c not in used] or [0]
    colour[p] = min(free, key=lambda c: list(colour.values()).count(c))   # least-used free colour: spreads the palette
bad = [(p, q) for p in adj for q in adj[p] if colour[p] == colour[q]]
assert not bad, bad

bits = bytearray((N + 7) // 8)
for i, v in enumerate(seam):
    if v: bits[i >> 3] |= 1 << (i & 7)
out = {'types': TYPES, 'b': b, 'pid': pid, 'col': ''.join('0123456789ab'[colour[p]] for p in pid), 'seam': base64.b64encode(bytes(bits)).decode()}
json.dump(out, open(f'{P}/app/plates.json', 'w'), separators=(',', ':'))
print(f'boundary steps {n_steps}, boundary dots {len(b) // 4}, per type', {t: b[2::4].count(i) for i, t in enumerate(TYPES)})
print(f'land dots {N}, blocks {len(set(pid))}, no block {pid.count(0)}, seam dots {sum(seam)} (of {n_raw}), colours {NC}')
print('size', os.path.getsize(f'{P}/app/plates.json'))
