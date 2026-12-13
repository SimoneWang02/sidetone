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
import base  # noqa: E402
from test_hub import FakeOverlay, FakeRecorder, FakeSounds, FakeTranscriber, HubCase, ask, ev, tag, wait_for  # noqa: E402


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


class TheFirstPassAfterALoad(unittest.TestCase):
    """On the graphics card the first pass after a load takes 0.65 s, every later one 0.2 s: that
    first pass is made on silence while the key is still held, not on the user's words."""

    def load(self, ready="", warm_fails=False):
        passes = []

        def transcribe(audio, **options):
            if warm_fails:
                raise RuntimeError("CUDA failed with error out of memory")
            passes.append((len(audio), options.get("vad_filter")))
            return iter([]), None

        def model(name, device, compute_type):
            return types.SimpleNamespace(model=None, transcribe=transcribe)

        t = stt.Transcriber("small", "en,it", "auto")
        with unittest.mock.patch("faster_whisper.WhisperModel", model), \
                unittest.mock.patch.object(stt, "gpu_ready", lambda roots=None: ready):
            t.load()
        return t, passes

    def test_on_the_card_the_model_makes_one_pass_on_silence_as_it_loads(self):
        t, passes = self.load()
        self.assertEqual(passes, [(stt.RATE, False)])

    def test_on_the_processor_it_does_not(self):  # 0.7 s spent there saved 0.05 s
        t, passes = self.load(ready="no NVIDIA graphics card found")
        self.assertEqual(passes, [])

    def test_a_warm_up_that_fails_leaves_the_model_loaded(self):
        t, passes = self.load(warm_fails=True)
        self.assertIsNotNone(t._model)


class WarmingTheVoice(unittest.TestCase):
    """After a break WSL takes back the pages of the libraries the voice runs on, and the first
    line read them from disk again. A prompt sent means a line is likely soon: warm up then."""

    def engine(self):
        e = tts.KokoroEngine("", 1.0, "clone:Mine")
        e.kokoro, e.voices = object(), {"af_heart", "am_adam"}
        e.made = []
        e._make = lambda text, voice: e.made.append((text, voice)) or b"\0\0"
        e._ready = ("Next.", "am_adam", b"\1\1")
        return e

    def test_not_within_five_minutes_of_a_sentence_made(self):  # the voice's pages are still there
        e = self.engine()
        e.made_at = time.monotonic() - e.QUIET + 5
        e.warm()
        self.assertEqual(e.made, [])
        e.made_at -= 10
        e.warm()
        self.assertEqual(e.made, [("Ready.", "af_heart")])

    def test_only_a_line_of_kokoro_holds_it_off(self):  # a copied voice or a recording does not touch its libraries
        made = []
        e = tts.KokoroEngine("", 1.0, "af_heart")
        e.kokoro = types.SimpleNamespace(create=lambda text, **_: made.append(text) or (np.zeros(24, np.float32), 24000))
        e.voices, e.clones = {"af_heart"}, {"clone:Mine": ""}
        e._clone_pcm = lambda text, voice: b"\0\0"
        e._make("Hello.", "clone:Mine")
        e.warm()
        self.assertEqual(made, ["Ready."])
        e.warm()
        self.assertEqual(made, ["Ready."])

    def test_two_prompts_at_once_make_it_once(self):
        e = self.engine()
        e._make = lambda text, voice: e.made.append((text, voice)) or setattr(e, "made_at", time.monotonic())
        with e._making:  # a line is being made: both wait for it
            both = [threading.Thread(target=e.warm) for _ in range(2)]
            for t in both:
                t.start()
            time.sleep(0.2)
        for t in both:
            t.join(5)
        self.assertEqual(e.made, [("Ready.", "af_heart")])

    def test_the_engine_makes_a_short_sentence_and_keeps_what_was_made_ahead(self):
        e = self.engine()
        e.warm()
        self.assertEqual(e.made, [("Ready.", "af_heart")])  # a voice of Kokoro's own, not a copied one
        self.assertEqual(e._ready, ("Next.", "am_adam", b"\1\1"))

    def test_not_before_the_voice_is_loaded(self):
        e = self.engine()
        e.kokoro = None
        e.warm()
        self.assertEqual(e.made, [])

    def test_the_queue_warms_only_when_nothing_is_being_said(self):
        warmed = threading.Event()
        engine = tts.NullEngine(duration=0.3)
        engine.warm = warmed.set
        queue = tts.SpeechQueue(engine)
        self.addCleanup(queue.close)
        queue.put(tts.Utterance(text="Now.", voice="af_heart", session="a"))
        self.assertTrue(wait_for(lambda: queue.current is not None))
        queue.warm()
        self.assertFalse(warmed.wait(0.1))
        self.assertTrue(queue.wait_idle(5))
        queue.pause()  # you are talking: a line that comes now waits
        queue.put(tts.Utterance(text="Later.", voice="af_heart", session="a"))
        queue.warm()
        self.assertFalse(warmed.wait(0.1))
        queue.resume()
        self.assertTrue(queue.wait_idle(5))
        queue.warm()
        self.assertTrue(warmed.wait(2))


