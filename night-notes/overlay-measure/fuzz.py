"""Private overlay fuzz driver: starts its own overlay (never the live one), sends odd messages."""
import json, os, queue, subprocess, sys, threading, time
ROOT = "/home/WangoNYU/personal/sidetone-night/night-overlay"
sys.path.insert(0, f"{ROOT}/hub")
sys.path.insert(0, f"{ROOT}/tests")
import overlay, state

command = overlay.command(f"{ROOT}/overlay/overlay.ps1", lambda l: print(" ", l))
proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/mnt/c/Windows")
replies = queue.Queue()
threading.Thread(target=lambda: [replies.put(l.decode(errors="replace").strip()) for l in proc.stdout], daemon=True).start()

def send(raw=None, **m):
    line = raw if raw is not None else json.dumps(m)
    proc.stdin.write((line + "\n").encode()); proc.stdin.flush()

def drain(kind=None, timeout=5):
    errs, got = [], None
    end = time.time() + timeout
    while time.time() < end:
        try: line = replies.get(timeout=0.1)
        except queue.Empty:
            if kind is None: continue
            if proc.poll() is not None: errs.append("PROCESS EXITED"); break
            continue
        try: m = json.loads(line)
        except ValueError: errs.append("unparsable: " + line[:200]); continue
        if m.get("type") == "error": errs.append(m.get("message"))
        if kind and m.get("type") == kind: got = m; break
    return errs, got

def check(label, settle=0.6):
    time.sleep(settle)
    send(type="bounds")
    errs, got = drain("bounds", 8)
    alive = got is not None
    print(f"[{'OK ' if alive and not errs else 'ERR'}] {label}: alive={alive} errors={errs[:4]}{' ...' if len(errs) > 4 else ''}", flush=True)
    return errs, alive

C = state.COLORS
def row(name="alpha", **kw):
    r = dict(name=name, color=C[0], state="working", title="t", text="hello", meta="", details=[["Context", "7%", 0.07, ""]],
             context=50, waiting=0, speaking=False, target=False, muted=False, mode="", synth=True, sprite="", agents=[], agents_more=0)
    r.update(kw); return r
def two(**kw):
    return [row("alpha", target=True, **kw), dict(row("beta"), color=C[1])]

if drain("ready", 60)[1] is None: print("no ready"); proc.kill(); sys.exit(1)
HERE = dict(monitor=0, corner="bottom-right", offset_x=420, offset_y=260)
send(type="config", opaque=True, still=False, mode="list", hotkeys={"toggle": "Ctrl+Alt+F9"}, focus_wheel="", **HERE)
send(type="state", sessions=two(), history=[])
check("baseline")

CASES = []
def case(label, *msgs):
    CASES.append((label, msgs))

