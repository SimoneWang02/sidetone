"""First transcription after a load, with and without a warm-up. argv: device mode hubdir offset"""
import json, os, sys, time, wave
dev, mode, hubdir, off = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path.insert(0, hubdir)
import stt, numpy as np
folder = os.path.expanduser("~/.local/state/sidetone/recordings")
rows = [json.loads(l) for l in open(os.path.join(folder, "list.jsonl"))]
rows = [r for r in rows if 4 <= r["seconds"] <= 20][-60:]
def pcm(r):
    with wave.open(os.path.join(folder, r["file"])) as w: return w.readframes(w.getnframes())
tr = stt.Transcriber("small", "en,it,zh", device=dev)
t = time.monotonic(); tr.load(); load = time.monotonic() - t
t = time.monotonic()
if mode == "zeros":
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    get_speech_timestamps(np.zeros(stt.RATE, np.float32), VadOptions())
    segs, _ = tr._model.transcribe(np.zeros(stt.RATE, np.float32), language="en", beam_size=1, vad_filter=False,
                                   condition_on_previous_text=False, word_timestamps=True,
                                   **({"multilingual": True} if tr._named else {}))
    list(segs)
elif mode == "sample":
    import sndfile
    a, rate = sndfile.read(os.path.join(hubdir, "samples", "piper_it_IT-paola-medium.ogg"))
    a = a.astype(np.float32) / 32768
    a = np.interp(np.arange(0, len(a), rate / stt.RATE), np.arange(len(a)), a).astype(np.float32)
    tr._write(a, "en", {"multilingual": True} if tr._named else {})
elif mode == "real":
    tr.transcribe(pcm(rows[(off + 30) % len(rows)]))
warm = time.monotonic() - t
times = []
for i in range(3):
    r = rows[(off + i) % len(rows)]
    t = time.monotonic(); tr.transcribe(pcm(r)); times.append(time.monotonic() - t)
print(json.dumps({"dev": dev, "mode": mode, "load": round(load, 2), "warm": round(warm, 3), "first": round(times[0], 3), "then": [round(x, 3) for x in times[1:]], "secs": rows[off % len(rows)]["seconds"]}), flush=True)
