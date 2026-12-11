"""What voice.log says about timing has to be what happened."""
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
from tts import KokoroEngine  # noqa: E402


class FirstSound(unittest.TestCase):
    def test_a_long_first_sentence_does_not_count_as_a_long_wait(self):
        # The player takes a sentence at the speed it plays it, so writing eight seconds of sound
        # to it takes seconds. That is playing, not waiting: the log said 3 to 8 s for lines
        # whose sound had started within one.
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        with open(os.path.join(tmp, "paplay"), "w") as f:
            f.write("#!/bin/sh\nsleep 0.6\ncat > /dev/null\n")  # a player that is slow to take what it is given
        os.chmod(os.path.join(tmp, "paplay"), 0o755)
        engine = KokoroEngine("", 1.0, "any")
        engine.voices = {"any"}
        engine._pcm = lambda text, voice: b"\0" * 400_000  # more than a pipe holds
        with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ["PATH"]}):
            first = engine.speak(["A long first sentence."], "any")
        self.assertIsNotNone(first)
        self.assertLess(first, 0.3)

    def test_the_next_lines_first_part_is_made_while_this_one_ends(self):
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        with open(os.path.join(tmp, "paplay"), "w") as f:
            f.write("#!/bin/sh\ncat > /dev/null\n")
        os.chmod(os.path.join(tmp, "paplay"), 0o755)
        engine = KokoroEngine("", 1.0, "any")
        engine.voices = {"any"}
        made = []
        engine._make = lambda text, voice: made.append(text) or b"\0" * 100
        engine.upcoming = lambda: ("Next.", "any")
        with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ["PATH"]}):
            engine.speak(["First."], "any")
            self.assertEqual(made, ["First.", "Next."])
            engine.upcoming = lambda: ("Third.", "any")  # another line came first
            engine.speak(["Other.", "More."], "any")
        self.assertEqual(made, ["First.", "Next.", "Other.", "More.", "Third."])
        with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ["PATH"]}):
            engine.speak(["Third.", "End."], "any")  # made already: not made again
        self.assertEqual(made[5:], ["End.", "Third."])

    def test_the_queue_tells_the_engine_which_line_comes_next(self):
        import time
        import tts
        queue = tts.SpeechQueue(tts.NullEngine(duration=0.3), label_for=lambda u: "web app")
        self.addCleanup(queue.close)
        queue.put(tts.Utterance(text="Now.", voice="af_heart", session="a"))
        deadline = time.monotonic() + 5
        while queue.current is None and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIsNone(queue.engine.upcoming())  # nothing waits
        queue.put(tts.Utterance(text="Done. Tests pass.", voice="bf_emma", session="b"))
        queue.put(tts.Utterance(text="Need you.", voice="am_adam", session="c", kind="needs_you", label=""))
        self.assertEqual(queue.engine.upcoming(), ("Need you.", "am_adam"))  # the urgent one goes first
        queue.drop_session("c")
        self.assertEqual(queue.engine.upcoming(), ("web app.", "bf_emma"))  # its label is said first

    def test_a_line_counts_as_heard_once_its_last_word_has_played(self):
        import time
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        with open(os.path.join(tmp, "paplay"), "w") as f:
            f.write("#!/bin/sh\ncat > /dev/null\n")
        os.chmod(os.path.join(tmp, "paplay"), 0o755)
        engine = KokoroEngine("", 1.0, "any")
        engine.voices = {"any"}
        engine._pcm = lambda text, voice: b"\0" * (2 * engine.RATE)  # a second of sound each
        engine.arm()
        self.assertEqual(engine.heard_at, float("inf"))
        started = time.monotonic()
        with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ["PATH"]}):
            engine.speak(["One.", "Two."], "any")
        # 0.1 s before, 1 s, 0.15 s between, 1 s, and the player's 0.3 s; not the 0.3 s after
        self.assertAlmostEqual(engine.heard_at - started, 2.55, delta=0.1)
        engine.arm()
        self.assertEqual(engine.heard_at, float("inf"))

    def test_a_line_cut_after_it_was_heard_is_not_said_again(self):
        import time
        import tts
        queue = tts.SpeechQueue(tts.NullEngine(duration=0.4))
        self.addCleanup(queue.close)
        said = []
        queue.on_done = lambda u, label, waited, first, outcome: said.append((u.text, outcome))
        for heard in (False, True):
            queue.put(tts.Utterance(text=f"Heard {heard}.", voice="af_heart", session="a"))
            deadline = time.monotonic() + 5
            while queue.current is None and time.monotonic() < deadline:
                time.sleep(0.01)
            queue.engine.heard_at = time.monotonic() - 1 if heard else float("inf")
            queue.pause()  # a tap of the talk key
            queue.resume()
            self.assertTrue(queue.wait_idle(5))
        self.assertEqual(said, [("Heard False.", "cut"), ("Heard False.", "spoken"), ("Heard True.", "spoken")])


if __name__ == "__main__":
    unittest.main()


class WhereTheVoiceIsMade(unittest.TestCase):
    """Kokoro on the graphics card when it can be, else on the processor (`voice_device`)."""

    def session(self, device, providers=("CUDAExecutionProvider", "CPUExecutionProvider"), libraries="", fails=False):
        import onnxruntime
        made = []

        class Session:
            def __init__(self, path, sess_options=None, providers=()):
                if fails and providers[0] == "CUDAExecutionProvider":
                    raise RuntimeError("CUDA failure 2: out of memory")
                made.append(list(providers))
                self.providers = list(providers)

            def get_providers(self):
                return self.providers

        engine = KokoroEngine("", 1.0, "af_heart", device=device)
        with mock.patch.object(onnxruntime, "InferenceSession", Session), \
                mock.patch.object(onnxruntime, "get_available_providers", lambda: list(providers)), \
                mock.patch("gpu.load", lambda parts=None, roots=None: libraries):
            engine._session("model.onnx")
        return engine, made

    def test_the_card_when_it_can(self):
        for device in ("auto", "gpu"):
            engine, made = self.session(device)
            self.assertEqual(made, [["CUDAExecutionProvider", "CPUExecutionProvider"]])
            self.assertEqual((engine.running, engine.why_not_gpu), ("the graphics card", ""))

    def test_else_the_processor_and_why(self):
        engine, made = self.session("auto", providers=("CPUExecutionProvider",))
        self.assertEqual((made, engine.running), ([["CPUExecutionProvider"]], "the processor"))
        self.assertEqual(engine.why_not_gpu, "onnxruntime-gpu is not installed")
        engine, made = self.session("gpu", libraries="NVIDIA's cufft not installed")
        self.assertEqual((made, engine.why_not_gpu), ([["CPUExecutionProvider"]], "NVIDIA's cufft not installed"))
        engine, made = self.session("gpu", fails=True)
        self.assertEqual(made, [["CPUExecutionProvider"]])
        self.assertIn("out of memory", engine.why_not_gpu)
        engine, made = self.session("cpu")
        self.assertEqual((made, engine.why_not_gpu), ([["CPUExecutionProvider"]], ""))  # the card never asked

    def test_the_libraries_each_part_needs(self):
        import gpu
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "cublas", "lib"))
            open(os.path.join(root, "cublas", "lib", "libcublas.so.12"), "w").close()
            self.assertEqual(gpu.load(gpu.WHISPER_PARTS, [root]), "NVIDIA's cudnn not installed")
            self.assertIn("cuda_runtime", gpu.load(gpu.VOICE_PARTS, [root]))
