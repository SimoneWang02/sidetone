"""Seen Done (swarm/overlay c55db82) at one and twenty sessions, Thin Green and Firmer, closed and open.
python3 seen_shot.py REPO OUT_DIR   (REPO: a checkout of the branch; run under the pictures lock)

Opaque pictures of the overlay's own windows, started as tests/overlay_check.py starts them; twenty
sessions in a laptop's 620 units of room, as its many-20 view, so the bar is drawn smaller."""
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


def ask(timeout=30, **request):
    if request:
        camera.stdin.write((json.dumps(request) + "\n").encode())
        camera.stdin.flush()
    try:
        return json.loads(answers.get(timeout=timeout))
    except (queue.Empty, ValueError):
        return {"ok": False}


def shot(name):
    time.sleep(0.9)
    send(type="bounds")
    b = wait("bounds", 5)
    if not b or "pieces" not in b:
        print(f"  {name}: no pieces in {b}")
        return
    ok = ask(do="window", path=f"{win(out)}\\{name}.png", pieces=b["pieces"], process=b.get("process")).get("ok")
    print(f"  {name}.png", "saved" if ok else "NOT saved", b["pieces"])


def area():
    script = ("Add-Type -Namespace Dpi -Name Win -MemberDefinition '[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();'; "
              "[void][Dpi.Win]::SetProcessDPIAware(); Add-Type -AssemblyName System.Windows.Forms, System.Drawing; "
              "$a = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea; $g = [System.Drawing.Graphics]::FromHwnd([IntPtr]::Zero); "
              "\"$($a.Top) $($a.Bottom) $($g.DpiX)\"")
    top, bottom, dpi = subprocess.run(["powershell.exe", "-NoProfile", "-Command", script], capture_output=True, text=True,
                                      cwd="/mnt/c/Windows", timeout=30).stdout.split()[:3]
    return int(bottom) - int(top), float(dpi) / 96


NAMES = ("sidetone api-server web-app data-pipeline notes billing search mobile-app docs-site auth infra design-system "
         "analytics payments onboarding ml-models cli scheduler inbox landing-page").split()
DOING = [("done", "Pushed, all up to date.", True), ("working", "Running the tests", False), ("idle", "", False),
         ("done", "Done, ready for review.", True), ("needs_you", "asks: May I run the migration?", False),
         ("done", "The export runs at two now.", False), ("failed", "error: the build failed", False)]


def rows(n):
    out = []
    for i in range(n):
        st, text, seen = DOING[i % len(DOING)]
        out.append(dict(name=NAMES[i], title="", state=st, text=text, meta="", color=state.COLORS[i % len(state.COLORS)], speaking=False,
                        target=i == 1, waiting=0, context=None, muted=False, mode="", seen=seen))
    return out


if not wait("ready", 40) or not ask(timeout=60).get("ready"):
    print("  !! the overlay or the camera did not start")
HERE = dict(monitor=0, corner="bottom-right", offset_x=420, offset_y=260)
room, scale = area()
LAPTOP = dict(HERE, offset_y=max(0, round(room / scale) - 4 - 620))
for n, where in ((1, HERE), (20, LAPTOP)):
    for kind in ("thin", "firmer"):
        send(type="config", opaque=True, still=True, mode="dots", hotkeys={"toggle": "Ctrl+Alt+F9"}, seen_done=kind, **where)
        send(type="state", history=[], sessions=rows(n))
        shot(f"seen-{n}-{kind}")
        send(type="peek", on=True)
        shot(f"seen-{n}-{kind}-open")
        send(type="peek", on=False)
proc.stdin.close()
try:
    proc.wait(5)
except subprocess.TimeoutExpired:
    proc.kill()
ask(do="quit")
