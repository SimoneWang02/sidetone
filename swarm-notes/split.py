"""A long first sentence made whole (today) or in two at its first comma: time to the first part, and samples."""
import json, os, re, sys, time
dev, hubdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, hubdir)
import numpy as np, tts, sndfile
e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device=dev)
e.kokoro = e._main_model(); e.voices = set(e.kokoro.get_voices()); e._make("Ready.", "af_heart")
def split(s, least=12, before=4):
    words = s.split()
    if len(words) < least: return None
    m = re.search(r",\s", s)
    while m and len(s[:m.start()].split()) < before: m = re.search(r",\s", s[m.end():]) and re.search(r",\s", s[m.end():]); break
    m = next((m for m in re.finditer(r",\s", s) if len(s[:m.start()].split()) >= before), None)
    return (s[:m.start() + 1], s[m.end():]) if m and len(s[m.end():].split()) >= 3 else None
seen = []
for line in open("/home/WangoNYU/.local/state/sidetone/voice.log", errors="replace"):
    m = re.search(r"voice=[a-z]{2}_\w+ .*speech=(.*)", line.replace("\0", ""))
    if m:
        first = tts.sentences(m.group(1))[0]
        if split(first) and first not in seen: seen.append(first)
import random; random.seed(3); pick = random.sample(seen, 30)
def t(text): a = time.monotonic(); e._make(text, "af_heart"); return (time.monotonic() - a) * 1000
whole = [t(s) for s in pick]; half = [t(split(s)[0]) for s in pick]
print(f"{dev}: {len(seen)} of your first sentences could split; 30 of them: whole p50 {np.median(whole):.0f} ms (p90 {np.percentile(whole, 90):.0f}), first clause p50 {np.median(half):.0f} ms (p90 {np.percentile(half, 90):.0f})")
if dev == "gpu":
    lines = ["Your JBL speaker is working, but the game is probably still sending its sound to the headset, which is disconnected. Make the JBL your default output.",
             "Windows is sending sound to the JBL speaker right now, so the computer side works. The problem is between the PC and the speaker."]
    for i, line in enumerate(lines, 1):
        parts = tts.sentences(line)
        today = e.LEAD + b"".join((e.GAP if j else b"") + e._make(p, "af_heart") for j, p in enumerate(parts)) + e.TAIL
        a, b = split(parts[0])
        for gap_ms in (50, 150):
            gap = b"\0" * int(e.RATE * gap_ms / 1000) * 2
            sooner = e.LEAD + e._make(a, "af_heart") + gap + e._make(b, "af_heart") + b"".join(e.GAP + e._make(p, "af_heart") for p in parts[1:]) + e.TAIL
            sndfile.write_ogg(os.path.join(out, f"split-{i}-at-comma-{gap_ms}ms.ogg"), np.frombuffer(sooner, "<i2"), e.RATE, 0.6)
        sndfile.write_ogg(os.path.join(out, f"split-{i}-today.ogg"), np.frombuffer(today, "<i2"), e.RATE, 0.6)
    print("samples written")
