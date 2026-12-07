import sys, time, os
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
import characters
N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
D = "/mnt/c/Users/simon/AppData/Local/sidetone/characters"
sheets = [overlay._windows_path(f"{D}/{f}") for f in sorted(os.listdir(D)) if f.endswith("b9bb5d5d.png")][:4]
o = O()
base = dict(hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", **HERE, character="familiars", character_agents=True, still=False)
o.send(type="config", mode="dots", **base)
def rows(i):
    agents = [[f"a{i}-{k}", f"task {k}", "working" if k % 2 else "done"] for k in range(i % 4)]
    return [row("alpha", C[0], state="working", target=True, sprite=sheets[i % len(sheets)], agents=agents, agents_more=i % 3),
            row("beta", C[1], state="done", sprite=sheets[(i + 1) % len(sheets)]), row(f"tmp{i}", C[2 + i % 3], sprite=sheets[(i + 2) % len(sheets)])]
o.send(type="state", sessions=rows(0), history=[], sprite_layout=characters.LAYOUT); o.bounds(); time.sleep(2)
print("sheets", len(sheets), "start", stats(o.pid), flush=True)
modes, layouts, corners = ["dots", "list", "focus"], ["bar", "island"], ["bottom-right", "top-left", "bottom-left", "top-right"]
for i in range(1, N + 1):
    o.send(type="state", sessions=rows(i), history=[dict(ago="", name="alpha", color=C[0], text=f"l{i}", tokens="", kind="done", missed=False)], sprite_layout=characters.LAYOUT)
    o.send(type="flash", state="done", name="alpha", text=f"Said {i}", seconds=0.2)
    if i % 10 == 0: o.send(type="config", mode=modes[i // 10 % 3], layout=layouts[i // 30 % 2], corner=corners[i // 20 % 4], glass=["blur", "none"][i // 40 % 2], size=[100, 125, 90][i // 10 % 3], **{k: v for k, v in base.items() if k != "corner"})
    if i % 7 == 0: o.send(type="peek", on=True, over="alpha")
    if i % 7 == 3: o.send(type="peek", on=False)
    time.sleep(0.15)
    if i % 150 == 0:
        o.bounds(); print(i, stats(o.pid), "errors", len(o.errors), o.errors[:2], flush=True)
o.send(type="config", mode="dots", layout="bar", corner="bottom-right", size=100, **{k: v for k, v in base.items() if k != "corner"})
o.send(type="state", sessions=rows(0)[:2], history=[]); time.sleep(10); o.bounds()
print("settled", stats(o.pid), "errors", o.errors[:3], flush=True); o.quit()
