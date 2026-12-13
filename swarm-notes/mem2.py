"""Memory each speech model holds, through the hub's own classes. argv: what HUBDIR"""
import gc, json, os, subprocess, sys, time, wave
what, hubdir = sys.argv[1], sys.argv[2]
sys.path.insert(0, hubdir)
def rss():
    s = dict(l.split(":", 1) for l in open("/proc/self/status"))
    return int(s["VmRSS"].split()[0]) // 1024, int(s["VmHWM"].split()[0]) // 1024
def gpu():
    return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
g0 = gpu()
def note(step): r, h = rss(); print(f"{what:12s} {step:28s} rss {r:5d} MB  peak {h:5d} MB  card +{gpu() - g0:5d} MB", flush=True)
note("start")
parts = json.load(open(os.path.join(os.path.dirname(__file__), "parts.json")))
if what.startswith("kokoro"):
    import tts
    dev = "gpu" if what.endswith("gpu") else "cpu"
    e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device=dev)
    t = time.monotonic(); e.kokoro = e._main_model(); e.voices = set(e.kokoro.get_voices()); note(f"loaded {time.monotonic()-t:.1f}s ({e.running[4:]})")
    e._make("Ready.", "af_heart"); note("warmed")
    for p in parts: e._make(p, "af_heart")
    note(f"{len(parts)} lines")
    long = " ".join(parts[:6])
    e._make(long, "af_heart"); note(f"one {len(long.split())}-word part")
    for p in parts[:20]: e._make(p, "af_heart")
    note("20 lines more")
    if what.startswith("kokoro-zh"):
        t = time.monotonic(); e._zh_pcm("你好。", "zf_049"); note(f"chinese loaded {time.monotonic()-t:.1f}s")
elif what.startswith("whisper"):
    import stt, numpy as np
    dev = "gpu" if what.endswith("gpu") else "cpu"
    tr = stt.Transcriber("small", "en,it,zh", device=dev)
    t = time.monotonic(); tr.load(); note(f"loaded {time.monotonic()-t:.1f}s ({tr.running.split(' on ')[0]})")
    folder = os.path.expanduser("~/.local/state/sidetone/recordings")
    rows = [json.loads(l) for l in open(os.path.join(folder, "list.jsonl"))][-40:]
    rows = [r for r in rows if 3 <= r["seconds"] <= 30][:10]
    for r in rows:
        with wave.open(os.path.join(folder, r["file"])) as w: pcm = w.readframes(w.getnframes())
        tr.transcribe(pcm)
    note(f"{len(rows)} recordings")
    import ctypes
    trim = lambda: ctypes.CDLL("libc.so.6").malloc_trim(0)
    tr.unload(); note("unloaded")
    trim(); note("trimmed")
    for i in range(3):
        tr.load(); note("loaded again")
        for r in rows[:3]:
            with wave.open(os.path.join(folder, r["file"])) as w: tr.transcribe(w.readframes(w.getnframes()))
        note("3 recordings")
        tr.unload(); note("unloaded again")
    trim(); note("trimmed")
