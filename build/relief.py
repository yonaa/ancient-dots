"""Pack land height from the PALEOMAP PaleoDEMs (Scotese & Wright 2018, CC BY 4.0) into app/relief.webp.
One grey 360 x 181 tile per map, every 5 million years from 0 to 500, 10 tiles per row.
Column = longitude -180..179, row = latitude 90..-90, grey = metres / 50 (sea = 0).
Usage: ~/venv/bin/python3 build/relief.py   (needs Pillow; run from the project folder)
"""
import glob, os, re
from PIL import Image

maps = {int(re.search(r'_(\d+)Ma\.csv$', f).group(1)): f for f in glob.glob('data/dem/*.csv')}
ages = range(0, 501, 5)
atlas = Image.new('L', (3600, 181 * 11))
for n, a in enumerate(ages):
    px = bytearray(360 * 181)
    for line in open(maps[a]):
        if line[0] not in '-0123456789':   # header
            continue
        lo, la, e = map(float, line.split(','))
        if lo < 180 and abs(la) < 90:   # the pole rows hold junk values
            px[int(90 - la) * 360 + int(lo + 180)] = max(0, min(255, round(e / 50)))
    for row, near in ((0, 1), (180, 179)):
        px[row * 360:(row + 1) * 360] = bytes([sum(px[near * 360:(near + 1) * 360]) // 360]) * 360
    atlas.paste(Image.frombytes('L', (360, 181), bytes(px)), (n % 10 * 360, n // 10 * 181))
atlas.save('app/relief.webp', lossless=True, quality=100, method=6)
back = Image.open('app/relief.webp').convert('L')
assert back.tobytes() == atlas.tobytes(), 'webp must be lossless'
everest = back.getpixel((180 + 87, 90 - 28)) * 50
assert 3500 < everest < 7000, everest
print(len(ages), 'maps,', os.path.getsize('app/relief.webp') // 1024, 'KB, Himalaya today', everest, 'm')
