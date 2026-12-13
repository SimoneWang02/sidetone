"""The settings lines new this morning, in the window: Seen Done (swarm/overlay) and Roll Call (swarm/hub).
python3 settings_lines_shot.py REPO HUB_DIR OUT_DIR  (REPO: the overlay's checkout; HUB_DIR: the hub/ whose settings
are drawn; under the pictures lock). The Overlay page is cut to start at its Marks heading, as overlay_check cuts
it at Character (the window does not scroll there)."""
import json
import os
import queue
import subprocess
import sys
import threading
import time

ROOT, HUB, out = (os.path.abspath(a) for a in sys.argv[1:4])
os.makedirs(out, exist_ok=True)
sys.path.insert(0, HUB)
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


def from_heading(sections, page, key):
    out = []
    for s in sections:
        if s["name"] == page:
            i = next(n for n, item in enumerate(s["items"]) if item["key"] == key)
            s = {**s, "items": s["items"][i:]}
        out.append(s)
    return out


if not wait("ready", 40) or not json.loads(answers.get(timeout=60)).get("ready"):
    print("  !! the overlay or the camera did not start")
send(type="config", opaque=True, still=True, mode="dots", hotkeys={"toggle": "Ctrl+Alt+F9"}, monitor=0, corner="bottom-right", offset_x=420, offset_y=260)
send(type="state", history=[], sessions=[dict(name="sidetone", title="", state="done", text="", meta="", color=state.COLORS[0], speaking=False,
                                            target=True, waiting=0, context=None, muted=False, mode="")])  # the window's bounds need a bar
hub = FakeHub()
keys = [i["key"] for s in settings_mod.describe(hub) for i in s["items"]]
if "overlay.seen_done" in keys:
    send(type="settings", open=True, quiet=True, sections=from_heading(settings_mod.describe(hub), "Overlay", "heading.overlay.marks"), section="Overlay")
    shot("settings-marks")
    hub.cfg.overlay["settle_seen"] = False  # as settings.apply stores it; the stand-in hub has no overlay to place
    send(type="settings", open=True, quiet=True, sections=from_heading(settings_mod.describe(hub), "Overlay", "heading.overlay.marks"), section="Overlay")
    shot("settings-marks-settle-off")
if "roll_call" in str(keys):
    send(type="settings", open=True, quiet=True, sections=settings_mod.describe(FakeHub()), section="Keys")
    shot("settings-keys")
send(type="settings", open=False)
proc.stdin.close()
try:
    proc.wait(5)
except subprocess.TimeoutExpired:
    proc.kill()
ask(do="quit")
