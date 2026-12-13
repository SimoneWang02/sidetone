"""The real KokoroEngine from copied libraries: after this process's file pages are reclaimed, a line
with or without warm() 1.5 s before it (a prompt, then its reply)."""
import os, sys, time
lab, hubdir, mode = os.path.expanduser("~/sw-voice-lab"), sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(lab, "site")); sys.path.insert(1, hubdir)
import onnxruntime as rt
assert rt.__file__.startswith(lab)
import gpu, tts
real_load = gpu.load
gpu.load = lambda parts=gpu.WHISPER_PARTS, roots=None: real_load(parts, [os.path.join(lab, "site", "nvidia")])
e = tts.KokoroEngine(os.path.join(lab, "model"), 1.0, "af_heart", device="gpu")
e.kokoro = e._main_model(); e.voices = set(e.kokoro.get_voices()); e._pcm("Ready.", "af_heart")
assert e.running == "the graphics card"
cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().split(":", 2)[2].strip()
lines = ["The settings window is open now.", "Committed and pushed.", "Yes, everything is ready for the demo.", "Nice.", "Tests pass, two files changed."]
out = []
for i in range(5):
    fd = os.open(cg + "/memory.reclaim", os.O_WRONLY)
    try: os.write(fd, b"8G swappiness=0")
    except OSError: pass
    os.close(fd)
    if mode == "warm": e.warm()
    time.sleep(1.5)
    a = time.monotonic(); e._pcm(lines[i], "af_heart"); out.append((time.monotonic() - a) * 1000)
print(mode, " ".join(f"{x:.0f}" for x in out), "ms")