long = "x" * 20000
case("emoji/surrogate name", dict(type="state", sessions=[row("\U0001F600‍\U0001F525 שלום", target=True), row("b\ud83d")], history=[]))
case("newline/tab name", dict(type="state", sessions=[row("a\nb\tc\r\n", target=True), row("b")], history=[]))
case("very long name+text", dict(type="state", sessions=[row(long, text=long, title=long, target=True), row("b")], history=[dict(ago="", name=long, color=C[0], text=long, tokens="", kind="done", missed=False)]))
case("empty name", dict(type="state", sessions=[row("", target=True), row("")], history=[]))
case("duplicate names", dict(type="state", sessions=[row("same", target=True), row("same")], history=[]))
case("bad colors", dict(type="state", sessions=[row("a", color="", target=True), row("b", color="notacolor"), row("c", color="#12"), row("d", color=None)], history=[]))
case("unknown state", dict(type="state", sessions=[row("a", state="zzz", target=True), row("b", state=None)], history=[]))
case("context odd", dict(type="state", sessions=[row("a", context=250, target=True), row("b", context=-5), row("c", context=None), row("d", context="abc")], history=[]))
case("details odd", dict(type="state", sessions=[row("a", details=[[1], None, ["a", None], ["Tasks", "5/"], ["Tasks", "/5"], ["x", "1", 7, "warn"], ["y", "1", -3, ""], ["z", "1", "abc", ""]], target=True), row("b")], history=[]))
case("waiting huge/neg", dict(type="state", sessions=[row("a", waiting=10**6, target=True), row("b", waiting=-1), row("c", waiting=None)], history=[]))
case("agents many", dict(type="state", sessions=[row("a", agents=[[str(i), "task " * 50, "working"] for i in range(60)], agents_more=10**6, target=True), row("b")], history=[]))
case("agents malformed", dict(type="state", sessions=[row("a", agents=[[1], None, "x", [None, None, None]], target=True), row("b")], history=[]))
case("history malformed", dict(type="state", sessions=two(), history=[{}, dict(name=None, text=None), dict(name="alpha", text=long, kind="zzz", missed="yes")]))
case("usage odd", dict(type="state", sessions=two(), history=[], usage=[["5h", 150], ["w", -3], ["x", "abc"], [None], ["y", None, None, None]]))
case("sessions null", dict(type="state", sessions=None, history=None))
case("sessions not list", dict(type="state", sessions={"a": 1}, history="x"))
case("many sessions", dict(type="state", sessions=[dict(row(f"s{i}"), color=C[i % len(C)], target=i == 3) for i in range(60)], history=[]))
case("back to two", dict(type="state", sessions=two(), history=[]))
case("flash odd", dict(type="flash", state="done", name="nobody", text=long, seconds=10**9), dict(type="flash", state=None, seconds=-5), dict(type="flash"))
case("wave step 0", dict(type="wave", name="alpha", levels=[0.5] * 100, step=0, delay=0))
case("wave step neg / huge levels", dict(type="wave", name="alpha", levels=[1e9, -1e9, None], step=-1, delay=-5))
case("wave unknown name", dict(type="wave", name="zzz", levels=[0.5] * 1000, step=0.04, delay=1e9))
case("mic odd", dict(type="mic", levels=None), dict(type="mic", levels=[0.5]*10, step=0))
case("talk odd", dict(type="talk", state="listening", name="nobody", text=long), dict(type="talk", state="zzz"), dict(type="talk"))
case("request odd", dict(type="request", name="alpha", text=long, options=[str(i) for i in range(30)], hints=[[None], ["Ctrl+Alt+1", None, None], "x"], more=10**9),
     dict(type="request", name="alpha", text="x", hints=[["", "a", ""]], keys=None))
case("request options null", dict(type="request", name="alpha", text="x", options=None, question=None))
case("request clear", dict(type="request"))
case("banner odd", dict(type="banner", text=long, seconds=-1), dict(type="banner"))
case("raise odd", dict(type="raise", name=None), dict(type="raise"))
case("keys odd", dict(type="keys", live=None))
case("mode odd", dict(type="mode", mode="zzz"), dict(type="mode", mode="list"))
case("config size huge", dict(type="config", size=100000), dict(type="config", size=-50), dict(type="config", size=0), dict(type="config", size=100))
case("config offsets huge", dict(type="config", offset_x=10**7, offset_y=-10**7, monitor=99, corner="weird"), dict(type="config", **HERE))
case("config numbers odd", dict(type="config", glass_clear=1000, history_after=1e12, row_lines=99, waiting_size=None, context_warn=None), dict(type="config", glass_clear=50, history_after=0.1, row_lines=1))
case("config hotkeys odd", dict(type="config", hotkeys={"toggle": None, "talk": "Ctrl+Alt+Nope", "allow": "", "x": "Ctrl+Alt+F10"}), dict(type="config", hotkeys={"toggle": "Ctrl+Alt+F9"}))
case("config bad colors", dict(type="config", mic_color="zz", working_color="#GGGGGG", glass_color="#1", talk_text_color="x", waiting_color=None))
case("settings bad", dict(type="settings", open=True, sections=None), dict(type="settings", open=True, sections=[{"items": [None, {}, {"key": None}]}]), dict(type="settings", open=False))
case("hold_key odd", dict(type="hold_key", key="Nope"), dict(type="hold_key", key=""))
case("duck odd", dict(type="duck", level=5), dict(type="duck", level=-1), dict(type="duck", level=1))
case("not json", None)
case("json array", None)
case("json null", None)
case("type missing", dict(foo=1))
case("peek", dict(type="peek", on=True, over="alpha"), dict(type="peek", on=False))

for label, msgs in CASES:
    if label == "not json": send(raw="{nope")
    elif label == "json array": send(raw="[1,2]")
    elif label == "json null": send(raw="null")
    else:
        for m in msgs: send(**m)
    send(type="peek", on=True, over="alpha"); time.sleep(0.3); send(type="peek", on=False)
    errs, alive = check(label)
    if not alive:
        print("overlay gone; stopping"); break
send(type="state", sessions=two(), history=[])
check("final")
send(type="quit"); time.sleep(1); proc.kill()
