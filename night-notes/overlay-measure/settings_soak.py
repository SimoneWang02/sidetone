import sys, time
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
import settings as S
sections = [{"name": n, "resettable": True, "changed": False,
             "items": [dict(i, value=S.default(i["key"]) if i["kind"] not in ("heading",) else None) for i in items]}
            for n, items in S.SECTIONS if n != "Voices"]
o = O()
o.send(type="config", hotkeys={"toggle": "Ctrl+Alt+F9", "repeat": "Ctrl+Alt+F9"}, focus_wheel="", mode="dots", **HERE)
o.send(type="state", sessions=[row("alpha", C[0], state="done")], history=[])
o.bounds(); time.sleep(1)
print("duplicate key errors:", [e for e in o.errors if "F9" in (e or "")])
names = [s["name"] for s in sections]
o.send(type="settings", open=True, quiet=True, sections=sections, section=names[0]); o.bounds(); time.sleep(2)
print("start", stats(o.pid), flush=True)
for i in range(1, int(sys.argv[1]) + 1 if len(sys.argv) > 1 else 301):
    o.send(type="settings", open=True, quiet=True, sections=sections, section=names[i % len(names)])
    if i % 3 == 0: o.send(type="settings", open=False)
    time.sleep(0.05)
    if i % int(sys.argv[2] if len(sys.argv) > 2 else 100) == 0:
        o.bounds(); time.sleep(1); print(i, stats(o.pid), "errors", len(o.errors), flush=True)
o.send(type="settings", open=False); time.sleep(8); o.bounds()
print("settled", stats(o.pid), "errors", [e for e in o.errors if "F9" not in (e or "")][:3]); o.quit()
