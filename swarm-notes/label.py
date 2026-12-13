import os, sys
sys.path.insert(0, sys.argv[1])
import numpy as np, tts, sndfile
out = sys.argv[2]
e = tts.KokoroEngine("/home/WangoNYU/.local/share/kokoro", 1.0, "af_heart", device="gpu")
e.kokoro = e._main_model(); e.voices = set(e.kokoro.get_voices()); e._make("Ready.", "af_heart")
def trim_end(pcm, keep_ms):
    a = np.frombuffer(pcm, "<i2"); loud = np.nonzero(np.abs(a) > 328)[0]
    return a[:loud[-1] + int(e.RATE * keep_ms / 1000)].tobytes()
for voice, label, line in (("af_heart", "sidetone.", "Tests pass and the branch is pushed. Nothing else is waiting."),
                           ("bm_george", "lights out.", "The game is still sending its sound to the headset.")):
    name, parts = e._make(label, voice), [e._make(p, voice) for p in tts.sentences(line)]
    rest = b"".join((e.GAP if j else b"") + p for j, p in enumerate(parts)) + e.TAIL
    today = e.LEAD + name + e.GAP + rest
    tight = e.LEAD + trim_end(name, 40) + b"\0" * int(e.RATE * 0.06) * 2 + rest
    tag = label.strip(".").replace(" ", "-")
    sndfile.write_ogg(os.path.join(out, f"name-{tag}-today.ogg"), np.frombuffer(today, "<i2"), e.RATE, 0.6)
    sndfile.write_ogg(os.path.join(out, f"name-{tag}-joined.ogg"), np.frombuffer(tight, "<i2"), e.RATE, 0.6)
    print(tag, "pause after the name: today", round((len(e.GAP) / 2 + len(name) / 2 - (np.nonzero(np.abs(np.frombuffer(name, "<i2")) > 328)[0][-1])) / e.RATE * 1000), "ms + the line's own start; joined 100 ms + its start")
