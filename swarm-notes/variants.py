"""Kokoro's model variants: time to make your first sentences, memory, and a sample each."""
import json, os, re, subprocess, sys, time
model, dev, hubdir, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, hubdir)
import numpy as np, tts, sndfile
def card(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
g0 = card()
e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device=dev)
from kokoro_onnx import Kokoro
t = time.monotonic()
e.kokoro = Kokoro.from_session(e._session(model), "/home/WangoNYU/.local/share/kokoro/voices-v1.0.bin")
e.voices = set(e.kokoro.get_voices()); e._make("Ready.", "af_heart"); load = time.monotonic() - t
parts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.json")))[:40]
times = []
for p in parts:
    a = time.monotonic(); e._make(p, "af_heart"); times.append((time.monotonic() - a) * 1000)
rss = int(open("/proc/self/status").read().split("VmRSS:")[1].split()[0]) // 1024
print(f"{os.path.basename(model):24s} {e.running[4:]:16s} load+first {load:.1f}s  first sentences p50 {np.median(times):.0f} ms p90 {np.percentile(times, 90):.0f}  rss {rss} MB  card +{card() - g0} MB")
line = "Your JBL speaker is working, but the game is probably still sending its sound to the headset, which is disconnected. Make the JBL your default output."
pcm = e.LEAD + b"".join((e.GAP if j else b"") + e._make(p, "af_heart") for j, p in enumerate(tts.sentences(line))) + e.TAIL
name = os.path.basename(model).replace("kokoro-v1.0", "model").replace(".onnx", "")
sndfile.write_ogg(os.path.join(out, f"{name}-{dev}.ogg"), np.frombuffer(pcm, "<i2"), e.RATE, 0.6)
