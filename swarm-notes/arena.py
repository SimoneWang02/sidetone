"""Kokoro on the card: card memory and speed with the arena growing by powers of two (default) or by what is asked."""
import json, os, subprocess, sys, time
strategy, hubdir = sys.argv[1], sys.argv[2]
sys.path.insert(0, hubdir)
import gpu, numpy as np, onnxruntime as rt
from kokoro_onnx import Kokoro
assert not gpu.load(gpu.VOICE_PARTS)
def card(): return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
g0 = card()
rt.set_default_logger_severity(3); o = rt.SessionOptions(); o.log_severity_level = 3
opts = {} if strategy == "default" else {"arena_extend_strategy": strategy}
s = rt.InferenceSession("/home/WangoNYU/.local/share/kokoro/kokoro-v1.0.onnx", sess_options=o, providers=[("CUDAExecutionProvider", opts), "CPUExecutionProvider"])
k = Kokoro.from_session(s, "/home/WangoNYU/.local/share/kokoro/voices-v1.0.bin")
parts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.json")))
def make(t): a = time.monotonic(); k.create(t, voice="af_heart", speed=1.0, lang="en-us"); return (time.monotonic() - a) * 1000
make("Ready.")
times = [make(p) for p in parts]; after60 = card() - g0
long = make(" ".join(parts[:6])); afterlong = card() - g0
again = [make(p) for p in parts[:30]]
print(f"{strategy:18s} card +{after60} MB after 60 lines, +{card() - g0 if False else afterlong} MB after an 81-word part | lines p50 {np.median(times):.0f} ms p90 {np.percentile(times, 90):.0f}, again p50 {np.median(again):.0f}, long {long:.0f} ms")
