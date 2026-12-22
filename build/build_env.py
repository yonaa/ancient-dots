# Pack downloaded paleo-environment data (data/env/raw) into data/env/env.json.
# Run: python3 -I build/build_env.py   (needs data/env/scotese_gmst.json from the Scotese zip, see data/env/SOURCES.md)
import csv, json, math, os, statistics as S

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'env')
RAW = os.path.join(ROOT, 'raw')
rd = lambda n: open(os.path.join(RAW, n), encoding='utf-8-sig', errors='replace')

def rows(n):  # NOAA txt: skip '#' header, tab separated
    lines = [l.rstrip('\n') for l in rd(n) if not l.startswith('#') and l.strip()]
    h = lines[0].split('\t')
    return [dict(zip(h, l.split('\t'))) for l in lines[1:]]

def binned(pts, step=5):  # median per 'step' My bin -> [[ma, value, n]]
    b = {}
    for a, v in pts: b.setdefault(round(a / step) * step, []).append(v)
    return [[k, round(S.median(v), 1), len(v)] for k, v in sorted(b.items())]

out = {}
# Temperature: Scotese et al. 2021, area-weighted global mean of 1x1 maps (°C)
# 65 Ma map dropped: polar cells -26..-33 °C (mean 8 °C) contradict Scotese's own text (65-40 Ma = warm); app interpolates 60-70.
out['temp'] = sorted([int(k), v] for k, v in json.load(open(os.path.join(ROOT, 'scotese_gmst.json'))).items() if k != '65')

# CO2 model: GEOCARB III, RCO2 = multiple of pre-industrial (Berner & Kothavala 2001)
g, on = [], False
for l in rd('geocarb3_phanerozoic_co2.txt'):
    if l.startswith('Time(Ma)'): on = True; continue
    p = l.split()
    if on and len(p) == 2: g.append([abs(int(float(p[0]))), round(float(p[1]), 2)])
out['co2_geocarb_rco2'] = sorted(g)

# CO2 proxies 0-66 Ma: Rae et al. 2021 boron + alkenone (ppm), median per 1 My bin
pts = []
for n, col in (('rae2021-d11b-ph-co2.txt', 'xco2'), ('rae2021-co2-alkenone.txt', 'co2')):
    for r in rows(n):
        try: pts.append((float(r['age']) / 1000, float(r[col])))  # file ages are kyr
        except (KeyError, ValueError): pass
out['co2_proxy_ppm'] = binned(pts, 1)

# Sea level (m vs today): Miller 2005 backstripped 0-100 Ma; Haq curve (via Miller 2005 SI) to 245 Ma
pts = []
for r in rows('miller2005-backstrip-noaa.txt'):
    try: pts.append((float(r['age-GTS12_ma']), float(r['sealev-strip'])))
    except (KeyError, ValueError): pass
out['sea_miller_m'] = binned(pts, 1)
out['sea_haq_m'] = binned([(float(a), float(v)) for a, v in list(csv.reader(rd('haq_sealevel_curve.csv')))[1:]], 1)

# Sea level 0-540 Ma, van der Meer et al. 2022 tectono-glacio-eustatic curve (Supp. Table 1, Fig10 cols AVG/MIN/MAX), every ~5 My
vdm = []
for r in list(csv.reader(rd('vandermeer2022_mmc1_SuppTable.csv')))[3:]:
    try: ma, a, lo, hi = float(r[0]), float(r[34]), float(r[35]), float(r[36])
    except (IndexError, ValueError): continue
    if ma % 5 < .3 or 5 - ma % 5 < .3: vdm.append([round(ma), round(a), round(lo), round(hi)])
out['sea_vdm_m'] = list({p[0]: p for p in vdm}.values())

# Oxygen, % of atmosphere (today 21). No machine-readable curve published: coarse ranges hand-keyed from text.
# Mills et al. 2023 Annu Rev Earth Planet Sci 51, doi 10.1146/annurev-earth-032320-095425 (Cambrian 5-10, Devonian 15-20, Permo-Carboniferous >25);
# Berner 2009 Am J Sci (Permian max ~30, drop 30 -> 15 at Permo-Triassic boundary). [ma, low, high]
out['o2_pct_approx'] = [[540, 5, 10], [485, 5, 10], [400, 15, 20], [360, 15, 20], [300, 25, 30], [260, 25, 30], [250, 15, 15], [0, 21, 21]]

