"""Speech in and out where things meet: two recordings at once, lines cut and stopped."""
import os
import sys
import threading
import time
import types
import unittest
import unittest.mock

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
import stt  # noqa: E402
import tts  # noqa: E402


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


class FreeingTheModelWhileItWorks(unittest.TestCase):
    """The model is let go 10 minutes after the last recording (`whisper_unload_minutes`); that
    timer ends only when the next recording is written down, so it can fire during one."""

    def test_a_recording_being_written_down_keeps_its_model(self):
        listener = stt.Transcriber("small", "en,it")
        inside, go = threading.Event(), threading.Event()

        class Whisper:
            def detect_language(self, audio):  # the first look: which of the two languages
                inside.set()
                go.wait(5)
                return "it", 0.95, [("it", 0.95), ("en", 0.05)]

            def transcribe(self, audio, language, **options):
                return [types.SimpleNamespace(text="Ciao.", avg_logprob=-0.2, tokens=[1])], types.SimpleNamespace(language=language)

        listener._model = Whisper()
        got = []
        writing = threading.Thread(target=lambda: got.append(listener.transcribe(bytes(stt.RATE * 2))))
        writing.start()
        self.assertTrue(inside.wait(5))
        timer = threading.Thread(target=listener.unload)
        timer.start()
        timer.join(0.3)  # where nothing holds it back, the model is gone by now
        go.set()
        writing.join(5)
        timer.join(5)
        self.assertEqual(got, ["Ciao."])
        self.assertIsNone(listener._model)  # and let go once the recording is done


class ALongMixedRecording(unittest.TestCase):
    """Each stretch of speech is looked at as 30 s of sound: the model's working memory for one is
    about 100 MB on `small`, so a long take with many pauses must not go through all at once."""

    def test_its_stretches_go_through_the_model_one_at_a_time(self):
        listener = stt.Transcriber("small", "en,it")
        batches = []

        class Inside:
            seen = 0

            def detect_language(self, encoded):  # the stretches alternate between Italian and English
                Inside.seen += len(encoded)
                return [[("<|it|>" if i % 2 else "<|en|>", 0.99)] for i in range(Inside.seen - len(encoded), Inside.seen)]

        listener._model = types.SimpleNamespace(
            feature_extractor=lambda audio: np.zeros((80, 100), dtype=np.float32),
            encode=lambda features: batches.append(len(features)) or list(features),
            model=Inside())
        spans = [{"start": i * 32000, "end": i * 32000 + 24000} for i in range(60)]  # 60 stretches, 2 s apart
        with unittest.mock.patch("faster_whisper.vad.get_speech_timestamps", return_value=spans):
            found = listener._runs(np.zeros(60 * 32000, dtype=np.float32))
        self.assertEqual(sum(batches), 60)  # every stretch was looked at
        self.assertEqual(max(batches), 1, batches)
        self.assertEqual(len(found), 60)  # one language after the other: no run joined


class TalkingWhileLinesWait(unittest.TestCase):
    def test_a_line_that_came_while_you_talked_has_not_waited_less_than_nothing(self):
        waited = {}
        queue = tts.SpeechQueue(tts.NullEngine(), on_done=lambda u, label, w, first, outcome: waited.update({u.text: w}))
        self.addCleanup(queue.close)
        queue.pause()
        before = time.monotonic()
        while time.monotonic() - before < 0.3:  # talking
            time.sleep(0.01)
        queue.put(tts.Utterance(text="Came while you talked.", voice="af_heart", session="b"))
        time.sleep(0.05)
        queue.resume()
        self.assertTrue(queue.wait_idle(5))
        self.assertGreaterEqual(waited["Came while you talked."], 0.0)


if __name__ == "__main__":
    unittest.main()
