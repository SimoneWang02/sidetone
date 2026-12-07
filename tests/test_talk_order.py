"""Two things at once around push-to-talk.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests -p test_talk_order.py
"""
import test_hub  # the module, not its classes: a class named here would have its tests run again
from test_hub import ev, wait_for


class TwoRecordings(test_hub.HubCase):
    def test_a_recording_written_down_meanwhile_does_not_lend_its_words_to_the_one_before(self):
        """A session gets the words as the transcriber marked them, and those were read from it
        only after the recording had been logged and kept: a second recording written down
        in that moment gave its words to the first one's session."""
        hub = self.make(talk_feedback="none", keep_recordings=True)
        hub.on_event(ev("SessionStart"))
        listener = hub.listen("s1", "/work/alpha")
        transcriber = hub.transcriber = test_hub.FakeTranscriber()
        transcriber.marked = "also add a test (?)"
        hub._keep_recording = lambda *a: setattr(transcriber, "marked", "words for another session")
        hub._transcribe(b"\0\0" * 1600, "s1")
        self.assertTrue(wait_for(listener.wake.is_set))
        self.assertEqual(hub.collect(listener), "also add a test (?)")
