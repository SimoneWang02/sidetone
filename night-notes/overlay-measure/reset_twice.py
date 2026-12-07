"""Reset's second press: an older ask's 4 s timer must not end a newer ask. Private overlay only."""
import sys, time
sys.path.insert(0, "/home/WangoNYU/personal/sidetone-night/night-overlay/night-notes/overlay-measure")
from common import *
import settings as S
sections = [{"name": n, "resettable": True, "changed": n == "Colors",
             "items": [dict(i, value=S.default(i["key"]) if i["kind"] not in ("heading",) else None) for i in items]}
            for n, items in S.SECTIONS if n != "Voices"]
o = O()
o.send(type="config", focus_wheel="", mode="dots", **HERE)
o.send(type="state", sessions=[row("alpha", C[0], state="done")], history=[])
def show(click=None):
    m = dict(type="settings", open=True, quiet=True, sections=sections, section="Colors")
    if click: m["click"] = click
    o.send(**m)
def got(timeout=0.6):
    m = o.wait("setting", timeout)
    return (m.get("key"), m.get("value")) if m else None
show(); time.sleep(1.5)
at = None
if len(sys.argv) > 2:
    at = [float(sys.argv[1]), float(sys.argv[2])]
else:
    for y in range(300, 557, 6):
        for x in range(190, 340, 15):
            show([x, y]); show([x, y])
            if got(0.25) == ("reset", "Colors"):
                at = [x + 10, y + 3]; break
        if at: break
print("reset button at", at, flush=True)
if not at: o.quit(); raise SystemExit(1)
time.sleep(5)  # the probe's own asks run out
while got(0.2): pass
t0 = time.time()
show(at); r1 = got(0.5)                       # asks; its timer ends at 4 s
time.sleep(max(0, 1.0 - (time.time() - t0))); show(at); r2 = got(0.5)   # resets
time.sleep(max(0, 2.0 - (time.time() - t0))); show(at); r3 = got(0.5)   # asks again: 4 s of its own, to 6 s
time.sleep(max(0, 4.6 - (time.time() - t0))); show(at); r4 = got(0.8)   # within the second ask's 4 s
print("first", r1, "second", r2, "third", r3, "fourth (at 4.6 s)", r4)
print("PASS" if (r1, r2, r3, r4) == (None, ("reset", "Colors"), None, ("reset", "Colors")) else "FAIL: the first ask's timer ended the second ask")
o.quit()
