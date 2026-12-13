"""The warm-up pass against a key let go early, a second recording and the unload timer: a model
whose every pass takes 0.3 s and notes when it ran. Run from the scratch copy of swarm/voice."""
import sys, threading, time, types, unittest.mock
sys.path.insert(0, "hub")
import stt

spans, lock_held = [], threading.Lock()

def transcribe(audio, **options):
    overlapped = not lock_held.acquire(blocking=False)
    started = time.monotonic()
    time.sleep(0.3)
    spans.append(("warm" if options.get("vad_filter") is False else "words", round(started - t0, 2), round(time.monotonic() - t0, 2), "OVERLAP" if overlapped else ""))
    if not overlapped:
        lock_held.release()
    return iter([]), types.SimpleNamespace(language="en")

def model(name, device, compute_type):
    time.sleep(0.2)  # the load itself
    return types.SimpleNamespace(model=None, transcribe=transcribe)

pcm = b"\0\0" * stt.RATE
with unittest.mock.patch("faster_whisper.WhisperModel", model), unittest.mock.patch.object(stt, "gpu_ready", lambda roots=None: ""):
    t = stt.Transcriber("small", "en", "auto")
    t0 = time.monotonic()
    threading.Thread(target=t.load).start()          # the key goes down
    time.sleep(0.25)                                   # let go while the warm-up pass runs
    a = threading.Thread(target=t.transcribe, args=(pcm,)); a.start()
    time.sleep(0.05)
    b = threading.Thread(target=t.transcribe, args=(pcm,)); b.start()   # a second recording at once
    time.sleep(0.05)
    u = threading.Thread(target=t.unload); u.start()   # and the unload timer fires
    for th in (a, b, u):
        th.join(5)
    print("alive:", [th.is_alive() for th in (a, b, u)], " model after:", t._model)
    for s in spans:
        print(" ", *s)
