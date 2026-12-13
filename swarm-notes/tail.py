"""Where speech ends in each kept recording, measured from its end (which is release + talk_tail)."""
import json, os, sys, wave
import numpy as np
from faster_whisper.vad import VadOptions, get_speech_timestamps
folder = os.path.expanduser("~/.local/state/sidetone/recordings")
rows = [json.loads(l) for l in open(os.path.join(folder, "list.jsonl"))]
gaps = []
for r in rows:
    try:
        with wave.open(os.path.join(folder, r["file"])) as w: a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    except (OSError, wave.Error): continue
    spans = get_speech_timestamps(a, VadOptions(speech_pad_ms=0, min_silence_duration_ms=100))
    if not spans: continue
    end = spans[-1]["end"] / 16000
    # loudness of the last 0.4 s, in 50 ms steps: is there voice in the tail itself?
    tail = a[-6400:]
    rms = [float(np.sqrt(np.mean(tail[i:i + 800] ** 2))) for i in range(0, 6400, 800)]
    gaps.append({"file": r["file"], "len": len(a) / 16000, "from_end": len(a) / 16000 - end, "tail_rms": rms, "time": r["time"]})
json.dump(gaps, open(sys.argv[1], "w"))
fe = np.array([g["from_end"] for g in gaps])
print(len(gaps), "recordings with speech; speech ends this long before the recording's end:")
for p in (1, 5, 10, 25, 50): print(f"  p{p}: {np.percentile(fe, p):.3f} s")
for t in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35):
    print(f"  ends within the last {t:.2f} s: {np.mean(fe < t) * 100:.1f} %")
