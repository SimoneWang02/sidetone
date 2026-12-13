"""The night's own pictures and measurements of the overlay (swarm/overlay, 2026-12-13).

Run: flock ~/personal/sidetone-swarm/overlay-pictures.lock python3 swarm-notes/probe.py OUT_DIR WHAT...
WHAT: focus | many | waiting | keys | rate. It borrows the start of tests/overlay_check.py (its
own overlay, the camera, the made-up sessions) and then shows its own views.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = f"{ROOT}/tests/overlay_check.py"
WHAT = sys.argv[2:]
sys.argv = sys.argv[:2]
head = open(CHECK).read().split('\nsend(type="config", opaque=True, still=True, mode="dots", hotkeys=KEYS, **HERE)\n')[0]
globals()["__file__"] = CHECK  # it finds the overlay's source from its own place
exec(compile(head, CHECK, "exec"), globals())

BASE = dict(opaque=True, still=True, hotkeys=KEYS)
REQUEST = dict(type="request", name="web-app", color=COLORS[2], text="wants to: Push to the remote", detail="git push origin main",
               keys="Ctrl+Alt+Y allow    Ctrl+Alt+N deny", hints=[["Ctrl+Alt+Y", "allow", ""], ["Ctrl+Alt+N", "deny", ""]], more=0)
BANNER = dict(type="banner", icon="muted", text="Voice is muted", hint="Ctrl+Alt+M turns it on")
NOTES = [dict(ago="", name="notes", color=COLORS[4], text=f"Note {i} is filed under the right heading now.", tokens="", kind="done", missed=False) for i in range(4)]


def area():
    """The work area's top and bottom in pixels and the pixels in one unit, read off the bar itself."""
    send(type="config", mode="dots", monitor=0, corner="top-right", offset_x=420, offset_y=0, **BASE)
    send(type="state", sessions=sessions(), history=HISTORY)
    time.sleep(0.8)
    top = bounds()
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=0, **BASE)
    time.sleep(0.8)
    low = bounds()
    return top["y"], low["y"] + low["h"], top["w"] / 52


def cpu(pid):
    """Seconds of processor time the overlay has used so far."""
    said = subprocess.run(["powershell.exe", "-NoProfile", "-Command", f"(Get-Process -Id {pid}).TotalProcessorTime.TotalSeconds"],
                          capture_output=True, text=True, cwd="/mnt/c/Windows", timeout=30).stdout.strip()
    return float(said.replace(",", "."))


def rate(name, seconds=10):
    """Frames a second and the share of one core, over `seconds`."""
    time.sleep(1.5)  # whatever the change set moving has come to rest
    a = bounds()
    began, used = time.time(), cpu(a["process"])
    time.sleep(seconds)
    b = bounds()
    took, spent = time.time() - began, cpu(b["process"]) - used
    print(f"  {name}: {(b['frames'] - a['frames']) / (b['clock'] - a['clock']):.1f} frames a second, {100 * spent / took:.1f}% of a core"
          f"   (load {open('/proc/loadavg').read().split()[0]})")


if "focus" in WHAT:
    top, bottom, px = area()
    print(f"  work area {top}..{bottom} px, {px} px a unit")
    # 1. The row level with its light, the card over it, at other sizes.
    for size in (150, 75, 100):
        send(type="config", mode="focus", monitor=0, corner="bottom-right", offset_x=420, offset_y=8, size=size, **BASE)
        send(type="state", sessions=sessions(focus="notes"), history=HISTORY + NOTES)
        shot(f"p-focus-low-{size}", 1.0)
    # 2. A bar at the top whose last light is by the screen's end: the card over the row.
    low = round((bottom - top) / px) - (5 * 44 + 8) - 8
    send(type="config", mode="focus", monitor=0, corner="top-right", offset_x=420, offset_y=low, size=100, **BASE)
    send(type="state", sessions=sessions(focus="notes"), history=HISTORY + NOTES)
    shot("p-focus-top-up", 1.0)
    send(**BANNER)
    shot("p-focus-top-up-banner", 0.8)
    send(type="banner", text=None)
    send(**REQUEST)
    shot("p-focus-top-up-request", 0.8)
    send(type="request")
    send(type="state", sessions=sessions(focus="web-app"), history=HISTORY)  # one with figures in its card
    shot("p-focus-top-up-card", 0.8)
    send(**BANNER)
    shot("p-focus-top-up-card-banner", 0.8)
    send(type="banner", text=None)
    # 3. A bar at the bottom whose first light is selected: the card under the row.
    send(type="config", mode="focus", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, **BASE)
    send(type="state", sessions=sessions(focus="sidetone"), history=HISTORY)
    shot("p-focus-bottom-down", 1.0)
    send(**BANNER)
    shot("p-focus-bottom-down-banner", 0.8)
    send(type="banner", text=None)
    send(**REQUEST)
    shot("p-focus-bottom-down-request", 0.8)
    send(type="request")
    send(type="state", sessions=sessions(focus="sidetone"), history=HISTORY, muted=True)
    shot("p-focus-bottom-down-muted", 0.8)
    send(type="state", sessions=sessions(focus="sidetone"), history=HISTORY, muted=False)
    # The same at the top (as before the change: the usual order), to compare.
    send(type="config", mode="focus", monitor=0, corner="top-right", offset_x=420, offset_y=260, **BASE)
    send(**BANNER)
    shot("p-focus-top-down-banner", 0.8)
    send(type="banner", text=None)

