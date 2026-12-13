"""WCAG contrast of the overlay's inks on backgrounds read from the night's glass pictures.
python3 contrast.py  (reads ~/personal/sidetone-swarm/pictures/design/glass-{white,dark}/ and run1/)"""
import os
from PIL import Image

P = os.path.expanduser("~/personal/sidetone-swarm/pictures/design/")


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def over(fg, a, bg):
    return tuple(round(a * f + (1 - a) * b) for f, b in zip(fg, bg))


def px(f, x, y):
    return Image.open(P + f).convert("RGB").getpixel((x, y))


W = (255, 255, 255)
INKS = {"white": (W, 1), "Dim (second lines)": (W, 0xC8 / 255), "Faint (labels, times)": (W, 0x8C / 255),
        "sidetone #8AB4FF": (hexc("8AB4FF"), 1), "api-server #FFA24D": (hexc("FFA24D"), 1),
        "web-app #B07CFF": (hexc("B07CFF"), 1), "data-pipeline #7FDBCA": (hexc("7FDBCA"), 1),
        "notes #FF8FA3": (hexc("FF8FA3"), 1),
        "done ring, seen (#66BB6A 50 %)": (hexc("66BB6A"), 0.5), "done check, seen (#66BB6A 75 %)": (hexc("66BB6A"), 0.75),
        "done ring, new (#66BB6A 95 %)": (hexc("66BB6A"), 0.95), "idle ring (#B0B6C0)": (hexc("B0B6C0"), 0.95),
        "failed ring (#EF5350)": (hexc("EF5350"), 0.95)}
SPOTS = {  # where the background was read: left of each row's name, inside the panel
    "glass over white, top row (24,50)": ("glass-white/glass-blur-open.png", 24, 50),
    "glass over white, middle (24,155)": ("glass-white/glass-blur-open.png", 24, 155),
    "glass over white, bottom row (24,235)": ("glass-white/glass-blur-open.png", 24, 235),
    "glass over dark, top row (24,50)": ("glass-dark/glass-blur-open.png", 24, 50),
    "glass over dark, bottom row (24,235)": ("glass-dark/glass-blur-open.png", 24, 235),
    "bar glass over white (beside 1st light)": ("glass-white/glass-blur-done-seen.png", 22, 22),
    "bar glass over dark (beside 1st light)": ("glass-dark/glass-blur-done-seen.png", 22, 22),
    "opaque panel (run1/open.png 200,138)": ("run1/open.png", 200, 138),
    "opaque bar (run1/closed.png 3,60)": ("run1/closed.png", 3, 60),
}
for name, (f, x, y) in SPOTS.items():
    bg = px(f, x, y)
    print(f"== {name}: #{bg[0]:02X}{bg[1]:02X}{bg[2]:02X}")
    for ink, (c, a) in INKS.items():
        print(f"   {ink:34} {ratio(over(c, a, bg), bg):5.2f}")
