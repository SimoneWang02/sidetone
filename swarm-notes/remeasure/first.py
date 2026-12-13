"""Whisper's first pass after a load, through the hub's own Transcriber as the hub makes it.
argv: hubdir recording.wav. One fresh process per run; prints one JSON line."""
import json, sys, time, wave
hubdir, rec = sys.argv[1], sys.argv[2]
sys.path.insert(0, hubdir)
import stt
with wave.open(rec) as w:
    pcm = w.readframes(w.getnframes())
tr = stt.Transcriber("small", "en,it,zh", "gpu", "large-v3-turbo")  # the author's config, device as "auto" resolves it
t = time.monotonic(); tr.load(); load = time.monotonic() - t
passes = []
for _ in range(3):
    t = time.monotonic(); tr.transcribe(pcm); passes.append(time.monotonic() - t)
print(json.dumps({"hub": hubdir.rstrip("/").split("/")[-2], "rec": rec.split("/")[-1], "running": tr.running,
                  "load": round(load, 3), "first": round(passes[0], 3), "then": [round(x, 3) for x in passes[1:]]}), flush=True)