class DroppedByItsSource(unittest.TestCase):
    def test_a_line_cut_by_the_talk_key_and_then_dropped_by_its_source_does_not_come_back(self):
        engine = tts.NullEngine(duration=0.5)
        queue = tts.SpeechQueue(engine)
        self.addCleanup(queue.close)
        queue.put(tts.Utterance(text="Api is working.", voice="af_heart", kind="notice", src="roll_call"))
        self.assertTrue(wait_for(lambda: queue.current is not None))
        queue.pause()  # the talk key cuts it
        queue.drop_src("roll_call")  # pressed again during the hold: it starts over
        queue.put(tts.Utterance(text="Two are working.", voice="af_heart", kind="notice", src="roll_call"))
        queue.resume()
        self.assertTrue(queue.wait_idle(5))
        self.assertEqual([text for text, _ in engine.spoken], ["Api is working.", "Two are working."])


class APromptWarmsTheVoice(HubCase):
    def test_a_prompt_warms_it_unless_a_sentence_was_made_in_the_last_five_minutes(self):
        made = []
        e = tts.KokoroEngine("", 1.0, "af_heart")
        e.kokoro = types.SimpleNamespace(create=lambda text, **_: made.append(text) or (np.zeros(24, np.float32), 24000))
        e.voices = {"af_heart"}
        hub = self.make()
        self.engine.warm = e.warm
        hub.on_event(ev("UserPromptSubmit", prompt="first"))
        self.assertTrue(wait_for(lambda: made == ["Ready."]), made)
        hub.on_event(ev("UserPromptSubmit", prompt="again"))
        time.sleep(0.2)
        self.assertEqual(made, ["Ready."])
        e.made_at -= e.QUIET
        hub.on_event(ev("UserPromptSubmit", prompt="after a break"))
        self.assertTrue(wait_for(lambda: made == ["Ready.", "Ready."]), made)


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