MORE = ("billing search mobile-app docs-site auth infra design-system analytics payments onboarding ml-models "
        "cli scheduler inbox landing-page").split()
DOING = [("working", "Reading the code", "40s"), ("done", "Done, ready for review.", ""), ("idle", "", ""),
         ("working", "Running the tests", "2m"), ("needs_you", "asks: May I run the migration?", ""), ("failed", "error: the build failed", "")]


def crowd(n, focus="api-server", waiting=None, speaking=None):
    """Twenty sessions as tests/overlay_check.py makes them."""
    rows = sessions(speaking, focus=focus, waiting=waiting)
    for i in range(len(rows), n):
        doing, text, meta = DOING[i % len(DOING)]
        name = MORE[(i - 5) % len(MORE)]
        rows.append(dict(name=name, title="", state=doing, text=text, meta=meta, speaking=False, target=name == focus,
                         waiting=(waiting or {}).get(name, 0), context=None, color=state.COLORS[i % len(state.COLORS)]))
    return rows[:n]


if "many" in WHAT:
    top, bottom, px = area()
    laptop = max(0, round((bottom - top) / px) - 4 - 620)  # the room a 768 px laptop has, as in overlay_check
    for corner in ("bottom-right", "top-right"):
        at = laptop if corner == "bottom-right" else 0
        send(type="config", mode="focus", monitor=0, corner=corner, offset_x=420, offset_y=at, size=100, **BASE)
        for focus in ("sidetone", "auth", "landing-page"):  # the first, the eleventh, the last
            send(type="state", sessions=crowd(20, focus), history=HISTORY)
            shot(f"p-many-{corner}-focus-{focus}", 1.0)
        send(**REQUEST)
        for focus in ("sidetone", "landing-page"):
            send(type="state", sessions=crowd(20, focus), history=HISTORY)
            shot(f"p-many-{corner}-focus-{focus}-request", 1.0)
        send(type="request")
    # The number inside small lights, and "9+" there.
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=laptop, size=100, **BASE)
    send(type="state", sessions=crowd(20, waiting={"api-server": 3, "billing": 12, "docs-site": 1}), history=HISTORY)
    shot("p-many-waiting", 1.0)

if "waiting" in WHAT:
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, size=100, **BASE)
    send(type="state", sessions=sessions(waiting={"api-server": 12}), history=HISTORY)
    shot("p-waiting-nine-plus-inside", 1.0)
    send(type="state", sessions=sessions(waiting={"api-server": 9}), history=HISTORY)
    shot("p-waiting-nine-inside", 0.8)
    # The working session speaks while words wait for it: its bars take the middle.
    send(type="flash", state="working", name="api-server", text=SAID, seconds=6)
    send(type="state", sessions=sessions("api-server", waiting={"api-server": 2}), history=HISTORY)
    send(type="wave", name="api-server", levels=voice(8), step=0.04, delay=0.0)
    shot("p-waiting-while-speaking", 1.2)
    send(type="state", sessions=sessions(waiting={"api-server": 2}), history=HISTORY)
    send(type="flash", name="api-server", text="", seconds=0)
    # Reduce Motion with words waiting inside the still circle.
    send(type="config", mode="dots", still_lights=True)
    shot("p-waiting-still", 0.8)
    send(type="config", mode="dots", still_lights=False, size=150)
    shot("p-waiting-150", 0.8)
    send(type="config", mode="dots", size=75)
    shot("p-waiting-75", 0.8)

