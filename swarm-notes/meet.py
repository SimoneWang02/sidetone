"""KokoroEngine (fake synthesis, a player that plays in real time) + SpeechQueue: heard_at, the look-ahead, the talk key, two sessions, mute."""
import os, sys, tempfile, time, threading
sys.path.insert(0, sys.argv[1])
import tts
tmp = tempfile.mkdtemp(prefix="sw-voice-")
with open(os.path.join(tmp, "paplay"), "w") as f:  # takes 48000 bytes a second, as the real one plays them
    f.write("#!/usr/bin/env python3\nimport sys,time\nwhile True:\n    b=sys.stdin.buffer.read(4800)\n    if not b: break\n    time.sleep(len(b)/48000)\n")
os.chmod(os.path.join(tmp, "paplay"), 0o755)
os.environ["PATH"] = tmp + os.pathsep + os.environ["PATH"]

def run(name, make_s, events):
    e = tts.KokoroEngine("", 1.0, "any"); e.voices = {"any"}
    made = []
    def make(text, voice):
        made.append(text); time.sleep(make_s); return b"\1\0" * int(e.RATE * 0.5)  # half a second per part
    e._make = make
    e.load = lambda: None  # never the real model, and never the fallback system voice
    tts.fallback_engine = lambda: (_ for _ in ()).throw(SystemExit("fallback voice reached"))
    said = []
    q = tts.SpeechQueue(e, on_done=lambda u, label, w, first, outcome: said.append((u.text, outcome)))
    q.put(tts.Utterance(text="A one. A two.", voice="any", session="a"))
    q.put(tts.Utterance(text="B one. B two.", voice="any", session="b"))
    t0 = time.monotonic()
    for at, what in events:
        while time.monotonic() - t0 < at: time.sleep(0.005)
        what(q)
    q.wait_idle(10); q.close()
    print(f"{name:55s} said={said}\n{'':55s} made={made}")

tap = [lambda q: q.pause(), lambda q: q.resume()]
# A: LEAD 0.1 + 0.5 + GAP 0.15 + 0.5 = 1.25 s of sound; heard_at about 1.25 + 0.3 after its start
run("tap long after A's last word (card, 0.05 s a part)", 0.05, [(2.0, tap[0]), (2.3, tap[1])])
run("tap during A's second part (card)", 0.05, [(1.0, tap[0]), (1.3, tap[1])])
run("tap after A's last word, look-ahead still making (cpu 0.6s)", 0.6, [(2.6, tap[0]), (2.9, tap[1])])
run("mute (stop_all) just after A's last word (cpu)", 0.6, [(2.6, lambda q: q.stop_all())])
