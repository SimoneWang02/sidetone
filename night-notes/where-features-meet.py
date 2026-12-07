"""Four tests of where push-to-talk meets the rest that fail on night/voice (voice session,
2026-12-07). They are kept here, not under tests/, so the hooks do not run them: three are in
hub/talk.py (the hub session's), one is for the author to decide (NIGHT-REPORT.md, section 4).
Run from the repo root:  ~/.local/share/kokoro/venv/bin/python -I night-notes/where-features-meet.py
"""
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "hub"))
from test_hub import ask, ev, wait_for  # noqa: E402
from test_voice_edges import WhereTalkingMeetsTheRest  # noqa: E402


class StillFailing(WhereTalkingMeetsTheRest):
    def say(self, words, to=None):
        """Hold the talk key, say `words`, let go; wait until they are dealt with."""
        hub = self.hub
        hub.transcriber.text = words
        if to:
            hub.talk_target = to
        self.assertTrue(hub.talk_start())
        hub.talk_end()
        self.assertTrue(wait_for(lambda: not hub._transcribing))


    def test_yes_to_a_prompt_whose_line_waits_while_you_talk_is_answered_and_the_line_dropped(self):
        hub = self.make()
        req = hub.request_permission(ask(sid="a", cwd="/w/a"))
        hub.talk_target = "a"
        self.assertTrue(hub.talk_start())
        hub.on_event(ev("Notification", sid="a", cwd="/w/a", notification_type="permission_prompt"))  # queued, held
        hub.transcriber.text = "Yes."
        hub.talk_end()
        self.assertTrue(wait_for(lambda: req.done.is_set()))
        self.assertEqual(req.decision, "allow")
        self.assertEqual(self.spoken(), ["Allowed."])

    def test_more_details_at_a_prompt_whose_line_waits_while_you_talk_do_not_bring_the_line_back(self):
        hub = self.make()
        req = hub.request_permission(ask(sid="a", cwd="/w/a"))
        listener = hub.listen("a")
        hub.talk_target = "a"
        self.assertTrue(hub.talk_start())
        hub.on_event(ev("Notification", sid="a", cwd="/w/a", notification_type="permission_prompt"))
        hub.transcriber.text = "Use the staging database instead."
        hub.talk_end()
        self.assertTrue(wait_for(lambda: req.done.is_set()))
        self.assertEqual(req.decision, "deny")  # refused for now: the words follow as the next message
        self.assertNotIn("Permission needed: Run tests", self.spoken())  # it is answered: asking again would be wrong

    def test_the_cancel_key_while_clear_asks_takes_the_question_back_and_stops_nothing(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit", sid="a", cwd="/w/a", prompt="go"))
        hub.talk_target = "a"
        hub.clear_key()
        self.assertEqual(self.overlay.of("banner")[-1]["text"], "Clear a?")
        hub.cancel()  # "no, not that"
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "stop", "a")), "its work was stopped")
        self.assertIsNone(hub._clear_armed, "a press of the clear key now would still clear it")

    def test_a_second_recording_does_not_bring_back_the_sent_of_the_first(self):
        hub = self.make(duration=0.3, talk_feedback="words")  # the default, "sound", plays a sound instead where it can
        hub.listen("a")
        hub.listen("b")
        self.say("Add a test.", to="a")
        self.assertTrue(wait_for(lambda: hub.speech.current is not None))  # "Sent." is being said
        self.say("And you the docs.", to="b")
        self.assertEqual(self.spoken().count("Sent."), 2, self.spoken())


if __name__ == "__main__":
    names = [n for n in vars(StillFailing) if n.startswith("test_")]
    unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(StillFailing(n) for n in names))
