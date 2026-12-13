"""Roll call against the speech queue, written by the voice session (2026-12-13). Both tests need
swarm/voice ce5bb97 (`drop_src` forgets the line the talk key cut) and swarm/hub's line in
`talk_start`: move this file to tests/ once both branches are merged."""
import os, sys, time, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub")); sys.path.insert(0, os.path.join(ROOT, "tests"))
import tts  # noqa: E402
import base  # noqa: E402
from test_hub import FakeOverlay, FakeRecorder, FakeTranscriber, HubCase, ask, ev, wait_for  # noqa: E402
from test_roll_call import works  # noqa: E402


class RollCallMeetsTheQueue(HubCase):
    def make(self, **cfg):
        hub = super().make(followup_delay=0.0, talk_tail=0, label="never", **cfg)
        hub.overlay = FakeOverlay()
        hub.recorder, hub.transcriber = FakeRecorder(), FakeTranscriber()
        self.addCleanup(setattr, base, "TAP", base.TAP)
        self.addCleanup(setattr, base, "MIN_SHOWN", base.MIN_SHOWN)
        base.TAP = base.MIN_SHOWN = 0
        return hub

    def roll(self):
        self.hub.on_overlay({"type": "hotkey", "name": "roll_call"})

    def test_pressed_again_while_the_talk_key_is_held_it_is_said_once(self):
        hub = self.make(duration=0.5)
        hub.on_event(works("a", "/w/api"))
        self.spoken(); self.engine.spoken.clear()
        self.roll()
        self.assertTrue(wait_for(lambda: hub.speech.current is not None))
        hub.talk_target = "a"
        self.assertTrue(hub.talk_start())
        hub.on_event(works("b", "/w/web"))
        self.roll()  # pressed again during the hold
        hub.transcriber.text = ""
        hub.talk_end()
        self.assertEqual(self.spoken(), ["Api is working.", "Two are working."])

    def test_answering_a_session_it_named_does_not_bring_it_back(self):
        hub = self.make(duration=0.5)
        hub.on_event(works("a", "/w/api"))
        hub.on_event(works("c", "/w/docs"))
        hub.request_permission(ask(sid="c", cwd="/w/docs"))
        self.spoken(); self.engine.spoken.clear()
        self.roll()
        self.assertTrue(wait_for(lambda: hub.speech.current is not None))
        hub.talk_target = "c"
        self.assertTrue(hub.talk_start())
        hub.transcriber.text = "Yes."
        hub.talk_end()
        self.assertTrue(wait_for(lambda: not hub._transcribing))
        # The roll call you took the floor from is not said again: what it said may no longer hold.
        self.assertEqual(self.spoken(), ["Docs needs you. Api is working.", "Allowed."])


if __name__ == "__main__":
    unittest.main()
