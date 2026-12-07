"""Speech in and out where things meet: two recordings at once, lines cut and stopped."""
import os
import sys
import threading
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
import stt  # noqa: E402


class TwoRecordingsAtOnce(unittest.TestCase):
    """A second hold of the talk key can end while the first recording is still being written down."""

    def test_each_recording_keeps_its_own_language(self):
        listener = stt.Transcriber("small", "en,it")
        named = listener._named = stt.Named(None, listener.languages)
        inside = {"Ciao.": threading.Event(), "Hello.": threading.Event()}
        go = {"Ciao.": threading.Event(), "Hello.": threading.Event()}

        class Whisper:
            def transcribe(self, audio, language, **options):
                text = "Ciao." if len(audio) > 20000 else "Hello."
                named.heard, named.sure = ("it" if text == "Ciao." else "en"), 0.99  # as detect_language does
                inside[text].set()
                go[text].wait(5)
                return [types.SimpleNamespace(text=text, avg_logprob=-0.2, tokens=[1])], types.SimpleNamespace(language=language)

        listener._model = Whisper()
        got = {}

        def run(seconds):
            text = listener.transcribe(bytes(int(stt.RATE * 2 * seconds)))
            got[text] = listener.heard

        first = threading.Thread(target=run, args=(3,))
        first.start()
        self.assertTrue(inside["Ciao."].wait(5))
        second = threading.Thread(target=run, args=(1,))
        second.start()
        inside["Hello."].wait(0.5)  # where nothing keeps them apart, the second is in the model by now
        go["Ciao."].set()
        first.join(5)
        go["Hello."].set()
        second.join(5)
        self.assertEqual(got, {"Ciao.": "it", "Hello.": "en"})


if __name__ == "__main__":
    unittest.main()
