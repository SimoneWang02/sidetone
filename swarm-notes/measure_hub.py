"""What the hub costs: one event, one update of the overlay, an hour of work, a long turn.

Run: ~/.local/share/kokoro/venv/bin/python -I swarm-notes/measure_hub.py [hour|socket|long|all]

A hub of its own in a temporary folder: silent engine, a stand-in overlay that turns each
message into JSON as the real one does, made-up sessions whose records grow as real ones do
(a reply of 1.5 KB and a tool result of 3 KB a step). Nothing of the live hub is touched.
"""
import http.client
import json
import os
import resource
import shutil
import socket
import statistics
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
from base import Config  # noqa: E402
from hub import Hub, serve  # noqa: E402
from tts import NullEngine  # noqa: E402


class Overlay:
    """Counts what the overlay would be sent, serialized as `overlay.Overlay.send` does."""
    def __init__(self):
        self.messages, self.bytes, self.by_type = 0, 0, {}

    def send(self, msg):
        data = json.dumps(msg, ensure_ascii=False)
        self.messages += 1
        self.bytes += len(data)
        kind = self.by_type.setdefault(msg.get("type"), [0, 0])
        kind[0] += 1
        kind[1] += len(data)


def rss_mb():
    with open("/proc/self/status") as f:
        return next(int(line.split()[1]) for line in f if line.startswith("VmRSS")) / 1024


def make(tmp, **cfg):
    cfg.setdefault("usage_shown", False)
    config = Config(run=tmp, state=tmp, engine="null", mute_file=os.path.join(tmp, "voice-off"),
                    sessions_dir=os.path.join(tmp, "claude-sessions"), projects_dir=os.path.join(tmp, "projects"), **cfg)
    hub = Hub(config, NullEngine(0.0))
    hub.overlay = Overlay()
    hub.terminals.write = lambda tty, data: True
    hub.terminals.sleep = lambda seconds: None
    return hub


class Session:
    """A made-up session and its record."""
    def __init__(self, tmp, n):
        self.sid, self.cwd = f"s{n:02d}", f"/work/project-{n % 7}"
        os.makedirs(os.path.join(tmp, "projects", "p"), exist_ok=True)
        self.path = os.path.join(tmp, "projects", "p", self.sid + ".jsonl")
        self.reply = 0
        open(self.path, "w").close()

    def ev(self, event, **extra):
        return {"hook_event_name": event, "session_id": self.sid, "cwd": self.cwd, "transcript_path": self.path,
                "permission_mode": "auto", **extra}

    def write(self, *lines):
        with open(self.path, "a") as f:
            for line in lines:
                f.write(json.dumps(line) + "\n")

    def prompt(self):
        self.write({"type": "user", "timestamp": stamp(), "message": {"role": "user", "content": "Do the next thing. " + "x" * 300}})
        return self.ev("UserPromptSubmit", prompt="Do the next thing.")

    def step(self):
        """One tool call: the reply that asks for it (1.5 KB), and its result (3 KB)."""
        self.reply += 1
        usage = {"input_tokens": 12, "cache_creation_input_tokens": 900, "cache_read_input_tokens": 90_000 + self.reply * 900, "output_tokens": 240}
        tool = {"command": "pytest -q tests/test_thing.py", "description": "Run the tests"}
        self.write({"type": "assistant", "timestamp": stamp(), "message": {"id": f"msg_{self.sid}_{self.reply}", "role": "assistant", "usage": usage,
                                                                         "content": [{"type": "tool_use", "name": "Bash", "input": tool, "pad": "y" * 1100}]}},
                   {"type": "user", "timestamp": stamp(), "message": {"role": "user", "content": [{"type": "tool_result", "content": "z" * 2900}]}})
        return (self.ev("PreToolUse", tool_name="Bash", tool_input=tool), self.ev("PostToolUse", tool_name="Bash", tool_input=tool))

    def end(self, n):
        line = f"Step {n} is done and the tests pass."
        self.reply += 1
        usage = {"input_tokens": 12, "cache_creation_input_tokens": 900, "cache_read_input_tokens": 90_000, "output_tokens": 300}
        self.write({"type": "assistant", "timestamp": stamp(), "message": {"id": f"msg_{self.sid}_{self.reply}", "role": "assistant", "usage": usage,
                                                                         "content": [{"type": "text", "text": f"<speak>{line}</speak>\n" + "w" * 1200}]}})
        return (self.ev("MessageDisplay", delta=f"<speak>{line}</speak>\n"), self.ev("Stop", last_assistant_message=f"<speak>{line}</speak>\nBody"))


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{int(time.time() * 1000) % 1000:03d}+00:00"


def send(hub, ev):
    hub.on_display(ev) if ev["hook_event_name"] == "MessageDisplay" else hub.on_event(ev)


def timed(fn, *args):
    t = time.perf_counter()
    fn(*args)
    return (time.perf_counter() - t) * 1000


def pct(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * q))]


