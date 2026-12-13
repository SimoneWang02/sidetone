import json, os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, tts
e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device="gpu")
e.kokoro = e._main_model(); e.voices = set(e.kokoro.get_voices()); e._make("Ready.", "af_heart")
parts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.json")))[:40] + ["web app.", "sidetone.", "lights out.", "Sent."]
lead, trail = [], []
for p in parts:
    a = np.abs(np.frombuffer(e._make(p, "af_heart"), "<i2").astype(np.float32))
    loud = np.nonzero(a > 0.01 * 32768)[0]  # -40 dBFS
    lead.append(loud[0] / e.RATE * 1000); trail.append((len(a) - loud[-1]) / e.RATE * 1000)
print(f"silence Kokoro leaves at the start of a part: p50 {np.median(lead):.0f} ms (min {min(lead):.0f}, max {max(lead):.0f}); at the end: p50 {np.median(trail):.0f} ms (min {min(trail):.0f}, max {max(trail):.0f})")
print("labels:", [(p, round(l), round(t)) for p, l, t in zip(parts[-4:], lead[-4:], trail[-4:])])
