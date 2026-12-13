"""Contact sheet: python3 sheet.py OUT.png [--cols=N] [--bg=#hex] FILE... ; each picture with its name above."""
import os
import sys
from PIL import Image, ImageDraw

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
out, files = args[0], args[1:]
cols = int(opts.get("cols", 3))
bg = opts.get("bg", "#808080")
sc = float(opts.get("scale", 1))
ims = [Image.open(f).convert("RGBA") for f in files]
ims = [i.resize((round(i.width * sc), round(i.height * sc)), Image.NEAREST) for i in ims]
cw = max(i.width for i in ims) + 12
rows = [ims[k:k + cols] for k in range(0, len(ims), cols)]
heights = [max(i.height for i in r) + 22 for r in rows]
sheet = Image.new("RGBA", (cw * min(cols, len(ims)), sum(heights)), bg)
d = ImageDraw.Draw(sheet)
y = 0
for r, h, base in zip(rows, heights, range(0, len(ims), cols)):
    for k, im in enumerate(r):
        x = k * cw + 6
        d.text((x, y + 4), os.path.basename(files[base + k]), fill="#000000")
        sheet.alpha_composite(im, (x, y + 18))
    y += h
sheet.save(out)
print(out, sheet.size)