if "edges" in WHAT:
    # The room over and under the card (swarm-notes/measure.py reads it off the pictures), and
    # whether the card's side holds while the row nears the screen's end one pixel at a time.
    top, bottom, px = area()
    for corner in ("bottom-right", "top-right"):
        send(type="config", mode="focus", monitor=0, corner=corner, offset_x=420, offset_y=260, size=100, **BASE)
        send(type="state", sessions=sessions(focus="sidetone"), history=HISTORY)
        shot(f"p-edges-{corner}-under", 1.0)
        send(**BANNER)
        shot(f"p-edges-{corner}-under-banner", 0.8)
        send(type="banner", text=None)
    for corner, at in (("bottom-right", 8), ("top-right", round((bottom - top) / px) - (5 * 44 + 8) - 8)):
        send(type="config", mode="focus", monitor=0, corner=corner, offset_x=420, offset_y=at, size=100, **BASE)
        send(type="state", sessions=sessions(focus="web-app" if corner == "bottom-right" else "notes"), history=HISTORY + NOTES)
        shot(f"p-edges-{corner}-over", 1.0)
        send(**BANNER)
        shot(f"p-edges-{corner}-over-banner", 0.8)
        send(type="banner", text=None)
    # web-app's card is 177 tall under its row: from room to spare to none, a pixel at a time,
    # the state sent three times at each place. The card may change sides once on the way.
    sides, flips = [], 0
    for offset in range(140, 100, -1):
        send(type="config", mode="focus", monitor=0, corner="bottom-right", offset_x=420, offset_y=offset, size=100, **BASE)
        seen = []
        for _ in range(3):
            send(type="state", sessions=sessions(focus="web-app"), history=HISTORY)
            time.sleep(0.25)
            b = bounds()
            seen.append(b["pieces"][1][1] < b["y"] + 2 * 44 * px - 20)  # the details begin above web-app's light: the card is over the row
        if len(set(seen)) > 1:
            flips += 1
        sides.append(seen[-1])
    changes = sum(a != b for a, b in zip(sides, sides[1:]))
    print(f"  edges: card over the row at {sum(sides)} of {len(sides)} places, changed sides {changes} time(s) on the way, "
          f"unsteady at {flips} place(s): " + ("steady" if flips == 0 and changes <= 1 else "!! THE CARD GOES BACK AND FORTH"))

if "seen" in WHAT:  # Seen Done = Firmer where it meets the other looks (2026-12-13, the morning)
    def seen(rows, context=None):
        for row in rows:
            row["seen"] = row["state"] == "done" and row["name"] != "data-pipeline"  # one done stays new
            row["context"] = (context or {}).get(row["name"], row.get("context"))
        return rows

    def five(**more):
        rows = sessions(**more)
        for row, doing in zip(rows, ("done", "done", "working", "done", "needs_you")):
            row["state"] = doing
        return seen(rows)

    HERE5 = dict(monitor=0, corner="bottom-right", offset_x=420, offset_y=200)
    for firm in ("thin", "firmer"):
        base = dict(seen_done=firm, **BASE)
        send(type="config", mode="dots", size=100, still_lights=False, layout="bar", **HERE5, **base)
        send(type="state", sessions=five(), history=HISTORY)
        shot(f"s-{firm}", 0.8)
        send(type="state", sessions=five(waiting={"sidetone": 2, "api-server": 12}, muted=("sidetone", "api-server")), history=HISTORY)
        shot(f"s-{firm}-waiting-muted", 3.0)
        send(type="state", sessions=seen(five(), {"sidetone": 45, "api-server": 92}), history=HISTORY)
        shot(f"s-{firm}-context", 1.2)
        send(type="config", mode="dots", still_lights=True, **HERE5, **base)
        send(type="state", sessions=five(), history=HISTORY)
        shot(f"s-{firm}-reduce-motion", 0.8)
        send(type="config", mode="dots", still_lights=False, done_color="#F2F2F2", glass_color="#3A2E48", **HERE5, **base)
        shot(f"s-{firm}-pale-done-color", 0.8)
        send(type="config", mode="dots", done_color="#1B5E20", glass_color="#101418", **HERE5, **base)
        shot(f"s-{firm}-dark-done-color", 0.8)
        send(type="config", mode="dots", done_color=overlay.DEFAULTS["done_color"], glass_color=overlay.DEFAULTS["glass_color"], **HERE5, **base)
        for size in (75, 150):
            send(type="config", mode="dots", size=size, **HERE5, **base)
            shot(f"s-{firm}-size-{size}", 0.8)
        send(type="config", mode="focus", size=100, **HERE5, **base)
        send(type="state", sessions=five(focus="sidetone"), history=HISTORY)
        shot(f"s-{firm}-selected", 1.0)
        send(type="config", mode="dots", layout="island", **HERE5, **base)
        shot(f"s-{firm}-island", 1.2)
        send(type="config", mode="dots", layout="bar", **HERE5, **base)
        send(type="state", sessions=seen(crowd(20)), history=HISTORY)
        shot(f"s-{firm}-twenty", 1.0)
    send(type="config", seen_done="thin")

