"""A process like the hub: Kokoro on the card, Whisper loaded, used and let go three times, lines between."""
import ctypes, json, os, sys, time, wave
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mem.py")).read().split("parts = json.load")[0].replace("what, hubdir = sys.argv[1], sys.argv[2]", "what, hubdir = 'hub-like', sys.argv[1]"))
import tts, stt
parts = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.json")))
e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device=sys.argv[2])
e.kokoro = e._main_model(); e._make("Ready.", "af_heart"); note("kokoro loaded")
folder = os.path.expanduser("~/.local/state/sidetone/recordings")
rows = [json.loads(l) for l in open(os.path.join(folder, "list.jsonl"))]
rows = [r for r in rows if 3 <= r["seconds"] <= 30][-10:]
tr = stt.Transcriber("small", "en,it,zh", device=sys.argv[2])
for cycle in range(3):
    for p in parts[cycle * 20:(cycle + 1) * 20]: e._make(p, "af_heart")
    tr.load()
    for r in rows:
        with wave.open(os.path.join(folder, r["file"])) as w: tr.transcribe(w.readframes(w.getnframes()))
    note(f"cycle {cycle}: whisper used")
    tr.unload(); note(f"cycle {cycle}: whisper let go")
ctypes.CDLL("libc.so.6").malloc_trim(0); note("trimmed")
for p in parts[:20]: e._make(p, "af_heart")
note("20 lines after the trim")
