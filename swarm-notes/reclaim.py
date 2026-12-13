"""Kokoro on the card from copied libraries; time lines before and after this process's file pages are reclaimed."""
import json, os, sys, time
lab, hubdir = os.path.expanduser("~/sw-voice-lab"), sys.argv[1]
sys.path.insert(0, os.path.join(lab, "site")); sys.path.insert(1, hubdir)
import onnxruntime as rt
assert rt.__file__.startswith(lab), rt.__file__
import gpu
assert not gpu.load(gpu.VOICE_PARTS, [os.path.join(lab, "site", "nvidia")])
from kokoro_onnx import Kokoro
rt.set_default_logger_severity(3)
o = rt.SessionOptions(); o.log_severity_level = 3
s = rt.InferenceSession(f"{lab}/model/kokoro-v1.0.onnx", sess_options=o, providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
assert s.get_providers()[0] == "CUDAExecutionProvider"
k = Kokoro.from_session(s, f"{lab}/model/voices-v1.0.bin")
cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().split(":", 2)[2].strip()
def stat():
    m = dict(l.split() for l in open(cg + "/memory.stat")); f = open("/proc/self/stat").read().split(")")[1].split()
    return int(m["file"]) // 2**20, int(f[9])  # file MB charged here, major faults
def make(text):
    a, (f0, m0) = time.monotonic(), stat(); k.create(text, voice="af_heart", speed=1.0, lang="en-us"); f1, m1 = stat()
    return f"{(time.monotonic() - a) * 1000:4.0f} ms (major faults +{m1 - m0}, file {f1} MB)"
mode = sys.argv[2]
lines = ["Ready.", "Tests pass.", "Done, committed and pushed.", "The settings window is open now.", "Nice."]
for t in lines[:3]: print("warm   ", make(t))
for rnd in range(3):
    if mode == "reclaim":
        fd = os.open(cg + "/memory.reclaim", os.O_WRONLY)
        try: os.write(fd, b"8G swappiness=0")
        except OSError: pass  # less than asked could be reclaimed
        os.close(fd)
    else:
        time.sleep(1)
    print(f"{mode:7s}", stat(), "->", make(lines[3 + rnd % 2]), "| next", make("Okay."))
