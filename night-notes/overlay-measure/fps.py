import sys, time
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 20
o = O()
def run(label, config, sessions):
    o.send(type="config", hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", mode="dots", **HERE, **config)
    o.send(type="state", sessions=sessions, history=[])
    o.bounds(); time.sleep(3)
    b1 = o.bounds(); a = stats(o.pid); t = time.time()
    time.sleep(SECS)
    b2 = o.bounds(); b = stats(o.pid); dt = time.time() - t
    print(f"{label:40s} cpu {100 * (b['cpu_s'] - a['cpu_s']) / dt:5.2f}%  fps {(b2['frames'] - b1['frames']) / dt:6.1f}", flush=True)
idle = [row("alpha", C[0], state="done", target=True), row("beta", C[1], state="idle"), row("gamma", C[2], state="done")]
work = [row("alpha", C[0], state="working", target=True), row("beta", C[1], state="idle"), row("gamma", C[2], state="done")]
base = dict(opaque=False, glass="blur", glass_clear=50, still=False, working_motion="calm")
for k in sys.argv[2:]:
    pass
run("nothing working", base, idle)
run("one working (calm)", base, work)
print("errors", o.errors[:3]); o.quit()