class WhereTalkingMeetsTheRest(HubCase):
    """The talk key held while something else is under way: a line, a prompt, the mute key."""

    def make(self, duration=0.0, **kw):
        hub = super().make(duration, followup_delay=0.0, talk_tail=0, label="never", **kw)
        hub.overlay = self.overlay = FakeOverlay()
        hub.recorder, hub.transcriber = FakeRecorder(), FakeTranscriber()
        self.addCleanup(setattr, base, "TAP", base.TAP)
        self.addCleanup(setattr, base, "MIN_SHOWN", base.MIN_SHOWN)
        base.TAP = base.MIN_SHOWN = 0
        hub.on_event(ev("SessionStart", sid="a", cwd="/w/a"))
        hub.on_event(ev("SessionStart", sid="b", cwd="/w/b"))
        return hub

    def test_a_tap_that_moves_the_focus_between_the_two_presses_of_clear_only_asks_again(self):
        hub = self.make(talk_tap="next")
        base.TAP = 10  # every press here is a tap
        hub.talk_target = "a"
        hub.clear_key()
        self.assertEqual(self.overlay.of("banner")[-1]["text"], "Clear a?")
        self.assertTrue(hub.talk_start())
        hub.talk_end()
        self.assertEqual(hub.talk_target, "b")
        hub.clear_key()  # within the 3 s, but the focus is on b now
        self.assertEqual(self.overlay.of("banner")[-1]["text"], "Clear b?")
        self.assertEqual(hub._clearing, {})

    def test_a_prompt_of_another_session_is_still_said_after_you_talked(self):
        hub = self.make()
        hub.request_permission(ask(sid="a", cwd="/w/a"))
        hub.listen("b")
        hub.talk_target = "b"
        self.assertTrue(hub.talk_start())
        hub.on_event(ev("Notification", sid="a", cwd="/w/a", notification_type="permission_prompt"))
        hub.transcriber.text = "Run the linter too."
        hub.talk_end()
        self.assertTrue(wait_for(lambda: not hub._transcribing))
        self.assertIn("Permission needed: Run tests", self.spoken())

    def test_the_mute_key_while_you_talk_silences_what_waited_and_the_words_still_go(self):
        hub = self.make(duration=0.3)
        hub.sounds = FakeSounds()
        listener = hub.listen("a")
        hub.on_display(ev("MessageDisplay", sid="a", cwd="/w/a", delta=tag("A is talking.")))
        self.assertTrue(wait_for(lambda: self.engine.spoken))  # A has begun: the key cuts it
        hub.talk_target = "a"
        self.assertTrue(hub.talk_start())  # cuts A's line
        hub.on_display(ev("MessageDisplay", sid="b", cwd="/w/b", delta=tag("B finished.")))
        hub.toggle_mute()
        hub.transcriber.text = "Add a test."
        hub.talk_end()
        self.assertTrue(listener.wake.wait(3))
        self.assertEqual(hub.collect(listener), "Add a test.")
        self.assertEqual(self.spoken(), ["A is talking."])  # only the part before the key: nothing after it
        hub.toggle_mute()
        time.sleep(0.1)
        self.assertEqual(self.spoken(), ["A is talking."])  # turned on again, nothing old comes back

    def test_the_cancel_key_while_you_talk_brings_back_every_line_that_waited(self):
        hub = self.make(duration=0.2)
        hub.on_display(ev("MessageDisplay", sid="a", cwd="/w/a", delta=tag("A is talking.")))
        self.assertTrue(wait_for(lambda: self.engine.spoken))  # A has begun: the key cuts it
        hub.talk_target = "b"
        self.assertTrue(hub.talk_start())
        hub.on_display(ev("MessageDisplay", sid="b", cwd="/w/b", delta=tag("B finished.")))
        hub.on_event(ev("SessionStart", sid="c", cwd="/w/c"))
        hub.on_display(ev("MessageDisplay", sid="c", cwd="/w/c", delta=tag("C failed.")))
        hub.cancel()
        self.assertFalse(hub.recorder.recording)
        self.assertEqual(sorted(self.spoken()), sorted(["A is talking.", "A is talking.", "B finished.", "C failed."]))

    def test_words_for_a_session_whose_turn_ends_while_you_talk_reach_it_once(self):
        hub = self.make()
        hub.on_event(ev("UserPromptSubmit", sid="a", cwd="/w/a", prompt="go"))
        listener = hub.listen("a")
        hub.talk_target = "a"
        self.assertTrue(hub.talk_start())
        hub.on_event(ev("Stop", sid="a", cwd="/w/a", last_assistant_message=tag("A is done.")))
        hub.transcriber.text = "Now the docs."
        hub.talk_end()
        self.assertTrue(listener.wake.wait(3))
        self.assertEqual(hub.collect(listener), "Now the docs.")
        self.assertEqual(hub.followups.get("a", []), [])
        # Each once. Their order is the queue's: "A is done." first if it was already being said
        # when the words were sent, as with a real transcription; "Sent." first if both waited.
        self.assertCountEqual(self.spoken(), ["A is done.", "Sent."])

    def test_words_for_a_session_whose_turn_ends_while_they_are_written_down_reach_it_once(self):
        hub = self.make()
        hub.transcriber.seconds = 0.3
        hub.on_event(ev("UserPromptSubmit", sid="a", cwd="/w/a", prompt="go"))
        listener = hub.listen("a")
        hub.talk_target = "a"
        hub.transcriber.text = "Now the docs."
        self.assertTrue(hub.talk_start())
        hub.talk_end()
        time.sleep(0.1)
        hub.on_event(ev("Stop", sid="a", cwd="/w/a", last_assistant_message=tag("A is done.")))
        self.assertTrue(listener.wake.wait(3))
        self.assertEqual(hub.collect(listener), "Now the docs.")
        self.assertTrue(wait_for(lambda: not hub._transcribing))
        self.assertEqual(hub.followups.get("a", []), [])


    def test_a_second_recording_does_not_bring_back_the_sent_of_the_first(self):
        hub = self.make(duration=0.3, talk_feedback="words")  # the default, "sound", plays a sound instead where it can
        hub.listen("a")
        hub.listen("b")
        for words, to in (("Add a test.", "a"), ("And you the docs.", "b")):
            hub.transcriber.text, hub.talk_target = words, to
            self.assertTrue(hub.talk_start())
            hub.talk_end()
            self.assertTrue(wait_for(lambda: not hub._transcribing))
            if to == "a":
                self.assertTrue(wait_for(lambda: hub.speech.current is not None))  # "Sent." is being said
        self.assertEqual(self.spoken().count("Sent."), 2, self.spoken())

if __name__ == "__main__":
    unittest.main()
