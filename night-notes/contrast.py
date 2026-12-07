"""WCAG contrast of overlay colors on backgrounds sampled from the pictures."""
import sys
from PIL import Image
def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
def hexc(h):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def over(fg, a, bg):
    return tuple(round(a * f + (1 - a) * b) for f, b in zip(fg, bg))
D = "/home/WangoNYU/personal/sidetone-night/design-pictures/run1/"
def px(f, x, y): return Image.open(D + f).convert("RGB").getpixel((x, y))
bgs = {"panel (open.png 200,138)": px("open.png", 200, 138),
       "row in focus (open.png 300,147)": px("open.png", 300, 147),
       "card (open.png 360,30)": px("open.png", 360, 30),
       "bubble (speaking-closed 300,100)": px("speaking-closed.png", 300, 100),
       "bar (closed.png 3,60)": px("closed.png", 3, 60),
       "settings card (settings-speech 500,125)": px("settings-speech.png", 500, 125),
       "settings side (settings-speech 100,400)": px("settings-speech.png", 100, 400)}
W = (255, 255, 255)
fgs = {"white": W, "Dim 78%": None, "Faint 55%": None,
       "sidetone #8AB4FF": hexc("8AB4FF"), "api-server #FFA24D": hexc("FFA24D"), "web-app #B07CFF": hexc("B07CFF"),
       "data-pipeline #7FDBCA": hexc("7FDBCA"), "notes #FF8FA3": hexc("FF8FA3"),
       "idle #B0B6C0": hexc("B0B6C0"), "working #4FC3F7": hexc("4FC3F7"), "needs you #FFB300": hexc("FFB300"),
       "done #66BB6A": hexc("66BB6A"), "failed #EF5350": hexc("EF5350"), "mic #006896": hexc("006896"),
       "waiting badge #FF3B30 (white digit on it)": None}
for bn, bg in bgs.items():
    print(f"== {bn} = #{bg[0]:02X}{bg[1]:02X}{bg[2]:02X}")
    for fn, fg in fgs.items():
        if fn == "Dim 78%": fg = over(W, 0xC8 / 255, bg)
        if fn == "Faint 55%": fg = over(W, 0x8C / 255, bg)
        if fg is None: continue
        print(f"   {fn:28} {ratio(fg, bg):5.2f}")
print("white on waiting badge #FF3B30:", round(ratio(W, hexc("FF3B30")), 2))
print("white on mic #006896:", round(ratio(W, hexc("006896")), 2))
print("white on amber #FFB300:", round(ratio(W, hexc("FFB300")), 2), " dark #3A2A00 on amber:", round(ratio(hexc("3A2A00"), hexc("FFB300")), 2))
print("== Glass Effect 50 % over a white page (blur, computed from GlassFill)")
for where, a, tint in (("top of the glass", 0x8C / 255, hexc("3A4150")), ("bottom of the glass", 0xA6 / 255, hexc("12151B"))):
    for behind_name, behind in (("white page", W), ("light grey page #F3F3F3", hexc("F3F3F3")), ("VS Code dark #1E1E1E", hexc("1E1E1E"))):
        bg = over(tint, a, behind)
        print(f"   {where:20} over {behind_name:24} bg #{bg[0]:02X}{bg[1]:02X}{bg[2]:02X}: white {ratio(W, bg):4.2f}  Dim {ratio(over(W, 0xC8/255, bg), bg):4.2f}  Faint {ratio(over(W, 0x8C/255, bg), bg):4.2f}  web-app {ratio(hexc('B07CFF'), bg):4.2f}  failed {ratio(hexc('EF5350'), bg):4.2f}  idle {ratio(hexc('B0B6C0'), bg):4.2f}")