# Big five mass extinctions, estimated % of species and genera lost: Barnosky et al. 2011 Nature 471:51, Table 1, doi 10.1038/nature09678
out['big5'] = [{'ma': 443, 'name': 'End-Ordovician', 'species': 86, 'genera': 57},
               {'ma': 372, 'name': 'Late Devonian', 'species': 75, 'genera': 35},
               {'ma': 252, 'name': 'End-Permian', 'species': 96, 'genera': 56},
               {'ma': 201, 'name': 'End-Triassic', 'species': 80, 'genera': 47},
               {'ma': 66, 'name': 'End-Cretaceous', 'species': 76, 'genera': 40}]

# Marine+land animal genera per stage, PBDB (counts of known fossil genera, sampling-biased)
div = []
for r in csv.DictReader(rd('pbdb_diversity_animalia_stage.txt')):
    Ft, bL, FL, bt = (int(r[k]) for k in ('X_Ft', 'X_bL', 'X_FL', 'X_bt'))
    tot = Ft + bL + FL + bt
    if not tot or float(r['max_ma']) - float(r['min_ma']) < .05: continue  # skip tiny Holocene stages (nonsense counts)
    div.append({'name': r['interval_name'], 'max': float(r['max_ma']), 'min': float(r['min_ma']),
                'genera': tot, 'new': Ft + FL, 'lost': bL + FL,
                'newPct': round(100 * (Ft + FL) / tot), 'lostPct': round(100 * (bL + FL) / tot)})
out['genera_stage'] = sorted(div, key=lambda d: -d['max'])

out['sources'] = 'see SOURCES.md'
json.dump(out, open(os.path.join(ROOT, 'env.json'), 'w'), separators=(',', ':'))

# Self-check + preview at the app's globe ages
assert 13 < dict(out['temp'])[0] < 16, 'modern GMST should be ~14 °C'
assert len(div) > 80, 'expected ~100 stages'
def at(series, a):  # nearest point
    return min(series, key=lambda p: abs(p[0] - a))
def stage(a):
    return next((d for d in out['genera_stage'] if d['min'] <= a < d['max']), None)
def lerp(series, a):  # linear interpolation on [ma, v, ...]
    s = sorted(series); lo = max((p for p in s if p[0] <= a), default=s[0]); hi = min((p for p in s if p[0] >= a), default=s[-1])
    return lo[1] if hi[0] == lo[0] else round(lo[1] + (hi[1] - lo[1]) * (a - lo[0]) / (hi[0] - lo[0]), 1)
assert lerp(out['temp'], 65) > 15, '65 Ma must interpolate, not 8 °C'
print('Ma   °C    xCO2  ppm    sea_m  O2%  genera new% lost%  stage')
for a in [0,10,65,20,30,40,50,66,80,100,120,150,170,195,220,250,275,300,340,370,400,450,500]:
    s = stage(a + .01) or {}
    pp = at(out['co2_proxy_ppm'], a)[1] if a <= 66 else ''
    sea = lerp(out['sea_vdm_m'], a); o2 = lerp([[p[0], (p[1] + p[2]) / 2] for p in out['o2_pct_approx']], a)
    print(f"{a:<4} {lerp(out['temp'], a):<5} {at(out['co2_geocarb_rco2'], a)[1]:<5} {pp:<6} {sea:<6} {o2:<4} {s.get('genera','')!s:<6} {s.get('newPct','')!s:<4} {s.get('lostPct','')!s:<5} {s.get('name','')}")
print('bytes', os.path.getsize(os.path.join(ROOT, 'env.json')))

# App pack: only what app/index.html reads -> app/env.json (data/ is not served)
g = out['genera_stage']
app = {'temp': out['temp'], 'co2ppm': [p[:2] for p in out['co2_proxy_ppm']], 'rco2': out['co2_geocarb_rco2'],
       'sea': out['sea_vdm_m'], 'o2': sorted(out['o2_pct_approx']), 'big5': out['big5'],
       # [max, min, genera, new%, lost%, name]; edge stages have no older/younger neighbour, so their new%/lost% is an artefact -> null
       'gen': [[d['max'], d['min'], d['genera'], None if i == 0 else d['newPct'], None if i == len(g) - 1 else d['lostPct'], d['name']] for i, d in enumerate(g)]}
APP = os.path.join(ROOT, '..', '..', 'app', 'env.json')
json.dump(app, open(APP, 'w'), separators=(',', ':'))
print('app/env.json bytes', os.path.getsize(APP))
