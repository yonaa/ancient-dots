"""Pack data/dots.json -> app/dots.json (ints, 0.1 deg; 9999 = no position at that age).
Usage: python3 -I pack.py <project_dir>
"""
import json, sys

P = sys.argv[1]
d = json.load(open(f'{P}/data/dots.json'))
R = ['nam', 'sam', 'eur', 'afr', 'ara', 'ind', 'aus', 'ant']
ages = sorted(int(k) for k in d['pos'])
pos = []
for t in ages:
    flat = []
    for p in d['pos'][str(t)]:
        flat += [9999, 9999] if p is None else [round(p[0] * 10), round(p[1] * 10)]
    pos.append(flat)
out = {'ages': ages, 'reg': ''.join(str(R.index(r)) for r in d['reg']), 'pos': pos}
json.dump(out, open(f'{P}/app/dots.json', 'w'), separators=(',', ':'))
print('ages', ages, 'dots', len(d['reg']))
