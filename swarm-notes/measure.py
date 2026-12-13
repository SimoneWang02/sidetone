"""Edges in a picture along one line: python3 swarm-notes/measure.py PICTURE x=N | y=N [from to]
Prints where the color changes by more than a little going down the column x (or along the row y)."""
import sys
from PIL import Image

im = Image.open(sys.argv[1]).convert("RGB")
axis, at = sys.argv[2].split("=")
at = int(at)
length = im.height if axis == "x" else im.width
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, length)
last, start = None, lo
for i in range(lo, min(hi, length)):
    p = im.getpixel((at, i) if axis == "x" else (i, at))
    if last is not None and sum(abs(a - b) for a, b in zip(p, last)) > 12:
        print(f"{start:4d}..{i - 1:4d} ({i - start:3d})  #{last[0]:02X}{last[1]:02X}{last[2]:02X}")
        start = i
    last = p
print(f"{start:4d}..{min(hi, length) - 1:4d} ({min(hi, length) - start:3d})  #{last[0]:02X}{last[1]:02X}{last[2]:02X}")
