import json, os, queue, subprocess, sys, threading, time
ROOT = os.environ.get("ROOT", "/home/WangoNYU/personal/sidetone-night/night-overlay")
sys.path.insert(0, f"{ROOT}/hub")
import overlay, state
C = state.COLORS
HERE = dict(monitor=0, corner="bottom-right", offset_x=420, offset_y=260)

class O:
    def __init__(self):
        cmd = overlay.command(f"{ROOT}/overlay/overlay.ps1", lambda l: print(" ", l))
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/mnt/c/Windows")
        self.q = queue.Queue(); self.errors = []
        threading.Thread(target=lambda: [self.q.put(l.decode(errors="replace").strip()) for l in self.p.stdout], daemon=True).start()
        assert self.wait("ready", 60), "no ready"
        self.pid = None
    def send(self, **m):
        self.p.stdin.write((json.dumps(m) + "\n").encode()); self.p.stdin.flush()
    def wait(self, kind, timeout=10):
        end = time.time() + timeout
        while time.time() < end:
            try: m = json.loads(self.q.get(timeout=0.1))
            except (queue.Empty, ValueError): continue
            if m.get("type") == "error": self.errors.append(m.get("message"))
            if m.get("type") == kind: return m
        return None
    def bounds(self):
        self.send(type="bounds"); b = self.wait("bounds", 10)
        if b and b.get("process"): self.pid = b["process"]
        return b
    def quit(self):
        try: self.send(type="quit"); time.sleep(1)
        except OSError: pass
        self.p.kill()

PS = r"""
Add-Type -Namespace M -Name G -MemberDefinition '[DllImport("user32.dll")] public static extern uint GetGuiResources(IntPtr h, uint f);'
$p = Get-Process -Id %d
"{0} {1} {2} {3} {4} {5}" -f $p.PrivateMemorySize64, $p.WorkingSet64, $p.HandleCount, [M.G]::GetGuiResources($p.Handle, 0), [M.G]::GetGuiResources($p.Handle, 1), $p.TotalProcessorTime.TotalSeconds
"""
def stats(pid):
    out = subprocess.run(["powershell.exe", "-NoProfile", "-Command", PS % pid], capture_output=True, text=True, cwd="/mnt/c/Windows").stdout.split()
    if len(out) < 6: return None
    priv, ws, handles, gdi, user, cpu = out[:6]
    return dict(private_mb=round(int(priv) / 2**20, 1), ws_mb=round(int(ws) / 2**20, 1), handles=int(handles), gdi=int(gdi), user=int(user), cpu_s=float(cpu))

def row(name, color, **kw):
    r = dict(name=name, color=color, state="working", title="t", text="hello", meta="", details=[["Context", "7%", 0.07, ""], ["Tasks", "3/5", 0.6, ""]],
             context=50, waiting=0, speaking=False, target=False, muted=False, mode="", synth=True, sprite="", agents=[], agents_more=0)
    r.update(kw); return r

def build_private(source, tag):
    """Compile a copy of Overlay.cs into a folder of our own (never %LOCALAPPDATA%\\sidetone, where build() deletes others' programs)."""
    import hashlib, shutil
    win = shutil.which("powershell.exe").split("/System32/")[0]
    csc = f"{win}/Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    folder = os.path.join(overlay.windows_folder() + "-night-overlay")
    os.makedirs(folder, exist_ok=True)
    h = hashlib.sha1(open(source, "rb").read()).hexdigest()[:8]
    exe = os.path.join(folder, f"{tag}-{h}.exe")
    if not os.path.isfile(exe):
        fw = overlay._windows_path(os.path.dirname(csc))
        done = subprocess.run([csc, "/nologo", "/target:winexe", "/optimize+", f"/out:{overlay._windows_path(folder)}\\{os.path.basename(exe)}",
                               f"/lib:{fw}\\WPF", *[f"/r:{n}.dll" for n in overlay.ASSEMBLIES], overlay._windows_path(source)],
                              capture_output=True, text=True, cwd=win, timeout=180)
        if done.returncode != 0: raise SystemExit(done.stdout[-2000:])
    return [exe]

_orig_command = overlay.command
if os.environ.get("OVERLAY_SRC"):
    overlay.command = lambda script, log=None: build_private(os.environ["OVERLAY_SRC"], os.environ.get("OVERLAY_TAG", "v"))
elif os.environ.get("OVERLAY_PRIVATE", "1") == "1":
    overlay.command = lambda script, log=None: build_private(f"{ROOT}/overlay/Overlay.cs", "branch")