if "still" in WHAT:  # Reduce Motion with working_motion lively: nothing moves, so nothing should be drawn
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, opaque=True, still=True, still_lights=True, working_motion="lively", hotkeys=KEYS)
    send(type="state", sessions=sessions(), history=HISTORY)
    for _ in range(3):
        rate("Reduce Motion and working_motion lively", 6)

if "rate20" in WHAT:  # twenty sessions: seven at work, three that need you
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, opaque=True, still=False, still_lights=False, hotkeys=KEYS)
    send(type="state", sessions=crowd(20), history=HISTORY)
    rate("twenty sessions, bar only", 15)
    send(type="mode", mode="list")
    rate("twenty sessions, All Sessions out", 15)
    # What the hub does while sessions work: the rows again each second (a time or a figure moved on).
    began, a = time.time(), bounds()
    used = cpu(a["process"])
    for i in range(15):
        send(type="state", sessions=[dict(r, meta=f"{40 + i}s") if r["state"] == "working" else r for r in crowd(20)], history=HISTORY)
        time.sleep(1)
    print(f"  twenty sessions, All Sessions out, the rows sent again each second: {100 * (cpu(a['process']) - used) / (time.time() - began):.1f}% of a core"
          f"   (load {open('/proc/loadavg').read().split()[0]})")
    send(type="mode", mode="dots")

if "lines" in WHAT:  # what swarm-notes/lines.py counts from the hub: seven state lines a second, one row's words new in each
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, opaque=True, still=False, still_lights=False, hotkeys=KEYS)
    for view in ("dots", "list"):
        send(type="mode", mode=view)
        send(type="state", sessions=crowd(20), history=HISTORY)
        time.sleep(4)  # the details have come out
        for a_second in (0, 7, 0, 7):
            began, a = time.time(), bounds()
            used, sent = cpu(a["process"]), 0
            while time.time() - began < 20:
                if a_second:
                    rows = crowd(20)
                    working = [r for r in rows if r["state"] == "working"]
                    working[sent % len(working)]["text"] = f"Running pytest tests/test_{sent}.py"
                    send(type="state", sessions=rows, history=HISTORY)
                    sent += 1
                time.sleep(1 / a_second if a_second else 1)
            print(f"  twenty sessions, {view}, {a_second} state lines a second: {100 * (cpu(a['process']) - used) / (time.time() - began):.1f}% of a core"
                  f"   (load {open('/proc/loadavg').read().split()[0]})")
    send(type="mode", mode="dots")

if "start" in WHAT:  # from starting the program to its "ready", five times, beside the one already running
    import json as _json
    for _ in range(5):
        began = time.time()
        other = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/mnt/c/Windows")
        line = other.stdout.readline()
        took = time.time() - began
        other.stdin.close()
        other.wait(5)
        print(f"  start: {_json.loads(line).get('type')} after {took:.2f} s   (load {open('/proc/loadavg').read().split()[0]})")

if "rate" in WHAT:
    send(type="config", mode="dots", monitor=0, corner="bottom-right", offset_x=420, offset_y=260, opaque=True, still=False, still_lights=False, hotkeys=KEYS)
    idle = [dict(r, state="done" if r["state"] != "idle" else "idle") for r in sessions()]
    send(type="state", sessions=idle, history=HISTORY)
    rate("nothing moves (four done, one idle)")
    send(type="state", sessions=sessions(), history=HISTORY)
    rate("one works, one needs you")
    send(type="config", still=True, still_lights=True)
    rate("the same with Reduce Motion")
    send(type="config", still=True, still_lights=True, working_motion="lively")
    rate("Reduce Motion and working_motion lively")
    send(type="config", still=False, still_lights=False, working_motion="lively")
    rate("working_motion lively")
    send(type="config", still=False, still_lights=False, working_motion="calm")
    send(type="state", sessions=sessions("api-server"), history=HISTORY)
    send(type="flash", state="done", name="api-server", text=SAID, seconds=20)
    send(type="wave", name="api-server", levels=voice(20), step=0.04, delay=0.0)
    rate("one speaks, bubble out")

time.sleep(0.3)
proc.stdin.close()
try:
    proc.wait(5)
except subprocess.TimeoutExpired:
    proc.kill()
ask(timeout=1, do="quit")
try:
    camera.wait(5)
except subprocess.TimeoutExpired:
    camera.kill()
