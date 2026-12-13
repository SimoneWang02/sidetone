"""Pictures of the settings window refusing a hotkey another key has (swarm/overlay f87fbad).
python3 key_refused_shot.py REPO OUT_DIR   (REPO: a checkout of the branch; run under the pictures lock)

The refusal is made by the branch's own `settings.apply` on a stand-in hub, and the Keys page is
drawn from its `describe`, as the hub would send it; the window and the camera are the branch's,
started as tests/overlay_check.py starts them. Spare hotkeys, so it runs beside the live overlay."""
import json
import os
import queue
import subprocess
import sys
import threading
import time

ROOT, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.makedirs(out, exist_ok=True)
sys.path.insert(0, f"{ROOT}/hub")
import base  # noqa: E402
import overlay  # noqa: E402
import settings as settings_mod  # noqa: E402
import state  # noqa: E402


def win(path):
    return subprocess.run(["wslpath", "-w", path], capture_output=True, text=True).stdout.strip()


class FakeHub:  # as tests/overlay_check.py's, so `describe` draws the same window
    cfg = base.Config(run="", state="", whisper_language="en,it")
    lock = threading.Lock()
    sessions = type("Open", (), {"by_id": {n: type("S", (), {"name": n}) for n in ("sidetone", "api-server", "web-app")}})
    speech = type("Queue", (), {"engine": None})
    _voice_times = {"kokoro:en-us": 0.51, "kokoro:en-gb": 0.54, "kokoro:it": 0.53, "piper:it_IT-paola-medium": 0.37, "zh": 0.64}

    def voices(self):
        return {"choosable": True, "builtin": ["af_heart", "bm_fable", "af_bella", "if_sara"], "custom": [], "pool": list(state.VOICE_POOL),
                "piper": [], "zh": [], "projects": {"sidetone": "af_heart"}}

    def _voice_for(self, s, lang, text=""):
        return settings_mod.in_use(self, lang)[0]


program = overlay.build(f"{ROOT}/overlay/Overlay.cs", lambda line: print(" ", line), overlay.windows_folder() + "-design")
proc = subprocess.Popen([program], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/mnt/c/Windows")
replies = queue.Queue()
threading.Thread(target=lambda: [replies.put(line.decode(errors="replace").strip()) for line in proc.stdout], daemon=True).start()
camera = subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", win(f"{ROOT}/tests/overlay_capture.ps1")],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/mnt/c/Windows")
answers = queue.Queue()
threading.Thread(target=lambda: [answers.put(line.decode(errors="replace").strip()) for line in camera.stdout], daemon=True).start()


def send(**message):
    if message.get("type") == "config":
        message.setdefault("focus_wheel", "")
        message.setdefault("still_lights", False)
    proc.stdin.write((json.dumps(message) + "\n").encode())
    proc.stdin.flush()


def wait(kind, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        try:
            m = json.loads(replies.get(timeout=0.2))
        except (queue.Empty, ValueError):
            continue
        if m.get("type") == kind:
            return m
    return None


def ask(**request):
    camera.stdin.write((json.dumps(request) + "\n").encode())
    camera.stdin.flush()
    try:
        return json.loads(answers.get(timeout=30))
    except (queue.Empty, ValueError):
        return {"ok": False}


def shot(name):
    time.sleep(0.8)
    send(type="bounds")
    b = wait("bounds", 5)
    if not b or "pieces" not in b:
        print(f"  {name}: no pieces in {b}")
        return
    ok = ask(do="window", path=f"{win(out)}\\{name}.png", pieces=b["pieces"], process=b.get("process")).get("ok")
    print(f"  {name}.png", "saved" if ok else "NOT saved")


send(type="config", opaque=True, still=True, mode="dots", hotkeys={"toggle": "Ctrl+Alt+F9"}, monitor=0, corner="bottom-right", offset_x=420, offset_y=260)
send(type="state", history=[], sessions=[dict(name=n, title="", state=st, text="", meta="", color=c, speaking=False, target=False, waiting=0,
                                            context=None, muted=False, mode="") for n, st, c in (("sidetone", "done", state.COLORS[0]),
                                                                                              ("api-server", "working", state.COLORS[1]))])
for name, key, value in (("key-ok", None, None),
                         ("key-refused-mute", "overlay.hotkeys.mute", "Ctrl+Alt+Space"),
                         ("key-refused-deny", "overlay.hotkeys.deny", "Alt+Ctrl+Y"),
                         ("key-refused-talk", "overlay.hotkeys.talk", "Ctrl+Alt+Up")):
    hub = FakeHub()
    if key:
        print(f"  apply {key} = {value}: {settings_mod.apply(hub, key, value)!r}")
    send(type="settings", open=True, quiet=True, sections=settings_mod.describe(hub), section="Keys")
    shot(name)
send(type="settings", open=False)
proc.stdin.close()
try:
    proc.wait(5)
except subprocess.TimeoutExpired:
    proc.kill()
ask(do="quit")
