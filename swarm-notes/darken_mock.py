"""Mock of "Glass Over Light Windows: Darken": python3 darken_mock.py WHITE.png DARK.png OUT.png [k]

The two pictures are the same overlay with the same content, over a white page and over a dark
one (overlay_check.py --glass --behind=white|dark). Where they differ, the page shows through;
text drawn on the glass is the same in both. The glass over white is then blended toward the
overlay's own solid top color (#2B303A) by k (default 0.8, i.e. a dark layer of 80 % under the
words), and the words are put back on top: what the overlay would draw over a light window.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

white_f, dark_f, out_f = sys.argv[1:4]
k = float(sys.argv[4]) if len(sys.argv) > 4 else 0.8
W = np.asarray(Image.open(white_f).convert("RGB"), dtype=float)
D = np.asarray(Image.open(dark_f).convert("RGB"), dtype=float)
lum = lambda a: a @ np.array([0.2126, 0.7152, 0.0722])


def background(path):
    """The glass without the words: words are lighter than the glass, so the darkest pixel
    near each pixel is glass; smoothed."""
    im = Image.open(path).convert("RGB")
    return np.asarray(im.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(3)), dtype=float)


GW, GD = background(white_f), background(dark_f)
gap = np.abs(lum(GW) - lum(GD))  # how much of the page shows through the glass here
page = gap.max()
on_glass = gap < 0.75 * page  # outside the overlay the page shows fully
# a few pixels in from the glass's edge, so its rim and shadow stay as they are
on_glass = np.asarray(Image.fromarray((on_glass * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))) > 0
# coverage of the words: 1 where both pictures agree although their glass differs
t = 1 - np.clip(np.abs(lum(W) - lum(D)) / np.maximum(gap, 1), 0, 1)
solid = np.array([0x2B, 0x30, 0x3A], dtype=float)
G_new = (1 - k) * GW + k * solid
ink = W - (1 - t)[..., None] * GW  # t * word color
out = ink + (1 - t)[..., None] * G_new
out = np.where(on_glass[..., None], out, W)
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(out_f)
print(out_f)
