import sys, time
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
EVERY = int(sys.argv[2]) if len(sys.argv) > 2 else 100
o = O()
o.send(type="config", opaque=False, still=False, mode="dots", hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", **HERE)
stable = [row("alpha", C[0], target=True), row("beta", C[1], state="done")]
o.send(type="state", sessions=stable, history=[]); o.bounds(); time.sleep(2)
print("start", stats(o.pid), flush=True)
t0 = time.time()
for i in range(1, N + 1):
    name = f"tmp{i}"
    states = ["working", "needs_you", "done", "failed", "idle"]
    rows = stable + [row(name, C[(i % (len(C) - 2)) + 2], state=states[i % 5], agents=[[f"a{i}", "look", "working"]] if i % 3 == 0 else [], waiting=i % 4, context=i % 100)]
    hist = [dict(ago="", name=name, color=rows[-1]["color"], text=f"line {i}", tokens="", kind="done", missed=bool(i % 2))]
    o.send(type="state", sessions=rows, history=hist)
    o.send(type="flash", state="done", name=name, text=f"Said {i}", seconds=0.3)
    o.send(type="wave", name=name, levels=[0.3, 0.7, 0.5] * 5, step=0.04, delay=0)
    if i % 4 == 0:
        o.send(type="request", name=name, color=rows[-1]["color"], text="wants to: run ls", detail="ls", hints=[["Ctrl+Alt+Y", "allow", ""]], more=0, keys="")
    if i % 4 == 2: o.send(type="request")
    if i % 5 == 0: o.send(type="talk", state="listening", name="alpha")
    if i % 5 == 1: o.send(type="talk", state="sent", name="alpha", text="hi")
    if i % 5 == 3: o.send(type="talk", state="")
    if i % 7 == 0: o.send(type="peek", on=True, over=name)
    if i % 7 == 3: o.send(type="peek", on=False)
    if i % 11 == 0: o.send(type="banner", text="Banner", seconds=0.2)
    time.sleep(0.12)
    o.send(type="state", sessions=stable, history=[])  # it goes away
    time.sleep(0.08)
    if i % EVERY == 0:
        o.bounds()
        print(i, round(time.time() - t0), stats(o.pid), "errors", len(o.errors), flush=True)
o.send(type="request"); o.send(type="talk", state=""); o.send(type="peek", on=False)
time.sleep(10); o.bounds()
print("settled", stats(o.pid), "errors", o.errors[:5], flush=True)
o.quit()
