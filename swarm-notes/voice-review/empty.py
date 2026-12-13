"""An empty recording (the key held, nothing said) after a sure Italian one: is the last
language still remembered? The real model, on the processor."""
import sys
sys.path.insert(0, "hub")
import stt
t = stt.Transcriber("small", "en,it", "cpu")
t.load()
print("running:", t.running, " named:", bool(t._named))
t.last = "it"
if t._named:
    t._named.sure = 0.97  # as after a recording it was sure of
text = t.transcribe(b"\0\0" * stt.RATE * 2)
print("text:", repr(text), " heard:", repr(t.heard), " sure kept on Named:", getattr(t._named, "sure", None), " last:", repr(t.last))