def hour(count, turns=12, steps=60):
    """An hour of `count` sessions at work: each `turns` turns of `steps` tool calls (one every
    5 s), and the hub's once-a-second look 3600 times. Run as fast as it goes; the processor
    time over 3600 s is the share of one core."""
    tmp = tempfile.mkdtemp(prefix="sw-hub-m-")
    try:
        hub = make(tmp)
        sessions = [Session(tmp, n) for n in range(count)]
        for s in sessions:
            send(hub, s.ev("SessionStart", source="startup"))
        before, cpu0 = rss_mb(), time.process_time()
        cost = {"PreToolUse": [], "PostToolUse": [], "UserPromptSubmit": [], "Stop": [], "MessageDisplay": [], "tick": []}
        events = 0
        ticks_per_step = 3600 / (turns * (steps + 2)) if count else 0
        owed = 0.0
        for turn in range(turns):
            for s in sessions:
                cost["UserPromptSubmit"].append(timed(send, hub, s.prompt()))
            for step in range(steps):
                for s in sessions:
                    pre, post = s.step()
                    cost["PreToolUse"].append(timed(send, hub, pre))
                    cost["PostToolUse"].append(timed(send, hub, post))
                    events += 2
                owed += ticks_per_step
                while owed >= 1:
                    owed -= 1
                    cost["tick"].append(timed(lambda: (hub.reconcile(), hub.publish())))
            for s in sessions:
                show, stop = s.end(turn)
                cost["MessageDisplay"].append(timed(send, hub, show))
                cost["Stop"].append(timed(send, hub, stop))
                events += 3
            hub.speech.wait_idle(5)
        if not count:
            for _ in range(3600):
                cost["tick"].append(timed(lambda: (hub.reconcile(), hub.publish())))
        cpu = time.process_time() - cpu0
        time.sleep(base_recount() + 0.3)  # the recounts after the last Stops
        after = rss_mb()
        print(f"\n== an hour of {count} sessions: {events} events, {len(cost['tick'])} looks ==")
        print(f"processor: {cpu:.2f} s in the hour = {cpu / 36:.3f} % of one core")
        print(f"memory: {before:.1f} MB before, {after:.1f} MB after (+{after - before:.1f})")
        for name, values in cost.items():
            if values:
                print(f"  {name:17s} n={len(values):6d}  mean {statistics.mean(values):.3f} ms  p50 {pct(values, .5):.3f}  p99 {pct(values, .99):.3f}  max {max(values):.2f}")
        ov = hub.overlay
        print(f"overlay: {ov.messages} messages, {ov.bytes / 1e6:.2f} MB; " + ", ".join(f"{k} {v[0]}x {v[1] // max(1, v[0])} B" for k, v in sorted(ov.by_type.items(), key=lambda i: -i[1][1])))
        print(f"sessions.json: {os.path.getsize(os.path.join(tmp, 'sessions.json'))} B; records: {sum(os.path.getsize(s.path) for s in sessions) / 1e6:.1f} MB")
        print("held: history", len(hub.history), "agents", sum(len(s.agents) for s in hub.sessions.by_id.values()),
              "threads", threading.active_count())
        hub.speech.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def base_recount():
    import base
    return base.RECOUNT


def long_turn(steps=2000):
    """One session in one long turn (an unattended night): what a step costs as its record grows."""
    tmp = tempfile.mkdtemp(prefix="sw-hub-m-")
    try:
        hub = make(tmp)
        s = Session(tmp, 0)
        send(hub, s.ev("SessionStart", source="startup"))
        send(hub, s.prompt())
        print(f"\n== one turn of {steps} steps ==")
        cpu0, marks = time.process_time(), []
        for n in range(1, steps + 1):
            pre, post = s.step()
            send(hub, pre)
            marks.append(timed(send, hub, post))
            if n in (100, 500, 1000, 2000, 4000, 8000):
                print(f"  step {n:5d}: record {os.path.getsize(s.path) / 1e6:5.1f} MB, PostToolUse {statistics.mean(marks[-20:]):.2f} ms")
        print(f"processor for the whole turn: {time.process_time() - cpu0:.2f} s; turn tokens shown: "
              f"{hub.sessions.by_id[s.sid].turn_tokens}, total: {hub.sessions.by_id[s.sid].tally.tokens() if hub.sessions.by_id[s.sid].tally else None}")
        show, stop = s.end(0)
        send(hub, show)
        print(f"  Stop: {timed(send, hub, stop):.2f} ms; turn tokens at its end: {hub.sessions.by_id[s.sid].turn_tokens}")
        hub.speech.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class Unix(http.client.HTTPConnection):
    def __init__(self, path):
        super().__init__("localhost")
        self.path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.path)


def post(sock, path, body):
    conn = Unix(sock)
    conn.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
    out = conn.getresponse().read()
    conn.close()
    return out


def over_socket(count=10, n=2000):
    """One hook event from request to reply on the hub's socket, a connection each as curl makes."""
    tmp = tempfile.mkdtemp(prefix="sw-hub-m-")
    try:
        hub = make(tmp)
        server = serve(hub, os.path.join(tmp, "hub.sock"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        sessions = [Session(tmp, i) for i in range(count)]
        for s in sessions:
            post(server.server_address, "/event", s.ev("SessionStart", source="startup"))
            post(server.server_address, "/event", s.prompt())
        print(f"\n== over the socket, {count} sessions ==")
        for name, path, make_ev in (("PreToolUse", "/event", lambda s: s.step()[0]), ("PostToolUse", "/event", lambda s: s.step()[1]),
                                    ("MessageDisplay with a line", "/display", lambda s: s.end(0)[0]),
                                    ("health (the socket alone)", None, None)):
            took = []
            for i in range(n):
                s = sessions[i % count]
                if path is None:
                    t = time.perf_counter()
                    conn = Unix(server.server_address)
                    conn.request("GET", "/health")
                    conn.getresponse().read()
                    conn.close()
                else:
                    ev = make_ev(s)
                    t = time.perf_counter()
                    post(server.server_address, path, ev)
                took.append((time.perf_counter() - t) * 1000)
            print(f"  {name:28s} mean {statistics.mean(took):.3f} ms  p50 {pct(took, .5):.3f}  p99 {pct(took, .99):.3f}  max {max(took):.2f}")
        server.shutdown()
        hub.speech.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("hour", "all"):
        for count in (0, 1, 10, 20):
            hour(count)
    if what in ("long", "all"):
        long_turn()
    if what in ("socket", "all"):
        for count in (1, 20):
            over_socket(count)
