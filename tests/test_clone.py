"""Voices copied from recordings (hub/clone.py, Pocket TTS in hub/tts.py): the example clip, the
recordings picked, and a copied voice made, renamed and removed through the hub. Pocket itself
is stood in for.

Run: ~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import unittest.mock
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "hub"))
import clone  # noqa: E402
import settings  # noqa: E402
import tts  # noqa: E402
from hub import Config, Hub  # noqa: E402
from tts import NullEngine  # noqa: E402

RATE = 16000  # what push-to-talk records


def tone(seconds, rate=RATE, level=0.5):
    return level * np.sin(np.arange(int(seconds * rate)) * 2 * np.pi * 220 / rate)


def quiet(seconds, rate=RATE):
    return np.zeros(int(seconds * rate))


def write(path, samples, rate=RATE):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return path


class FakePocket:
    sample_rate = 24000

    def __init__(self, refuse=False):
        self.refuse, self.states = refuse, []

    def get_state_for_audio_prompt(self, path):
        if self.refuse:
            raise ValueError("We could not download the weights ... go to https://huggingface.co/kyutai/pocket-tts")
        self.states.append(path)
        return path

    def generate_audio(self, state, text):
        return unittest.mock.Mock(numpy=lambda: np.full(2400, 0.25, dtype=np.float32))


class Example(unittest.TestCase):
    def test_the_key_clicks_knocks_and_pauses_are_cut(self):
        click = np.concatenate([quiet(0.05), tone(0.05, level=0.9), quiet(0.25)])  # inside the first 0.35 s
        knock = tone(0.1)  # under 0.25 s: not a word
        recording = np.concatenate([click, quiet(0.5), tone(1.0), quiet(0.6), knock, quiet(0.6), tone(1.5), quiet(0.6), tone(0.3, level=0.9)])
        parts = clone.speech((recording * 32767).astype(np.int16), RATE)
        self.assertEqual(len(parts), 2)
        for part, seconds in zip(parts, (1.0, 1.5)):  # each with about 0.12 s kept on both sides
            self.assertAlmostEqual(len(part) / RATE, seconds + 0.24, delta=0.05)

    def test_up_to_fifteen_seconds_from_the_files_in_turn_at_the_voices_rate(self):
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        files = [write(os.path.join(tmp, f"{i}.wav"), np.concatenate([quiet(0.5), tone(6), quiet(0.7)])) for i in range(4)]
        pcm = clone.example(files)
        self.assertEqual(len(pcm) / 2 / clone.RATE, clone.MAX_SECONDS)
        self.assertAlmostEqual(np.abs(np.frombuffer(pcm, "<i2")).max() / 32767, 0.9, delta=0.01)  # evened out

    def test_an_uploaded_stereo_recording_is_heard_as_one_channel(self):
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        mono = np.concatenate([quiet(0.5), tone(6), quiet(0.7)])
        path = os.path.join(tmp, "phone.wav")
        with wave.open(path, "wb") as w:  # most recordings made elsewhere have two channels
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(44100)
            both = np.repeat(np.interp(np.arange(0, len(mono), RATE / 44100), np.arange(len(mono)), mono), 2)
            w.writeframes((both * 32767).astype("<i2").tobytes())
        self.assertAlmostEqual(clone.speech_seconds(path), 6.24, delta=0.1)
        self.assertAlmostEqual(len(clone.example([path])) / 2 / clone.RATE, 6.24, delta=0.1)

    def test_a_long_stereo_upload_is_read_in_little_more_memory_than_its_samples(self):
        # An upload is read whole; averaging its channels in float64 needed 3.5 times its samples
        # (a 10-minute 48 kHz stereo file: 416 MB at the peak, more than the speech cut after it).
        import shutil
        import tracemalloc

        tmp = tempfile.mkdtemp(prefix="cs-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "talk.wav")
        samples = (np.sin(np.arange(48000 * 20) / 30) * 8000).astype("<i2").repeat(2)
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes(samples.tobytes())
        tracemalloc.start()
        try:
            one, _ = clone.sndfile.read(path)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(len(one), 48000 * 20)
        self.assertLess(peak, 3 * samples.nbytes)

    def test_too_little_speech_is_said_so(self):
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        short = write(os.path.join(tmp, "a.wav"), np.concatenate([quiet(0.5), tone(2), quiet(0.7)]))
        with self.assertRaisesRegex(ValueError, "too little speech"):
            clone.example([short])

    def test_the_newest_english_recordings_of_six_to_fifteen_seconds_ticked_until_fifteen(self):
        tmp = tempfile.mkdtemp(prefix="cs-test-")
        rows = [("a.wav", "en", 8), ("b.wav", "it", 8), ("c.wav", "en", 30), ("d.wav", "en", 3),
                ("e.wav", "en", 7), ("f.wav", "en", 9), ("gone.wav", "en", 9)]
        with open(os.path.join(tmp, "list.jsonl"), "w") as f:
            for name, lang, seconds in rows:
                if name != "gone.wav":
                    open(os.path.join(tmp, name), "w").close()
                f.write(json.dumps({"file": name, "text": name, "language": lang, "seconds": seconds}) + "\n")
        found = clone.recordings(tmp)
        self.assertEqual([(r["file"], r["ticked"]) for r in found], [("f.wav", True), ("e.wav", True), ("a.wav", False)])
        self.assertEqual(clone.recordings(os.path.join(tmp, "none")), [])


class Copied(unittest.TestCase):
    def make(self, pocket=None):
        self.tmp = tempfile.mkdtemp(prefix="cs-test-")
        self.cfg = Config(run=self.tmp, state=self.tmp, engine="null", usage_shown=False,
                          mute_file=os.path.join(self.tmp, "voice-off"),
                          config_path=os.path.join(self.tmp, "config", "config.json"),
                          sessions_dir=os.path.join(self.tmp, "claude-sessions"))
        self.hub = Hub(self.cfg, NullEngine(0.0))
        self.addCleanup(self.hub.speech.close)
        self.engine = tts.KokoroEngine(self.tmp, 1.0, "af_heart", os.path.join(self.tmp, "voices"))
        self.engine._pocket = pocket or FakePocket()
        self.hub.speech.engine = self.engine
        self.files = [write(os.path.join(self.tmp, f"{i}.wav"), np.concatenate([quiet(0.5), tone(5), quiet(0.7)])) for i in range(2)]
        patch = unittest.mock.patch.object(clone, "has_pocket", lambda: True)
        patch.start()
        self.addCleanup(patch.stop)
        return self.hub

    def test_a_voice_copied_is_kept_as_its_example_and_spoken_as_english(self):
        hub = self.make()
        self.assertIsNone(hub.clone_voice("My Voice", self.files))
        self.assertTrue(self.engine.has("clone:My Voice"))
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "voices", "My Voice.wav")))
        self.assertEqual(self.engine._pocket.states, [os.path.join(self.tmp, "voices", "My Voice.wav")])  # loaded at once
        self.assertEqual(len(self.engine._pcm("Hello there.", "clone:My Voice")), 2400 * 2)
        self.assertIn("clone:My Voice", hub.voices()["custom"])
        self.assertIn("clone:My Voice", settings.catalog(hub)["en"])
        self.assertEqual(settings.voice_label("clone:My Voice"), ("My Voice", "Copied from recordings"))
        again = tts.KokoroEngine(self.tmp, 1.0, "af_heart", os.path.join(self.tmp, "voices"))
        again.reload_custom()  # as the hub does when it starts
        self.assertTrue(again.has("clone:My Voice"))

    def test_names_are_checked(self):
        hub = self.make()
        self.assertIn("1 to 32", hub.clone_voice("", self.files))
        self.assertIn("1 to 32", hub.clone_voice("../up", self.files))
        self.assertIsNone(hub.clone_voice("Mine", self.files))
        self.assertIn("already", hub.clone_voice("Mine", self.files))

    def test_without_kyutais_terms_accepted_no_voice_is_kept(self):
        hub = self.make(FakePocket(refuse=True))
        error = hub.clone_voice("Mine", self.files)
        self.assertIn("hf auth login", error)
        self.assertFalse(self.engine.has("clone:Mine"))
        self.assertEqual(os.listdir(os.path.join(self.tmp, "voices")), [])

    def test_without_files_the_kept_recordings_are_used(self):
        hub = self.make()
        self.assertIn("Keep My Recordings", hub.clone_voice("Mine"))
        folder = os.path.join(self.tmp, "recordings")
        os.makedirs(folder)
        write(os.path.join(folder, "r.wav"), np.concatenate([quiet(0.5), tone(7), quiet(0.7)]))
        with open(os.path.join(folder, "list.jsonl"), "w") as f:
            f.write(json.dumps({"file": "r.wav", "text": "hi", "language": "en", "seconds": 8.2}) + "\n")
        self.assertIsNone(hub.clone_voice("Mine"))

    def test_a_rename_reaches_everywhere_the_voice_is_used(self):
        hub = self.make()
        hub.clone_voice("Mine", self.files)
        hub.cfg.voice_pool[:] = ["af_heart", "clone:Mine"]
        self.assertIsNone(hub.set_voice("alpha", "clone:Mine"))  # given by hand: pinned
        hub.sessions.set_voice("beta", "clone:Mine")  # got it from the pool
        self.assertIsNone(hub.rename_voice("Mine", "Simone"))
        self.assertTrue(self.engine.has("clone:Simone"))
        self.assertFalse(self.engine.has("clone:Mine"))
        self.assertEqual(hub.cfg.voice_pool, ["af_heart", "clone:Simone"])
        self.assertEqual((hub.sessions.pinned["alpha"], hub.sessions.remembered["beta"]), ("clone:Simone", "clone:Simone"))
        with open(self.cfg.config_path) as f:
            saved = json.load(f)
        self.assertEqual((saved["voice_pool"], saved["voices"]["alpha"]), (["af_heart", "clone:Simone"], "clone:Simone"))
        self.assertEqual(len(self.engine._pcm("Hi.", "clone:Simone")), 4800)  # its state went with it
        self.assertEqual(len(self.engine._pocket.states), 1)
        self.assertIn("no voice", hub.rename_voice("Mine", "Other"))

    def test_removed(self):
        hub = self.make()
        hub.clone_voice("Mine", self.files)
        self.assertIsNone(hub.remove_voice("Mine"))
        self.assertFalse(self.engine.has("clone:Mine"))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "voices", "Mine.wav")))
        self.assertIn("no voice", hub.remove_voice("Mine"))



class Window(Copied):
    """The settings window's Your Voices and Clone a Voice (Voices section)."""

    def rows(self, section=""):
        """The rows of Voices and of the Clone a Voice page, or of one of them."""
        return {i["key"]: i for s in settings.describe(self.hub) if s["name"] in ((section,) if section else ("Voices", settings.CLONE_PAGE))
                for i in s["items"]}

    def wait(self):
        draft = settings._draft(self.hub)
        for _ in range(200):
            if not draft["busy"]:
                return draft
            import time
            time.sleep(0.02)
        self.fail("still busy")

    def kept(self, folder):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "list.jsonl"), "w") as f:
            for i, path in enumerate(self.files):
                os.replace(path, os.path.join(folder, f"{i}.wav"))
                f.write(json.dumps({"file": f"{i}.wav", "text": f"words {i}", "language": "en", "seconds": 6.2,
                                    "time": "2026-12-03T00:36:16-0500"}) + "\n")

    def test_a_voice_named_made_from_the_ticked_recordings_and_kept(self):
        hub = self.make()
        self.kept(os.path.join(self.tmp, "recordings"))
        rows = self.rows()
        self.assertEqual(rows["heading.yours"]["summary"], "None yet")
        page = next(s for s in settings.describe(hub) if s["name"] == settings.CLONE_PAGE)
        self.assertEqual(page["under"], "Voices")  # a page of its own, opened from Voices
        voices = self.rows("Voices")
        self.assertEqual((voices["clone.open"]["page"], voices["clone.open"]["primary"]), (settings.CLONE_PAGE, True))
        self.assertNotIn("clone.step1", voices)
        self.assertEqual([rows[k]["step"] for k in ("clone.step1", "clone.hear", "clone.name")], [1, 2, 3])
        recs = [k for k in rows if k.startswith("clone.drop.")]  # the ones in use, each with \u00d7
        self.assertEqual(len(recs), 2)
        self.assertEqual(rows[recs[0]]["help"], "6 s, Dec 3")
        self.assertTrue(rows[recs[0]]["voice"].startswith("rec:"))  # its ▶ plays the recording
        self.assertTrue(self.engine.has(rows[recs[0]]["voice"]))
        sent = len(hub.overlay.sent) if hasattr(hub.overlay, "sent") else 0
        self.assertIsNone(hub.set_setting("clone.name", "Simone"))
        with unittest.mock.patch.object(settings, "_show") as shown:
            self.assertIsNone(hub.set_setting("clone.keep", True))
            draft = self.wait()
            for _ in range(200):  # drawn again just after it stops being busy
                if shown.call_args == unittest.mock.call(hub, "Voices"):
                    break
                threading.Event().wait(0.01)
        self.assertEqual(draft["error"], "")
        shown.assert_called_with(hub, "Voices")  # kept: the window goes back to Your Voices
        self.assertTrue(self.engine.has("clone:Simone"))
        rows = self.rows()
        self.assertTrue(self.rows("Voices")["heading.yours"]["fold"])
        self.assertFalse(self.rows("Voices")["clone.open"]["primary"])  # blue only while there is none
        self.assertEqual((rows["rename.clone:Simone"]["value"], rows["rename.clone:Simone"]["button_key"]), ("Simone", "forget.clone:Simone"))
        self.assertEqual(rows["clone.name"]["value"], "")  # ready for the next one
        self.assertIsNone(hub.set_setting("rename.clone:Simone", "Mine"))
        self.assertIn("rename.clone:Mine", self.rows())
        self.assertIsNone(hub.set_setting("forget.clone:Mine", True))
        self.assertEqual(self.rows()["heading.yours"]["summary"], "None yet")

    def test_keep_wants_a_name_and_a_recording(self):
        hub = self.make()
        self.assertIn("Tick", hub.set_setting("clone.keep", True))
        self.kept(os.path.join(self.tmp, "recordings"))
        hub.set_setting("clone.name", "no/slash")
        self.assertIn("name", hub.set_setting("clone.keep", True))
        self.assertIn("name", self.rows()["clone.name"]["help"])  # said at step 3, where the name goes
        self.assertTrue(self.rows()["clone.name"]["warn"])

    def test_only_the_next_step_is_blue(self):
        hub = self.make()
        self.kept(os.path.join(self.tmp, "recordings"))
        now = lambda: [k for k in ("clone.step1", "clone.hear", "clone.name") if self.rows()[k]["now"]]
        rows = self.rows()
        self.assertGreater(rows["clone.step1"]["meter"], 0)  # the speech in what is ticked
        self.assertEqual(now(), ["clone.hear"])
        self.assertTrue(rows["clone.hear"]["primary"])
        hub.set_setting("clone.hear", True)
        self.assertEqual(self.wait()["error"], "")
        self.assertEqual(now(), ["clone.name"])
        self.assertEqual((self.rows()["clone.hear"]["button"], self.rows()["clone.name"]["primary"]), ("Play Again", True))
        first = next(k for k in self.rows() if k.startswith("clone.drop."))
        hub.set_setting(first, True)  # one taken out: hear it again first
        self.assertEqual(now(), ["clone.hear"])
        for k in [k for k in self.rows() if k.startswith("clone.drop.")]:
            hub.set_setting(k, True)
        self.assertEqual((now(), self.rows()["clone.step1"]["meter"]), (["clone.step1"], 0))

    def test_files_added_are_offered_ticked(self):
        hub = self.make()
        self.assertIsNone(hub.set_setting("clone.files", self.files[:1]))
        row = self.rows()[f"clone.drop.{self.files[0]}"]
        self.assertEqual((row["help"], row["inset"]), ("Uploaded", True))
        self.assertIsNone(hub.set_setting("clone.hear", True))
        self.assertEqual(self.wait()["error"], "")
        self.assertTrue(self.engine.has("clone:.draft"))
        self.assertNotIn("clone:.draft", hub.voices()["custom"])  # only heard, not one of yours

    def test_keep_takes_the_sample_heard_names_it_my_voice_and_ticks_it_first(self):
        hub = self.make()
        self.kept(os.path.join(self.tmp, "recordings"))
        hub.set_setting("clone.hear", True)
        self.assertEqual(self.wait()["error"], "")
        sample = self.engine.clones["clone:.draft"]
        with unittest.mock.patch.object(clone, "example", side_effect=AssertionError("made again")):
            hub.set_setting("clone.keep", True)  # the name box left empty
            self.assertEqual(self.wait()["error"], "")
        self.assertTrue(self.engine.has("clone:My Voice"))
        self.assertFalse(os.path.exists(sample))  # the sample itself, renamed
        self.assertEqual(hub.cfg.voice_pool[0], "clone:My Voice")
        self.assertEqual(settings.listed("en", [], ["af_heart", "clone:My Voice"])[0], "clone:My Voice")  # first under More Voices too
        self.assertEqual(settings.voice_tag(hub, "clone:My Voice")[0], "Clone")
        self.assertIn("first under English", self.rows("Voices")["rename.clone:My Voice"]["help"])
        self.assertIsNone(hub.set_setting("forget.clone:My Voice", True))
        self.assertNotIn("clone:My Voice", hub.cfg.voice_pool)  # no new project is given a voice that is gone
        self.assertEqual(hub.set_setting("forget.clone:My Voice", True)[0], "N")  # said as a sentence

    def test_upload_adds_to_the_list_and_brings_back_one_taken_out(self):
        hub = self.make()
        hub.cfg.keep_recordings = True
        self.kept(os.path.join(self.tmp, "recordings"))
        used = lambda: sorted(k[11:] for k in self.rows() if k.startswith("clone.drop."))
        kept = used()
        hub.set_setting(f"clone.drop.{kept[0]}", True)
        self.assertEqual(used(), kept[1:])  # out of the list; the file stays
        self.assertTrue(os.path.exists(kept[0]))
        self.assertEqual(self.rows()[f"clone.use.{kept[0]}"]["button"], "Undo")
        hub.set_setting(f"clone.use.{kept[0]}", True)
        self.assertEqual(used(), kept)  # back, and the Undo gone
        self.assertNotIn(f"clone.use.{kept[0]}", self.rows())
        hub.set_setting(f"clone.drop.{kept[0]}", True)
        theirs = write(os.path.join(self.tmp, "theirs.wav"), np.concatenate([quiet(0.5), tone(5), quiet(0.7)]))
        hub.set_setting("clone.files", [theirs, kept[0]])  # a new file, and the one taken out
        self.assertEqual(used(), sorted(kept + [theirs]))
        self.assertEqual(self.rows()["clone.files"]["button"], "Upload")
        self.assertTrue(self.rows()["clone.step1"]["done"])
        self.assertNotIn("keep_recordings", self.rows())  # wanted only while it is off

    def test_with_nothing_kept_step_one_says_how_to_get_recordings(self):
        hub = self.make()
        rows = self.rows(settings.CLONE_PAGE)
        self.assertIn("Keep My Recordings", rows["clone.step1"]["help"])
        self.assertEqual(rows["keep_recordings"]["value"], False)
        self.assertIsNone(hub.set_setting("keep_recordings", True))
        self.assertNotIn("keep_recordings", self.rows(settings.CLONE_PAGE))
        self.assertIn("Talk to a session", self.rows(settings.CLONE_PAGE)["clone.step1"]["help"])  # on now: what is left
        self.assertTrue(self.rows("Voices")["clone.open"]["always"])  # Start, with the fold closed too

    def test_a_refusal_offers_the_terms_and_the_login(self):
        hub = self.make(FakePocket(refuse=True))
        hub.set_setting("clone.files", self.files)
        hub.set_setting("clone.hear", True)
        self.assertIn("Kyutai", self.wait()["error"])
        rows = self.rows()
        self.assertIn("clone.terms", rows)
        self.assertIn("clone.login", rows)

    def test_without_pocket_the_heading_offers_to_install_it(self):
        self.make()
        with unittest.mock.patch.object(clone, "has_pocket", lambda: False):
            rows = self.rows()
        self.assertEqual((rows["heading.pocket"]["install"], rows["heading.pocket"]["pack"]), ("install.pocket", "missing"))
        self.assertNotIn("clone.name", rows)


if __name__ == "__main__":
    unittest.main()
