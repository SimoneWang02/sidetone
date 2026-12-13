"""Memory of a process like the hub, on the hub's own threads: Kokoro on the card in one long-lived
speech thread; Whisper loaded on a fresh thread (the talk key), each recording written down on a
fresh thread, let go on a Timer thread (whisper_unload_minutes); three cycles with lines between.
argv: hubdir parts.json recordings.txt. Prints one JSON line (MB)."""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
hubdir, parts_file, recs_file = sys.argv[1:4]
sys.path.insert(0, hubdir)
import stt, tts, wave
def mem():
    s = dict(l.split(":", 1) for l in open("/proc/self/status"))
    return {k: int(s[k].split()[0]) // 1024 for k in ("VmRSS", "VmSwap", "VmHWM")}
def on_thread(f):
    t = threading.Thread(target=f); t.start(); t.join()
parts = json.load(open(parts_file))
R = os.path.expanduser("~/.local/state/sidetone/recordings")
pcms = []
for name in open(recs_file).read().split():
    with wave.open(os.path.join(R, name)) as w: pcms.append(w.readframes(w.getnframes()))
speech = ThreadPoolExecutor(1)
e = tts.KokoroEngine(os.path.expanduser("~/.local/share/kokoro"), 1.0, "af_heart", device="gpu")
speech.submit(lambda: (setattr(e, "kokoro", e._main_model()), e._make("Ready.", "af_heart"))).result()
tr = stt.Transcriber("small", "en,it,zh", "gpu", "large-v3-turbo")
out = {"hub": hubdir.rstrip("/").split("/")[-2], "kokoro": mem()["VmRSS"], "let_go": [], "unload_s": []}
for cycle in range(3):
    for p in parts[cycle * 20:(cycle + 1) * 20]:
        speech.submit(e._make, p, "af_heart").result()
    on_thread(tr.load)
    for pcm in pcms * 2:  # ten recordings
        on_thread(lambda: tr.transcribe(pcm))
    out.setdefault("used", []).append(mem()["VmRSS"])
    timer = threading.Timer(0.05, lambda: (setattr(timer, "t0", time.monotonic()), tr.unload(), setattr(timer, "dt", time.monotonic() - timer.t0)))
    timer.start(); timer.join()
    out["unload_s"].append(round(timer.dt, 3)); out["let_go"].append(mem())
for p in parts[:20]:
    speech.submit(e._make, p, "af_heart").result()
out["after_20_lines"] = mem()["VmRSS"]; out["running"] = tr.running or "unloaded"
print(json.dumps(out), flush=True)
