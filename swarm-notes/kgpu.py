"""Kokoro on the card: time each real first part the first time it is made and again, for one cuDNN algorithm search."""
import json, re, sys, time, random
sys.path.insert(0, sys.argv[3])
import tts, gpu
import numpy as np
import onnxruntime as rt
from kokoro_onnx import Kokoro

search, out = sys.argv[1], sys.argv[2]
d = "/home/WangoNYU/.local/share/kokoro"
assert not gpu.load(gpu.VOICE_PARTS)
rt.set_default_logger_severity(3)
o = rt.SessionOptions(); o.log_severity_level = 3
prov = [("CUDAExecutionProvider", {} if search == "none" else {"cudnn_conv_algo_search": search}), "CPUExecutionProvider"]
t0 = time.monotonic()
s = rt.InferenceSession(f"{d}/kokoro-v1.0.onnx", sess_options=o, providers=prov)
k = Kokoro.from_session(s, f"{d}/voices-v1.0.bin")
load = time.monotonic() - t0
assert s.get_providers()[0] == "CUDAExecutionProvider"
def make(text, voice="af_heart"):
    a = time.monotonic(); samples, _ = k.create(text, voice=voice, speed=1.0, lang="en-us"); return time.monotonic() - a, samples
w, _ = make("Ready.")
parts = json.load(open(sys.argv[4]))
res = []
for p in parts:
    t1, a1 = make(p); t2, a2 = make(p)
    res.append({"text": p, "first": t1, "again": t2, "n": len(a1)})
    np.save(f"{out}/{search}-{len(res):03d}.npy", a1)
json.dump({"search": search, "load": load, "warm": w, "res": res}, open(f"{out}/{search}.json", "w"))
print(search, f"load {load:.2f}s warm {w*1000:.0f}ms", "first p50 %.0f p90 %.0f | again p50 %.0f" % (
    1000*np.median([r["first"] for r in res]), 1000*np.percentile([r["first"] for r in res], 90), 1000*np.median([r["again"] for r in res])))
