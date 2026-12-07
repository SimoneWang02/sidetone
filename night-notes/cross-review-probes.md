# Cross-review probes: night/hub and night/hooks merged

Run from a tree with both branches merged: save the block as `tests/probe_both.py`, then
`python -I -m unittest discover -s tests -p probe_both.py -k Both.test_`.
On the merged tree a to d pass. `test_e` (Esc while an agent runs) and `test_f` (the cancel key
while an agent asks) fail: they are findings 1 and 3 of the cross-review. Since then the hub
session has fixed finding 1 (cb91fdd: it reads the Esc from the session's record); `test_e` writes
no record, so it still fails here, and the hub's own test holds that case. Written before F9;
none of them presses the cancel key with an agent at a step.

```python
"""Cross-review probes: night/hub and night/hooks merged. Each test says what it expects to hold;
a failure is a finding."""
import json
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_hub import ROOT, ClaudeCodesOwnRecords, ask, ev, serve, tag, wait_for  # noqa: E402

AGENT = dict(agent_id="a1", agent_type="general-purpose")
OWN = ev("PostToolUse", tool_name="Edit", tool_input={"file_path": "a.py"})
ITS = ev("PostToolUse", tool_name="Bash", tool_input={"command": "sleep 5"}, **AGENT)
ITS_START = ev("PreToolUse", tool_name="Bash", tool_input={"command": "sleep 5"}, **AGENT)


class Both(ClaudeCodesOwnRecords):
    def setUp(self):
        hub = self.make(talk_feedback="none")
        self.server = serve(hub, self.cfg.sock)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.env = {**os.environ, "CS_RUN": self.tmp, "CS_STATE": self.tmp, "HOME": self.tmp, "CS_RETRY": "1"}

    def hook(self, script, payload):
        return subprocess.run([os.path.join(ROOT, "hooks", script)], input=json.dumps(payload),
                              capture_output=True, text=True, env=self.env, timeout=10)

    def step(self, payload):
        """A step as Claude Code runs it: stop.sh in line, report.sh's copy to the hub."""
        out = self.hook("stop.sh", payload).stdout
        self.hub.on_event(payload)
        return out

    def listener(self, sid="s1", there=True):
        proc = subprocess.Popen([os.path.join(ROOT, "hooks", "listen.sh")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, env=self.env)
        proc.stdin.write(json.dumps(ev("Stop", sid=sid)))
        proc.stdin.close()
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        if there:
            self.assertTrue(wait_for(lambda: sid in self.hub.listeners), "listen.sh did not reach the hub")
        return proc

    def heard_by(self, proc, seconds=4):
        try:
            proc.wait(seconds)
        except subprocess.TimeoutExpired:
            return None
        return proc.stderr.read()

    def test_a_in_its_own_turn_with_an_agent_beside_it(self):
        hub = self.hub
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_event(ev("SubagentStart", **AGENT))
        self.step(ITS_START)
        hub.follow_up("use the other file", "s1", delay=0)
        self.assertTrue(wait_for(lambda: os.path.exists(hub._steer_file("s1"))))
        for _ in range(3):
            self.assertEqual(self.step(ITS), "")
            self.assertEqual(self.step(ITS_START), "")
        self.assertEqual(hub.followups, {"s1": ["use the other file"]})  # the hub does not think them read
        self.assertIn("s1", hub._waiting)
        self.assertIn("use the other file", self.step(OWN))
        self.assertEqual(hub.followups, {})
        self.assertEqual(self.step(ITS), "")
        self.assertEqual(self.step(OWN), "")

    def test_b_after_its_turn_the_real_listener_has_them_and_the_agent_nothing(self):
        hub = self.hub
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_event(ev("SubagentStart", **AGENT))
        hub.on_event(ev("Stop", last_assistant_message=tag("An agent is looking.")))
        proc = self.listener()
        self.step(ITS_START)
        self.assertEqual(self.session()["state"], "working")
        hub.follow_up("pineapple seven", "s1", delay=0)
        heard = self.heard_by(proc)
        self.assertIsNotNone(heard, "the listener was not woken")
        self.assertIn('"pineapple seven"', heard)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(self.step(ITS), "")
        self.assertFalse(os.path.exists(hub._steer_file("s1")))
        self.assertEqual(hub.followups, {})

    def test_c_left_in_its_turn_then_the_turn_ends_and_the_agent_goes_on(self):
        hub = self.hub
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_event(ev("SubagentStart", **AGENT))
        self.step(ITS_START)
        hub.follow_up("one", "s1", delay=0)
        self.assertTrue(wait_for(lambda: os.path.exists(hub._steer_file("s1"))))
        proc = self.listener()  # the Stop hook's listener, here before the Stop event itself
        self.assertIsNone(self.heard_by(proc, 0.5))
        hub.on_event(ev("Stop", last_assistant_message=tag("An agent is looking.")))
        self.assertEqual(self.step(ITS), "")  # the agent's step comes before the hub's next look
        self.assertEqual(self.step(ITS_START), "")
        hub.reconcile()
        heard = self.heard_by(proc)
        self.assertIsNotNone(heard, "the words stayed in the hub")
        self.assertIn('"one"', heard)
        self.assertFalse(os.path.exists(hub._steer_file("s1")))
        self.assertEqual(self.step(ITS), "")

    def test_d_no_listener_for_a_moment_after_its_turn(self):
        hub = self.hub
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_event(ev("Stop", last_assistant_message=tag("An agent is looking.")))
        self.step(ITS_START)
        hub.follow_up("two", "s1", delay=0)  # nobody listens: its last listener just took other words
        self.assertTrue(wait_for(lambda: "s1" in hub.followups))
        left = os.path.exists(hub._steer_file("s1"))
        self.assertEqual(self.step(ITS), "", "the agent took them")
        proc = self.listener(there=False)  # it is answered at once
        heard = self.heard_by(proc)
        self.assertIsNotNone(heard, f"not woken (left for a step: {left})")
        self.assertIn('"two"', heard)
        self.assertEqual(self.step(ITS), "")
        self.assertEqual(hub.followups, {})

    def test_e_escape_in_its_own_turn_while_an_agent_runs(self):
        """No hook says the turn was interrupted, and Claude Code's file says busy for as long as
        the agent runs (the hub's report, section 3). Expected to hold: words then reach the
        session before the agent has ended."""
        hub = self.hub
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.on_event(ev("SubagentStart", **AGENT))
        proc = self.listener()  # the one from its prompt
        self.step(ITS_START)
        # Escape here, while it writes: no event. Its file goes on saying busy.
        self.record("s1", "busy")
        self.quiet_for(30)
        hub.reconcile()
        hub.follow_up("three", "s1", delay=0)
        for _ in range(3):
            self.assertEqual(self.step(ITS), "")
            self.assertEqual(self.step(ITS_START), "")
            self.quiet_for(30)
            hub.reconcile()
        heard = self.heard_by(proc, 2)
        self.assertIsNotNone(heard, f"still waiting: state {self.session()['state']}, followups {hub.followups}")

    def test_f_the_cancel_key_in_its_own_turn_while_its_agent_asks(self):
        hub = self.hub
        hub.cfg.cancel_stops = "always"
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        hub.talk_target = "s1"
        hub.on_event(ev("SubagentStart", **AGENT))
        req = hub.request_permission(ask(**AGENT))
        self.step(ev("PreToolUse", tool_name="Read", tool_input={"file_path": "/work/alpha/a.py"}))  # its own step
        state = self.session()["state"]
        hub.cancel()
        self.assertTrue(os.path.exists(hub._stop_file("s1")), f"not asked to stop (state {state})")
        self.assertFalse(req.done.is_set())


if __name__ == "__main__":
    import unittest
    unittest.main()
```
