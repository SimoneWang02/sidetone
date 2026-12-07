import sys, time, subprocess
sys.path.insert(0, "/tmp/claude-1000/s/670319608356/scratchpad")
from common import *
SECS = float(sys.argv[1]) if len(sys.argv) > 1 else 30
GPU = r"""
$s = (Get-Counter -Counter '\GPU Engine(pid_%d_*engtype_3D)\Utilization Percentage' -SampleInterval 1 -MaxSamples %d -ErrorAction SilentlyContinue).CounterSamples
if ($s) { "{0:N2}" -f (($s | Measure-Object CookedValue -Sum).Sum / %d) } else { "na" }
"""
o = O()
def run(label, config, sessions):
    o.send(type="config", hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", mode="dots", **HERE, **config)
    o.send(type="state", sessions=sessions, history=[])
    o.bounds(); time.sleep(4)
    a = stats(o.pid); t = time.time()
    n = int(SECS)
    gpu = subprocess.run(["powershell.exe", "-NoProfile", "-Command", GPU % (o.pid, n, n)], capture_output=True, text=True, cwd="/mnt/c/Windows").stdout.strip()
    b = stats(o.pid); dt = time.time() - t
    print(f"{label:46s} cpu {100 * (b['cpu_s'] - a['cpu_s']) / dt:5.2f}% of one core   gpu3d {gpu}%", flush=True)
idle = [row("alpha", C[0], state="done", target=True), row("beta", C[1], state="idle"), row("gamma", C[2], state="done")]
work = [row("alpha", C[0], state="working", target=True), row("beta", C[1], state="idle"), row("gamma", C[2], state="done")]
need = [row("alpha", C[0], state="needs_you", target=True), row("beta", C[1], state="idle"), row("gamma", C[2], state="done")]
base = dict(opaque=False, glass="blur", glass_clear=50, still=False, working_motion="calm")
run("nothing working, glass, motion", base, idle)
run("one working (calm), glass, motion", base, work)
run("one working (lively), glass, motion", {**base, "working_motion": "lively"}, work)
run("one needs you, glass, motion", base, need)
run("one working (calm), glass, still", {**base, "still": True}, work)
run("one working (calm), no glass, motion", {**base, "glass": "none", "glass_clear": 0}, work)
run("nothing working, still", {**base, "still": True}, idle)
print("errors", o.errors[:3]); o.quit()
