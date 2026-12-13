"""Lights drawn as Overlay.cs draws them (Orb), for mocks: python3 lights_mock.py OUT.png
Drawn 8 times larger and scaled down, so the edges are smoothed as WPF smooths them; each row
on the bar's own glass, read from the night's pictures (over a white page, over a dark one, opaque)."""
import sys
from PIL import Image, ImageDraw, ImageFont

S = 8  # drawn this many times larger, then scaled down
CELL = 60
GREEN, BLUE, GREY, MIC = (0x66, 0xBB, 0x6A), (0x4F, 0xC3, 0xF7), (0xB0, 0xB6, 0xC0), (0x00, 0x68, 0x96)
WHITE = (255, 255, 255)
BACKS = [("over white", (0x77, 0x7A, 0x82)), ("over dark", (0x35, 0x3A, 0x42)), ("opaque", (0x25, 0x29, 0x32))]


def mix(c, a, bg):
    return tuple(round(a * x + (1 - a) * y) for x, y in zip(c, bg))


def ring(d, bg, cx, cy, r, color, a, w, fill=None, fa=0):
    if fill:
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=mix(fill, fa, bg))
    d.ellipse([(cx - r - w / 2) * S, (cy - r - w / 2) * S, (cx + r + w / 2) * S, (cy + r + w / 2) * S], outline=mix(color, a, bg), width=round(w * S))


def line(d, bg, pts, color, a, w):
    d.line([(x * S, y * S) for x, y in pts], fill=mix(color, a, bg), width=round(w * S), joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([(x - w / 2) * S, (y - w / 2) * S, (x + w / 2) * S, (y + w / 2) * S], fill=mix(color, a, bg))


def check(d, bg, cx, cy, k, color, a, w):
    line(d, bg, [(cx - 5.6 * k, cy + 0.4 * k), (cx - 1.8 * k, cy + 4.4 * k), (cx + 5.8 * k, cy - 4.2 * k)], color, a, w)


def dots(d, bg, cx, cy, color=WHITE):
    for i in (-1, 0, 1):
        x = cx + 5 * i
        d.ellipse([(x - 1.7) * S, (cy - 1.7) * S, (x + 1.7) * S, (cy + 1.7) * S], fill=color)


LOOKS = {
    "done, new": lambda d, bg, c: (ring(d, bg, *c, 13, GREEN, 0.95, 1.5, GREEN, 0.26), check(d, bg, *c, 1, WHITE, 0.95, 2.3)),
    "seen, today": lambda d, bg, c: (ring(d, bg, *c, 13, GREEN, 0.5, 1.2), check(d, bg, *c, 0.85, GREEN, 0.75, 1.5)),
    "seen, white": lambda d, bg, c: (ring(d, bg, *c, 13, GREEN, 0.5, 1.2), check(d, bg, *c, 0.85, WHITE, 0.7, 1.5)),
    "seen, firmer": lambda d, bg, c: (ring(d, bg, *c, 13, GREEN, 0.8, 1.5), check(d, bg, *c, 0.85, WHITE, 0.8, 1.7)),
    "idle": lambda d, bg, c: (ring(d, bg, *c, 12, GREY, 0.65, 1.5, GREY, 0.08), d.ellipse([(c[0] - 2.5) * S, (c[1] - 2.5) * S, (c[0] + 2.5) * S, (c[1] + 2.5) * S], fill=mix(GREY, 0.65, bg))),
    "background, today": lambda d, bg, c: (ring(d, bg, *c, 13, BLUE, 0.95, 1.5, BLUE, 0.26), dots(d, bg, *c)),
    "transcribing": lambda d, bg, c: (ring(d, bg, *c, 13, MIC, 0.95, 1.5, MIC, 0.45), dots(d, bg, *c, (200, 210, 220))),
    "background, blue check": lambda d, bg, c: (ring(d, bg, *c, 13, BLUE, 0.95, 1.5, BLUE, 0.26), check(d, bg, *c, 1, WHITE, 0.95, 2.3)),
    "background, check+dot": lambda d, bg, c: (ring(d, bg, *c, 13, GREEN, 0.95, 1.5, GREEN, 0.26), check(d, bg, *c, 1, WHITE, 0.95, 2.3),
                                                  d.ellipse([(c[0] + 7) * S, (c[1] - 13) * S, (c[0] + 15) * S, (c[1] - 5) * S], fill=BLUE, outline=mix((0, 0, 0), 0.6, bg), width=S)),
}


def sheet(names, out):
    font = ImageFont.truetype("/mnt/c/Windows/Fonts/segoeui.ttf", 11)
    label_w = 74
    img = Image.new("RGB", (label_w + CELL * len(names), 30 + CELL * len(BACKS)), (128, 128, 128))
    d0 = ImageDraw.Draw(img)
    for j, n in enumerate(names):
        for k, word in enumerate(n.split(", ")):
            d0.text((label_w + CELL * j + 2, 2 + 12 * k), word, fill=(0, 0, 0), font=font)
    for i, (bn, bg) in enumerate(BACKS):
        d0.text((4, 30 + CELL * i + 20), bn, fill=(0, 0, 0), font=font)
        for j, n in enumerate(names):
            big = Image.new("RGB", (CELL * S, CELL * S), bg)
            LOOKS[n](ImageDraw.Draw(big), bg, (CELL / 2, CELL / 2))
            img.paste(big.resize((CELL, CELL), Image.LANCZOS), (label_w + CELL * j, 30 + CELL * i))
    img.save(out)
    print(out, img.size)


if __name__ == "__main__":
    which = sys.argv[2].split("|") if len(sys.argv) > 2 else list(LOOKS)
    sheet(which, sys.argv[1])
