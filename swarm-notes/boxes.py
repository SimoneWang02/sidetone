"""Boxes down one column of a picture: python3 boxes.py FILE x [x2]
Prints each run of rows whose color stays near one value, so the panel, the row's box, the card,
hairlines and the gaps between them read as runs with their heights in pixels."""
import sys
from PIL import Image

f, x = sys.argv[1], int(sys.argv[2])
im = Image.open(f).convert("RGB")
col = [im.getpixel((x, y)) for y in range(im.height)]
runs, start = [], 0
for y in range(1, len(col) + 1):
    if y == len(col) or max(abs(a - b) for a, b in zip(col[y], col[start])) > 6:
        runs.append((start, y - 1, col[start]))
        start = y
for a, b, c in runs:
    if b - a >= 0:
        print(f"y {a:4}-{b:4} h {b - a + 1:3}  #{c[0]:02X}{c[1]:02X}{c[2]:02X}")
