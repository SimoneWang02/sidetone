"""Print vertical runs of 'ink' in a region: python3 rows.py FILE x0 x1 [threshold]"""
import sys
from PIL import Image
f, x0, x1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
th = int(sys.argv[4]) if len(sys.argv) > 4 else 110
im = Image.open(f).convert("RGB"); W, H = im.size; px = im.load()
x1 = min(x1, W)
def ink(x, y):
    r, g, b = px[x, y]
    return max(r, g, b) > th and (max(r,g,b) - min(r,g,b) > 60 or (r+g+b)/3 > th)
runs = []; start = None
for y in range(H):
    on = any(ink(x, y) for x in range(x0, x1))
    if on and start is None: start = y
    if not on and start is not None: runs.append((start, y - 1)); start = None
if start is not None: runs.append((start, H - 1))
for a, b in runs:
    xs = [x for y in range(a, b+1) for x in range(x0, x1) if ink(x, y)]
    print(f"y {a:4}-{b:4} h {b-a+1:3} mid {(a+b)/2:6.1f}  x {min(xs)}-{max(xs)}")
