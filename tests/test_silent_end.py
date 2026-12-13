"""A turn that ends without its spoken line is not silent; the end key's question and the usage
limit are said in words.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests
"""
import json
import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import base  # noqa: E402
import sounds  # noqa: E402
from state import Session  # noqa: E402
from test_hub import FakeOverlay, FakeSounds, HubCase, ev, tag  # noqa: E402

SHELL = [{"id": "b1", "type": "shell", "status": "running", "description": "Run the full test suite"}]


class NameToSay(unittest.TestCase):
    def test_the_title_else_the_name_as_said(self):
        s = Session(id="1", cwd="/w/api-server", name="api-server", voice="v")
        self.assertEqual(base.name_to_say(s), "api server")
        s.title = "Login page redesign."
        self.assertEqual(base.name_to_say(s), "Login page redesign")


class TurnWithoutALine(HubCase):
    def make(self, **cfg):
        hub = super().make(**cfg)
        hub.overlay = self.overlay = FakeOverlay()
        hub.sounds = FakeSounds()
        hub.on_event(ev("Stop", last_assistant_message='<speak title="Nightly export">The export ran.</speak>'))
        self.spoken()
        self.engine.spoken.clear()
        return hub

    def file(self, status, ago=0):
        os.makedirs(self.cfg.sessions_dir, exist_ok=True)
        with open(os.path.join(self.cfg.sessions_dir, "1.json"), "w") as f:
            json.dump({"sessionId": "s1", "pid": os.getpid(), "status": status, "statusUpdatedAt": (time.time() - ago) * 1000}, f)

    def test_a_sound_then_the_title_in_its_voice(self):
        hub = self.make()
        self.assertEqual(hub.sounds.played, [], "a turn with its line has no sound")
        hub.on_event(ev("Stop", last_assistant_message="The commit is in. I'll wait for it to finish."))
        self.assertEqual(hub.sounds.played, ["done"])
        self.assertEqual(self.spoken(), ["Nightly export is done"])
        self.assertEqual(self.engine.spoken[0][1], self.session()["voice"])
        self.assertEqual((self.session()["state"], self.session()["note"]), ("done", "done"))

    def test_waiting_on_background_work_is_a_state_of_its_own(self):
        hub = self.make()
        hub.on_event(ev("Stop", last_assistant_message="I'll wait for it.", background_tasks=SHELL))
        self.assertEqual(hub.sounds.played, ["done"])
        self.assertEqual(self.spoken(), ["Nightly export is waiting on background work"])
        self.assertEqual((self.session()["state"], self.session()["note"]), ("background", "waiting on background work"))
        # Its line streamed and was said: the state all the same, and the line not said again.
        hub.on_event(ev("Stop", last_assistant_message=tag("Tests are running."), background_tasks=SHELL))
        hub.on_display(ev("MessageDisplay", delta=tag("Tests are running.")))
        self.assertEqual(self.spoken(), ["Nightly export is waiting on background work", "Tests are running."])
        self.assertEqual(self.session()["state"], "background")
        # Only what still runs counts.
        hub.on_event(ev("Stop", last_assistant_message="x", background_tasks=[dict(SHELL[0], status="completed")]))
        self.assertEqual(self.session()["state"], "done")

    def test_its_file_saying_shell_is_background_work_too(self):
        hub = self.make()
        self.file("shell")
        hub.on_event(ev("Stop", last_assistant_message="x"))
        self.assertEqual(self.session()["state"], "background")
        # Its command ended without waking it: at its prompt and nothing runs, so it is done.
        self.file("idle", ago=5)
        hub.sessions.by_id["s1"].updated -= 10
        hub.reconcile()
        self.assertEqual((self.session()["state"], self.session()["note"]), ("done", "done"))
        self.assertEqual(self.spoken(), ["Nightly export is waiting on background work"])

    def test_a_title_its_english_voice_cannot_read_gives_way_to_the_name(self):
        hub = self.make()
        hub.on_event(ev("Stop", last_assistant_message='<speak title="\u767b\u5f55\u9875\u9762\u91cd\u8bbe\u8ba1" lang="zh">\u597d\u4e86\u3002</speak>'))
        self.spoken()
        self.engine.spoken.clear()
        hub.on_event(ev("Stop", last_assistant_message="x"))
        self.assertEqual(self.spoken(), ["alpha is done"])

    def test_sound_only_and_off(self):
        for setting, played in (("sound", ["done"]), ("off", [])):
            hub = self.make(unspoken_end=setting)
            hub.on_event(ev("Stop", last_assistant_message="x"))
            self.assertEqual(hub.sounds.played, played, setting)
            self.assertEqual(self.spoken(), [], setting)
            self.assertEqual(self.overlay.of("flash")[-1]["text"], "done", setting)

    def test_voice_off_or_the_session_muted_shows_it_and_plays_nothing(self):
        hub = self.make()
        hub.mute_session("alpha", True)
        hub.on_event(ev("Stop", last_assistant_message="x"))
        open(self.cfg.mute_file, "w").close()
        hub.mute_session("alpha", False)
        hub.on_event(ev("Stop", last_assistant_message="x"))
        self.assertNotIn("done", hub.sounds.played)
        self.assertEqual(self.spoken(), [])
        self.assertEqual([f["text"] for f in self.overlay.of("flash")][-2:], ["Nightly export is done"] * 2)

    def test_a_turn_being_stopped_says_nothing(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit", prompt="go"))
        with hub.lock:
            self.assertTrue(hub._stop_turn(hub.sessions.by_id["s1"]))
        hub.on_event(ev("Stop", last_assistant_message="x"))
        self.assertNotIn("done", hub.sounds.played)
        self.assertEqual(self.spoken(), [])

    def test_the_setting_is_in_the_window(self):
        import settings
        keys = [item["key"] for _, items in settings.SECTIONS for item in items]
        self.assertIn("unspoken_end", keys)

    def test_the_done_sound_has_a_shape_of_its_own(self):
        self.assertIn("done", sounds.TONES)
        self.assertNotIn(sounds.TONES["done"], [t for name, t in sounds.TONES.items() if name != "done"])


class UsageLimitSaysWhen(HubCase):
    LAST = ("You've hit your monthly spend limit · raise it at https://claude.ai/settings/usage "
            "· your 5-hour limit resets 4:20am (America/New_York)")

    def test_back_at_the_reset_time(self):
        self.make()
        self.hub.on_event(ev("StopFailure", error="rate_limit", last_assistant_message=self.LAST))
        self.assertEqual(self.spoken(), ["Usage limit reached. Back at 4:20 AM."])

    def test_without_a_time(self):
        self.make(limit_once=False)
        for sid, extra in (("a", dict(error="rate_limit", last_assistant_message="Limit reached")), ("b", dict(error="unknown")),
                           ("c", {}), ("d", dict(error="server_error"))):
            self.hub.on_event(ev("StopFailure", sid=sid, cwd=f"/w/{sid}", **extra))
        self.assertEqual(self.spoken(), ["Usage limit reached.", "My turn failed. The terminal says why.",
                                         "My turn failed. The terminal says why.", "I hit an error: server error"])


if __name__ == "__main__":
    unittest.main()
