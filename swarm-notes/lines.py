"""How many lines the hub writes to the overlay: twenty sessions, seven at work, each of those
starting a tool every two seconds, the hub looking again each second as `main` has it.
A silent hub in this process with a counter in the overlay's place; nothing live is touched.

Run: ~/.local/share/kokoro/venv/bin/python -I swarm-notes/lines.py [SECONDS]
"""
import collections
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
from hub import Config, Hub  # noqa: E402
from tts import NullEngine  # noqa: E402

seconds = int(sys.argv[1]) if len(sys.argv) > 1 else 60
tmp = tempfile.mkdtemp(prefix="sw-overlay-lines-", dir=os.environ.get("TMPDIR"))
cfg = Config(run=tmp, state=tmp, engine="null", mute_file=os.path.join(tmp, "voice-off"),
             sessions_dir=os.path.join(tmp, "claude-sessions"), usage_shown=False, ask_name=False)
hub = Hub(cfg, NullEngine(0.0))
hub.terminals.write = lambda tty, data: True
count, size = collections.Counter(), collections.Counter()


class Counter:
    def send(self, msg):
        count[msg["type"]] += 1
        size[msg["type"]] += len(json.dumps(msg)) + 1


def ev(event, n, **extra):
    return {"hook_event_name": event, "session_id": f"s{n}", "cwd": f"/work/project-{n}", **extra}


hub.overlay = Counter()
for n in range(20):
    hub.on_event(ev("SessionStart", n))
for n in range(7):
    hub.on_event(ev("UserPromptSubmit", n, prompt="Fix the tests"))
hub.publish()
count.clear(), size.clear()
for tick in range(seconds):
    if tick % 2 == 0:
        for n in range(7):
            hub.on_event(ev("PreToolUse", n, tool_name="Bash", tool_input={"command": f"pytest tests/test_{tick}.py"}))
            hub.on_event(ev("PostToolUse", n, tool_name="Bash", tool_input={"command": f"pytest tests/test_{tick}.py"}))
    hub.reconcile()
    hub.publish()
    time.sleep(1)
for kind in count:
    print(f"{kind}: {count[kind]} lines in {seconds} s = {count[kind] / seconds:.2f} a second, {size[kind] / max(1, count[kind]):.0f} bytes each")
hub.speech.close()
