"""The roll call key: one line that says where every session stands, the waiting ones first.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests
"""
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import base  # noqa: E402
import overlay  # noqa: E402
from test_hub import FakeOverlay, FakeRecorder, FakeTranscriber, HubCase, ask, ev, tag  # noqa: E402


def works(sid="s1", cwd="/work/alpha"):
    """A step of a turn, which says nothing about what the session is called."""
    return ev("PreToolUse", sid=sid, cwd=cwd, tool_name="Bash", tool_input={"command": "ls"})


class TheWords(unittest.TestCase):
    def test_no_sessions(self):
        self.assertEqual(base.roll_call([]), "No sessions are open.")

    def test_one_session_is_named_with_what_it_does(self):
        for state, line in (("needs_you", "Api needs you."), ("failed", "Api failed."), ("working", "Api is working."),
                            ("background", "Api is working."), ("done", "Api is done."), ("idle", "Api is idle.")):
            self.assertEqual(base.roll_call([("api", state)]), line)

    def test_several_the_waiting_first_and_by_name_the_rest_counted(self):
        sessions = [("web", "done"), ("api", "needs_you"), ("tests", "working"), ("docs", "needs_you"),
                    ("cli", "done"), ("lab", "done")]
        self.assertEqual(base.roll_call(sessions), "Two need you: api, docs. Tests is working. Three are done.")

    def test_those_that_failed_are_named_after_the_waiting(self):
        sessions = [("a", "working"), ("b", "failed"), ("c", "failed"), ("d", "working"), ("e", "idle"), ("f", "idle")]
        self.assertEqual(base.roll_call(sessions), "Two failed: b, c. Two are working. Two are idle.")

    def test_more_than_the_number_words_is_a_figure(self):
        self.assertEqual(base.roll_call([(f"s{i}", "done") for i in range(13)]), "13 are done.")


class TheKey(HubCase):
    def make(self, **cfg):
        hub = super().make(**cfg)
        hub.overlay = self.overlay = FakeOverlay()
        return hub

    def press(self):
        self.spoken()  # what the sessions said themselves is over
        self.engine.spoken.clear()
        self.hub.on_overlay({"type": "hotkey", "name": "roll_call"})
        return self.spoken()

    def test_no_key_by_default(self):
        self.assertEqual(overlay.DEFAULTS["hotkeys"]["roll_call"], "")  # an empty combo is not claimed (Overlay.cs, RegisterHotkeys)

    def test_with_no_sessions(self):
        self.make()
        self.assertEqual(self.press(), ["No sessions are open."])

    def test_sessions_in_mixed_states_by_the_names_the_hub_says(self):
        hub = self.make()
        hub.on_event(works("a", "/w/api-server"))
        hub.on_event(ev("Stop", sid="b", cwd="/w/web", last_assistant_message='<speak title="Login page">Built.</speak>'))
        hub.on_event(works("c", "/w/docs"))
        hub.request_permission(ask(sid="c", cwd="/w/docs"))
        self.assertEqual(self.press(), ["Docs needs you. Api server is working. Login page is done."])
        self.assertEqual(self.engine.spoken[-1][1], self.cfg.default_voice)  # no session's own voice

    def test_a_session_whose_agent_asks_needs_you_though_its_turn_is_over(self):
        hub = self.make()
        hub.on_event(works())
        hub.request_permission(ask(agent_id="a1", agent_type="general-purpose"))
        hub.on_event(ev("Stop", last_assistant_message='<speak title="Night build">Started the agent.</speak>'))
        self.assertEqual(self.press(), ["Night build needs you."])

    def test_a_session_muted_alone_is_counted_and_the_line_is_said(self):
        hub = self.make()
        hub.on_event(works("a", "/w/api"))
        hub.on_event(works("b", "/w/web"))
        hub.mute_session("api", True)
        self.assertEqual(self.press(), ["Two are working."])

    def test_with_the_voice_off_for_all_nothing_is_said(self):
        hub = self.make()
        hub.on_event(works())
        open(self.cfg.mute_file, "a").close()
        self.assertEqual(self.press(), [])

    def test_pressed_again_it_starts_over_and_does_not_wait_behind_itself(self):
        hub = self.make(duration=0.5)
        hub.on_event(works())
        hub.on_overlay({"type": "hotkey", "name": "roll_call"})
        time.sleep(0.1)  # the line is being heard
        hub.on_overlay({"type": "hotkey", "name": "roll_call"})
        time.sleep(0.1)
        self.assertEqual(len(hub.speech.queued), 0)  # nothing waits behind it
        self.assertEqual(hub.speech.current.src, "roll_call")

    def test_one_that_waits_is_not_said_after_you_took_the_floor(self):
        hub = self.make(duration=0.3, followup_delay=0.0, talk_tail=0, label="never")
        hub.recorder, hub.transcriber = FakeRecorder(), FakeTranscriber()
        hub.on_display(ev("MessageDisplay", delta=tag("A long line.")))
        time.sleep(0.05)
        hub.on_overlay({"type": "hotkey", "name": "roll_call"})  # it waits behind that line
        self.assertTrue(hub.talk_start())
        hub.transcriber.text = ""  # nothing was said after all
        hub.talk_end()
        self.assertEqual(self.spoken()[1:], ["A long line."])  # the line you cut comes back; the roll call may no longer hold


if __name__ == "__main__":
    unittest.main()
