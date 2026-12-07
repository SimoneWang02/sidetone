import sys, time, os
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
import characters
D = "/mnt/c/Users/simon/AppData/Local/sidetone/characters"
sheets = [overlay._windows_path(f"{D}/{f}") for f in sorted(os.listdir(D)) if f.endswith("b9bb5d5d.png")][:4]
o = O()
def run(label, config, sessions, secs=20):
    o.send(type="config", hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", still=False, **HERE, **{"mode": "dots", **config})
    o.send(type="state", sessions=sessions, history=[], sprite_layout=characters.LAYOUT)
    o.bounds(); time.sleep(4)
    b1 = o.bounds(); a = stats(o.pid); t = time.time(); time.sleep(secs); b2 = o.bounds(); b = stats(o.pid); dt = time.time() - t
    print(f"{label:52s} cpu {100 * (b['cpu_s'] - a['cpu_s']) / dt:6.2f}%  fps {(b2['frames'] - b1['frames']) / dt:6.1f}  pieces {len(b2['pieces'])}", flush=True)
def rows(state, agents=0, sprite=True):
    ag = [[f"a{k}", f"task {k}", "working"] for k in range(agents)]
    return [row("alpha", C[0], state=state, target=True, sprite=sheets[0] if sprite else "", agents=ag),
            row("beta", C[1], state="done", sprite=sheets[1] if sprite else "")]
run("no character, one working", dict(character="none"), rows("working", sprite=False))
run("familiars, both done", dict(character="familiars"), rows("done"))
run("familiars, one working", dict(character="familiars"), rows("working"))
run("familiars + agents on, one working with 2 agents", dict(character="familiars", character_agents=True), rows("working", 2))
run("familiars + agents on, details out (list)", dict(character="familiars", character_agents=True, mode="list"), rows("working", 2))
print("errors", o.errors[:3]); o.quit()
