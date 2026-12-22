# Minimal stdlib xlsx -> csv (one csv per sheet). Usage: python3 -I build/xlsx2csv.py file.xlsx
import csv, re, sys, zipfile, xml.etree.ElementTree as ET
NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
src = sys.argv[1]; z = zipfile.ZipFile(src)
ss = [''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS)] if 'xl/sharedStrings.xml' in z.namelist() else []
names = [s.get('name') for s in ET.fromstring(z.read('xl/workbook.xml')).find('m:sheets', NS)]
col = lambda ref: sum((ord(c) - 64) * 26 ** i for i, c in enumerate(reversed(re.match(r'[A-Z]+', ref).group())))
for i, name in enumerate(names, 1):
    root = ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')); out = []
    for row in root.iter('{%s}row' % NS['m']):
        vals = {}
        for c in row.findall('m:c', NS):
            v = c.find('m:v', NS); t = c.get('t')
            if v is None:
                is_ = c.find('m:is/m:t', NS); vals[col(c.get('r'))] = is_.text if is_ is not None else ''; continue
            vals[col(c.get('r'))] = ss[int(v.text)] if t == 's' else v.text
        out.append([vals.get(k, '') for k in range(1, max(vals, default=0) + 1)])
    dst = re.sub(r'\.xlsx$', '', src) + '_' + re.sub(r'\W+', '_', name) + '.csv'
    csv.writer(open(dst, 'w', newline='')).writerows(out); print(dst, len(out))
