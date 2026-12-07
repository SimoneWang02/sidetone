"""What a hub that has run for many hours must still have right.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests -p test_long_day.py
"""
import os

import test_hub  # the module, not its classes: a class named here would have its tests run again
from test_hub import ev


class OpenForHours(test_hub.HubCase):
    record = test_hub.ClaudeCodesOwnRecords.record

    def who(self):
        return [(s["id"], s["name"], s["color"], s["title"]) for s in self.hub.snapshot()["sessions"]]

    def test_a_session_left_open_and_quiet_for_hours_keeps_its_place(self):
        """One that had not reported for six hours was dropped at any other session's next
        event, as one killed without a word. Still open, it came back at its next prompt as a
        new session: last in the bar, under the name and color of the other one of its project,
        its title gone."""
        hub = self.make()
        for sid, cwd in (("a", "/w/proj"), ("b", "/w/proj"), ("c", "/w/other")):
            hub.on_event(ev("SessionStart", sid=sid, cwd=cwd))
        hub.on_display(ev("MessageDisplay", sid="b", cwd="/w/proj", delta='<speak title="Login page">Done.</speak>'))
        self.assertTrue(hub.speech.wait_idle(5))
        self.record("a", "idle", pid=os.getpid())  # Claude Code still has both: they are open
        self.record("b", "idle", pid=os.getppid())
        hub.reconcile()
        before = self.who()
        for sid in ("a", "b"):
            hub.sessions.by_id[sid].updated -= 7 * 3600
        hub.on_event(ev("TaskCreated", sid="c", cwd="/w/other", task_id="1"))
        self.assertEqual(self.who(), before)
        hub.on_event(ev("TaskCreated", sid="b", cwd="/w/proj", task_id="1"))
        self.assertEqual(self.who(), before)

    def test_one_that_claude_code_has_no_file_for_is_still_dropped_after_six_hours(self):
        hub = self.make()
        hub.on_event(ev("SessionStart", sid="a", cwd="/w/proj"))
        hub.on_event(ev("SessionStart", sid="c", cwd="/w/other"))
        hub.sessions.by_id["a"].updated -= 7 * 3600
        hub.on_event(ev("TaskCreated", sid="c", cwd="/w/other", task_id="1"))
        self.assertEqual([s[0] for s in self.who()], ["c"])
