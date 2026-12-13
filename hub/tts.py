"""Speech for the hub: a queue that speaks one line at a time, and the engines that make sound."""
from __future__ import annotations

import array
import importlib.util
import math
import os
import re
import shutil
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

# Lower speaks first. "notice" is feedback to something the user just did; "progress" can wait.
PRIORITY = {"needs_you": 0, "allowed": 0, "denied": 0, "notice": 0, "failed": 1, "done": 2, "progress": 3}
# The hub's own short answers ("Sent.", "Allowed."). They are said in a session's voice but are
# not what the session said, so they neither replace its waiting line nor are replaced by it.
FEEDBACK = {"allowed", "denied", "notice"}

# Kokoro's voices say which language they speak by their first letter (if_sara: Italian,
# female). A line is pronounced in the language of the voice that says it, so a line in
# Italian is given an Italian voice (Hub._voice_for) and Kokoro is told "it".
KOKORO_LANG = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "h": "hi", "i": "it", "j": "ja", "p": "pt-br", "z": "cmn"}
# The voices for a language, best first, shared out so that sessions sound different in it too
# (the first session gets the first). Those not installed are skipped; `language_voices` in
# config.json gives a list of one's own. Italian: Kokoro's two (graded C) before Piper's Paola,
# which is quicker but less natural. Chinese: Kokoro's Chinese model (v1.1-zh), the four
# clearest as measured (settings.CHINESE_CLARITY), two women and two men.
PREFERRED_VOICE = {"it": ["if_sara", "im_nicola", "piper:it_IT-paola-medium"],
                   "zh": ["zh:zf_049", "zh:zf_006", "zh:zm_056", "zh:zm_057"]}
# A short recording of each voice the settings window lists before it is downloaded, saying the
# window's sample sentence, so ▶ can be heard before the download (agreed with the author
# 2026-11-23). Made by tests/record_samples.py; named after the voice, ":" written "_".
SAMPLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")


def sample_path(voice: str) -> str:
    return os.path.join(SAMPLES_DIR, voice.replace(":", "_") + ".ogg")


LANG_LETTER = {"en": "a", "es": "e", "fr": "f", "hi": "h", "it": "i", "ja": "j", "pt": "p", "zh": "z", "cmn": "z"}


def voice_lang(voice: str) -> str:
    """How Kokoro should pronounce a line in this voice. Voices of one's own count as American English."""
    return KOKORO_LANG.get(voice[0], "en-us") if re.fullmatch(r"[a-z][fm]_\w+", voice or "") else "en-us"


@dataclass
class Utterance:
    text: str
    voice: str
    session: str = ""  # session id; empty for lines not tied to a session
    kind: str = "done"  # needs_you | failed | done
    src: str = ""  # where the line came from, for the log
    entry: dict | None = None  # its record in the hub's history, marked once it was actually spoken
    label: str | None = None  # the name to say before it; None leaves that to `label_for`
    heard: float | None = None  # seconds from starting to speak it until sound really came out, if measured
    created: float = field(default_factory=time.monotonic)


def sentences(text: str) -> list[str]:
    """The text cut after each sentence, so the first can play while the next is made. Chinese
    and Japanese full stops (。！？) end a sentence with no space after them."""
    return [s for s in re.split(r"(?<=[.!?])\s+|(?<=[\u3002\uff01\uff1f])\s*", text.strip()) if s]


class NullEngine:
    """Records what would be spoken. Used by the tests and when no voice is installed."""

    def __init__(self, duration: float = 0.0):
        self.duration = duration
        self.spoken: list[tuple[str, str]] = []  # (text, voice)
        self._stop = threading.Event()

    def load(self) -> None:
        pass

    def arm(self) -> None:
        self._stop.clear()

    def speak(self, parts: list[str], voice: str) -> float | None:
        if self._stop.is_set():
            return None
        self.spoken.append((" ".join(parts), voice))
        self._stop.wait(self.duration)
        return 0.0

    def stop(self) -> None:
        self._stop.set()


class KokoroEngine:
    """Kokoro kept loaded in this process, played through paplay."""

    RATE = 24000
    GAP = b"\0" * int(RATE * 0.15) * 2  # silence between parts (16-bit mono)
    # The way sounds.py plays its short sounds: a large buffer, and a little silence before and
    # after, so WSL's link to Windows' speakers is awake when the voice starts and does not close
    # on its last syllable. Measured through AirPods: 50 ms and no silence scratched at the start
    # of a line, 150 ms still a little, so 300 ms.
    LATENCY_MS = 300
    LEAD = b"\0" * int(RATE * 0.1) * 2
    TAIL = b"\0" * int(RATE * 0.3) * 2

    STYLE_SHAPE = (510, 1, 256)  # how Kokoro stores one voice

    def __init__(self, kokoro_dir: str, speed: float, fallback_voice: str, custom_dir: str = "",
                 piper_dir: str = os.path.expanduser("~/.local/share/piper"), device: str = "cpu"):
        self.dir, self.speed, self.fallback_voice = kokoro_dir, speed, fallback_voice
        # Where Kokoro runs: "cpu", "gpu", or "auto" (the graphics card when onnxruntime-gpu and
        # NVIDIA's libraries are there). The first sentence of a line took 0.78 s on the processor
        # and 0.12 s on the RTX 5070 (docs/dev/facts.md). Piper's voices stay on the processor.
        self.device = device
        self.running = ""  # "the graphics card" or "the processor"
        self.why_not_gpu = ""  # why it is on the processor although the card was wanted
        self.volume = 1.0  # 0 to 1 of the system's volume (`Config.volume`)
        self.custom_dir = custom_dir  # the user's own voices, one .npy file each
        self.custom: dict = {}
        # Voices copied from recordings, "clone:<Name>": the example clip, `<custom_dir>/<Name>.wav`.
        # Said by Pocket TTS on the processor, loaded on the first such line, as is each voice.
        self.clones: dict[str, str] = {}
        self._pocket = None
        self._pocket_states: dict = {}
        # Piper's voices, named "piper:<model>" (piper:it_IT-paola-medium): for languages whose
        # Kokoro voices are poor. Model path and sample rate by name.
        self.piper_dir = piper_dir
        self.piper: dict[str, tuple[str, int]] = {}
        # Kokoro's Chinese model, "zh:<voice>" (zh:zf_001): its own files beside the main ones and
        # misaki's Chinese phonemes (`misaki-fork[zh]`). Loaded on its first line.
        self.zh = None
        self._zh_g2p = None
        self._zh_lock = threading.Lock()
        self._zh_names: set[str] | None = None
        self.voices: set[str] = set()
        self.kokoro = None
        self._proc: subprocess.Popen | None = None
        self._stop = threading.Event()
        # One sentence made at a time: the settings window times voices beside the speech queue
        # (`settings.time_voices`), and espeak, which Kokoro reads through, is not for two at once.
        self._making = threading.Lock()
        # () -> (first part, voice) of the line likely said next, or None; set by the speech queue.
        self.upcoming: Callable[[], tuple | None] = lambda: None
        self._ready: tuple = ()  # (part, voice, pcm): made while the line before it played
        # When the line's last word will have played (time.monotonic()); infinity until it is
        # with the player. A cut after it was heard, so it is not said again.
        self.heard_at = math.inf
        self.made_at = -math.inf  # when Kokoro itself last made a sentence, for warm()

    def _session(self, path: str):
        """An onnxruntime session for the model at `path`, on the graphics card when wanted and
        possible, else on the processor (`why_not_gpu` says why)."""
        import onnxruntime as rt

        # Warnings only for us, not for the user: on the card it warns at every load about the
        # copies it adds, and at every line about a ScatterND it cannot check.
        rt.set_default_logger_severity(3)
        options = rt.SessionOptions()
        options.log_severity_level = 3
        if self.device in ("gpu", "auto"):
            import gpu

            why = ("" if "CUDAExecutionProvider" in rt.get_available_providers()
                   else "onnxruntime-gpu is not installed") or gpu.load(gpu.VOICE_PARTS)
            if not why:
                try:
                    session = rt.InferenceSession(path, sess_options=options,
                                                  providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
                    if session.get_providers()[0] == "CUDAExecutionProvider":
                        self.why_not_gpu, self.running = "", "the graphics card"
                        return session
                    why = "the card's provider did not start"
                except Exception as e:  # out of memory, a driver too old for the libraries
                    why = f"{type(e).__name__}: {e}"
            self.why_not_gpu = why
        else:
            self.why_not_gpu = ""
        self.running = "the processor"
        return rt.InferenceSession(path, sess_options=options, providers=["CPUExecutionProvider"])

    def _main_model(self):
        from kokoro_onnx import Kokoro

        return Kokoro.from_session(self._session(f"{self.dir}/kokoro-v1.0.onnx"), f"{self.dir}/voices-v1.0.bin")

    def set_device(self, device: str) -> None:
        """Move Kokoro to the processor or the graphics card; the Chinese model follows on its next line."""
        self.device = device
        model = self._main_model()
        with self._making:
            self.kokoro = model
        with self._zh_lock:
            self.zh = None
        self._pcm("Ready.", self.fallback_voice)

    def load(self) -> None:
        # heavy import, done here so the socket is up first
        self.kokoro = self._main_model()
        self.voices = set(self.kokoro.get_voices())
        self.reload_custom()
        self.reload_piper()
        self._pcm("Ready.", self.fallback_voice)  # the first synthesis is much slower than the rest
        # Loading the Chinese model and its word list took the first Chinese line 5.3 s; done
        # beside the rest instead, when it is installed (about 0.4 GB more).
        zh_voices = self.zh_voices()
        if zh_voices:
            first = sorted(zh_voices)[0]
            threading.Thread(target=lambda: self._zh_pcm("\u4f60\u597d\u3002", first), daemon=True).start()

    def reload_piper(self) -> None:
        import json

        self.piper = {}
        program, folder = os.path.join(self.piper_dir, "piper", "piper"), os.path.join(self.piper_dir, "voices")
        if not (os.access(program, os.X_OK) and os.path.isdir(folder)):
            return
        for name in sorted(os.listdir(folder)):
            if name.endswith(".onnx") and os.path.isfile(os.path.join(folder, name + ".json")):
                try:
                    with open(os.path.join(folder, name + ".json")) as f:
                        rate = int(json.load(f)["audio"]["sample_rate"])
                except (OSError, ValueError, KeyError, TypeError):
                    continue
                self.piper["piper:" + name[:-5]] = (os.path.join(folder, name), rate)

    def reload_custom(self) -> None:
        import numpy as np

        self.custom, self.clones, self._pocket_states = {}, {}, {}
        if not os.path.isdir(self.custom_dir):
            return
        for name in sorted(os.listdir(self.custom_dir)):
            if name.endswith(".wav") and not name.startswith("."):  # .draft.wav: one being tried in the window
                self.clones["clone:" + name[:-4]] = os.path.join(self.custom_dir, name)
            elif name.endswith(".npy"):
                try:
                    self.custom[name[:-4]] = self.as_style(np.load(os.path.join(self.custom_dir, name)))
                except (OSError, ValueError):
                    pass

    def as_style(self, array):
        """Check an array is a Kokoro voice and return it in the stored shape."""
        import numpy as np

        array = np.asarray(array, dtype=np.float32)
        if array.shape == (self.STYLE_SHAPE[0], self.STYLE_SHAPE[2]):
            array = array[:, None, :]
        if array.shape != self.STYLE_SHAPE:
            raise ValueError(f"not a Kokoro voice: expected an array of shape {self.STYLE_SHAPE}, got {array.shape}")
        return array

    def has(self, voice: str) -> bool:
        if voice.startswith("sample:"):  # a voice not downloaded yet, heard from its recording
            return os.path.isfile(sample_path(voice[7:]))
        if voice.startswith("rec:"):  # a recording to copy a voice from, heard as it is
            return os.path.isfile(voice[4:])
        if voice.startswith("zh:"):
            return voice[3:] in self.zh_voices()
        return voice in self.voices or voice in self.custom or voice in self.piper or voice in self.clones

    ZH_FILES = ("kokoro-v1.1-zh.onnx", "voices-v1.1-zh.bin", "config-v1.1-zh.json")

    def zh_voices(self) -> set[str]:
        """The voices of Kokoro's Chinese model, read from its voice file without loading the
        model; none if its files or the Chinese phonemes are missing."""
        if self._zh_names is None:
            self._zh_names = set()
            if all(os.path.isfile(os.path.join(self.dir, f)) for f in self.ZH_FILES) and importlib.util.find_spec("misaki"):
                try:
                    import numpy as np

                    with np.load(os.path.join(self.dir, self.ZH_FILES[1])) as names:
                        self._zh_names = set(names.files)
                except (OSError, ValueError):
                    pass
        return self._zh_names

    def reload_zh(self) -> None:
        """Read the Chinese model's voices again, after its pack was installed, a voice added or
        the pack removed (hub/packs.py); the model loads again on its next line. Nothing is
        let go of when the voices are the same (the hub asks after every change of languages)."""
        importlib.invalidate_caches()
        was = self._zh_names
        self._zh_names = None
        if was is not None and self.zh_voices() == was:
            return  # not waiting for the lock: the model may be loading under it, for seconds
        with self._zh_lock:
            self.zh, self._zh_g2p = None, None

    def _zh_pcm(self, text: str, voice: str):
        with self._zh_lock:  # loaded once, by the warm-up at start or by the first line
            self._zh_load()
            model, g2p = self.zh, self._zh_g2p  # held here: reload_zh may let go of them meanwhile
        phonemes, _ = g2p(text)
        samples, _ = model.create(phonemes, voice=voice, speed=self.speed, is_phonemes=True)
        return samples

    def _zh_load(self) -> None:
        if self.zh is None:
            from kokoro_onnx import Kokoro
            from kokoro_onnx.tokenizer import Tokenizer
            from misaki import zh

            # Words in Latin letters ("Control Alt M") are English to it; without a way to say
            # them it writes "❓" and they are left out (the author heard them missing).
            english = Tokenizer()
            self._zh_g2p = zh.ZHG2P(version="1.1", en_callable=lambda words: english.phonemize(words, "en-us"))
            self.zh = Kokoro.from_session(self._session(os.path.join(self.dir, self.ZH_FILES[0])),
                                          os.path.join(self.dir, self.ZH_FILES[1]),
                                          vocab_config=os.path.join(self.dir, self.ZH_FILES[2]))

    def style(self, voice: str):
        return self.custom[voice] if voice in self.custom else self.kokoro.get_voice_style(voice)

    def save_custom(self, name: str, array) -> None:
        import numpy as np

        array = self.as_style(array)
        os.makedirs(self.custom_dir, exist_ok=True)
        np.save(os.path.join(self.custom_dir, f"{name}.npy"), array)
        self.custom[name] = array

    def remove_custom(self, name: str) -> bool:
        path = self.clones.pop(name, None)
        if path:
            with self._making:
                self._pocket_states.pop(name, None)
        elif self.custom.pop(name, None) is None:
            return False
        try:
            os.unlink(path or os.path.join(self.custom_dir, f"{name}.npy"))
        except OSError:
            pass
        return True

    def save_clone(self, name: str, pcm: bytes) -> str:
        """Keep a voice copied from recordings: its example, 16-bit mono at RATE. Returns its id."""
        import wave

        os.makedirs(self.custom_dir, exist_ok=True)
        path = os.path.join(self.custom_dir, f"{name}.wav")
        with wave.open(path + ".part", "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self.RATE)
            w.writeframes(pcm)
        os.replace(path + ".part", path)
        with self._making:
            self.clones["clone:" + name] = path
            self._pocket_states.pop("clone:" + name, None)
        return "clone:" + name

    def rename_clone(self, old: str, new: str) -> str:
        """Give a copied voice another name. Returns its new id."""
        path = os.path.join(self.custom_dir, f"{new}.wav")
        os.replace(self.clones[old], path)
        with self._making:
            self.clones["clone:" + new] = path
            del self.clones[old]
            state = self._pocket_states.pop(old, None)
            if state is not None:
                self._pocket_states["clone:" + new] = state
        return "clone:" + new

    def _clone_pcm(self, text: str, voice: str) -> bytes:
        """A sentence in a copied voice. ValueError from Pocket when its cloning weights could not
        be fetched: Kyutai keeps them behind its terms on Hugging Face."""
        import numpy as np

        if self._pocket is None:
            from pocket_tts import TTSModel

            self._pocket = TTSModel.load_model(language="english")
        state = self._pocket_states.get(voice)
        if state is None:
            state = self._pocket_states[voice] = self._pocket.get_state_for_audio_prompt(self.clones[voice])
        samples = self._pocket.generate_audio(state, text).numpy()
        if self._pocket.sample_rate != self.RATE and len(samples):
            samples = np.interp(np.arange(0, len(samples), self._pocket.sample_rate / self.RATE), np.arange(len(samples)), samples)
        return (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()

    def arm(self) -> None:
        self._stop.clear()
        self.heard_at = math.inf

    def _pcm(self, text: str, voice: str) -> bytes:
        with self._making:
            ready, self._ready = self._ready, ()
            return ready[2] if ready[:2] == (text, voice) else self._make(text, voice)

    def _make_next(self) -> None:
        """Make the next line's first part while the end of this one still plays: between two
        lines that was a pause of 640 ms on the processor, 75 ms on the card."""
        upcoming = None if self._stop.is_set() else self.upcoming()
        if not upcoming:
            return
        text, voice = upcoming
        voice = voice if self.has(voice) else self.fallback_voice
        try:
            with self._making:
                self._ready = (text, voice, self._make(text, voice))
        except Exception:  # noqa: BLE001  nothing to say aloud: speak() leaves that part out in its turn
            pass

    # warm() does nothing this soon after a sentence was made: after pauses under 5 minutes 2 % of
    # first lines were late, after 30 minutes or more 27 % (voice.log, Nov 29 to Dec 13).
    QUIET = 300

    def warm(self) -> None:
        """Make a short sentence and throw it away. After a break WSL takes back the pages of the
        libraries the voice runs on: the next line read them from disk, 200 ms on the card in
        place of 50. In a voice of Kokoro's own: a copied voice would load Pocket TTS."""
        voice = self.fallback_voice if self.fallback_voice in self.voices else min(self.voices, default="")
        if self.kokoro is None or not voice:
            return
        try:
            with self._making:  # read here, not before: two prompts at once would both find it quiet
                if time.monotonic() - self.made_at >= self.QUIET:
                    self._make("Ready.", voice)
        except Exception:  # noqa: BLE001  only a head start
            pass

    def time(self, text: str, voice: str) -> float:
        """Seconds this voice takes to make the sentence, not counting a wait for another one."""
        with self._making:
            started = time.monotonic()
            self._make(text, voice)
            return time.monotonic() - started

    def _make(self, text: str, voice: str) -> bytes:
        import numpy as np

        if voice.startswith(("sample:", "rec:")):  # the recording, whatever the text
            import sndfile

            samples, rate = sndfile.read(sample_path(voice[7:]) if voice.startswith("sample:") else voice[4:])
            samples = samples.astype(np.float32)
            if rate != self.RATE and len(samples):
                samples = np.interp(np.arange(0, len(samples), rate / self.RATE), np.arange(len(samples)), samples)
            return np.clip(samples, -32768, 32767).astype("<i2").tobytes()
        if voice in self.piper:
            return self._piper_pcm(text, *self.piper[voice])
        if voice in self.clones:
            return self._clone_pcm(text, voice)
        if voice.startswith("zh:"):
            return (np.clip(self._zh_pcm(text, voice[3:]), -1, 1) * 32767).astype("<i2").tobytes()
        self.made_at = time.monotonic()
        samples, _ = self.kokoro.create(text, voice=self.custom.get(voice, voice), speed=self.speed, lang=voice_lang(voice))
        return (np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes()

    def _piper_pcm(self, text: str, model: str, rate: int) -> bytes:
        """A line said by Piper (a process per part, about 0.3 s for a sentence), brought to our rate."""
        import numpy as np

        done = subprocess.run([os.path.join(self.piper_dir, "piper", "piper"), "--model", model, "--output-raw",
                               "--length_scale", f"{1 / max(0.5, self.speed):.3f}"],
                              input=text.replace("\n", " ").encode(), capture_output=True, timeout=30)
        samples = np.frombuffer(done.stdout, dtype="<i2").astype(np.float32)
        if rate != self.RATE and len(samples):
            samples = np.interp(np.arange(0, len(samples), rate / self.RATE), np.arange(len(samples)), samples)
        return np.clip(samples, -32768, 32767).astype("<i2").tobytes()

    def speak(self, parts: list[str], voice: str) -> float | None:
        """Speak the parts in order, synthesizing each while the previous one plays.

        Returns seconds until the first audio was handed to the player, or None if nothing played.
        """
        if self._stop.is_set():
            return None
        if not self.has(voice):
            voice = self.fallback_voice
        if voice.startswith(("sample:", "rec:")):
            parts = parts[:1]  # the recording is the whole sentence: once, not once a part
        started, first = time.monotonic(), None
        played = 0.0  # when what was written so far ends, if the player plays it without a break
        proc = self._proc = subprocess.Popen(
            # A small buffer: by default the player waits for more audio before it starts, which
            # delayed a labelled line by about 0.3 s (measured on the speakers' output).
            ["paplay", "--raw", f"--rate={self.RATE}", "--format=s16le", "--channels=1", f"--latency-msec={self.LATENCY_MS}",
             f"--volume={round(65536 * max(0.0, min(1.0, self.volume)))}"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            for i, part in enumerate(parts):
                try:
                    pcm = self._pcm(part, voice)
                except Exception:  # noqa: BLE001
                    # A part with nothing to say aloud: Kokoro raises ValueError for one that gives
                    # no phonemes ("✓", "-", "`" after "Done."), and its Chinese model for one it
                    # cannot spell. Left out; the rest of the line is still said.
                    continue
                if self._stop.is_set():
                    break
                # Taken before the write: the player takes a sentence about as fast as it plays it,
                # so the write of a long one only returns seconds after its sound has started.
                ready = time.monotonic() - started
                chunk = self.GAP + pcm if i else self.LEAD + pcm
                played = max(played, started + ready) + len(chunk) / 2 / self.RATE
                proc.stdin.write(chunk)
                proc.stdin.flush()
                if first is None:
                    first = ready
            if first is not None:
                # The player's buffer holds about LATENCY_MS (sound came 260 ms after it was handed
                # over, measured from voice.log), so this errs towards saying the line again.
                self.heard_at = played + self.LATENCY_MS / 1000
                proc.stdin.write(self.TAIL)
            proc.stdin.close()
            self._make_next()
            proc.wait()
        except OSError:  # the player was killed by stop()
            pass
        finally:
            if proc.poll() is None:
                proc.kill()
            self._proc = None
        return first

    def stop(self) -> None:
        self._stop.set()
        proc = self._proc
        if proc and proc.poll() is None:
            proc.kill()


class CommandEngine:
    """A system voice run as a command per line (macOS `say`, speech-dispatcher, espeak-ng).

    One voice for every session, but the queue, labels and overlay work the same.
    """

    COMMANDS = {
        "say": lambda text: ["say", "-r", "210", text],
        "spd-say": lambda text: ["spd-say", "-w", text],
        "espeak-ng": lambda text: ["espeak-ng", text],
    }

    def __init__(self, command: Callable[[str], list[str]]):
        self.command = command
        self._proc: subprocess.Popen | None = None
        self._stop = threading.Event()

    def load(self) -> None:
        pass

    def arm(self) -> None:
        self._stop.clear()

    def speak(self, parts: list[str], voice: str) -> float | None:
        if self._stop.is_set():
            return None
        started = time.monotonic()
        try:  # its own process group, so stop() also reaches any helper it starts
            proc = self._proc = subprocess.Popen(self.command(" ".join(parts)), stdin=subprocess.DEVNULL,
                                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                                 start_new_session=True)
        except OSError:
            return None
        first = time.monotonic() - started
        proc.wait()
        self._proc = None
        return first

    def stop(self) -> None:
        self._stop.set()
        proc = self._proc
        if proc and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except OSError:
                pass


class Meter:
    """Listens to what is really coming out of the speakers while a line is spoken.

    It records the sound card's own output (PulseAudio's "monitor" of the default sink), so the
    loudness it reports is in step with what is heard whatever the player's delay, and works for
    every voice engine. Nothing is kept: each 40 ms becomes one number from 0 to 1.
    """

    RATE = 8000
    STEP = 0.04  # seconds per loudness value
    # The recorder's buffer, as large as the voice's. PulseAudio runs the speakers with the
    # smallest buffer any of their streams asks for, a recorder of their monitor included: at 30 ms
    # the meter took the speakers from 130 ms (the most WSL's link gives) to 30, and the voice
    # scratched (`pactl list sinks`: "configured 30000 usec" with the meter, 130000 without). The
    # recording then comes in bursts of about 170 ms, sent to the overlay together, which spaces
    # them out.
    LATENCY_MS = KokoroEngine.LATENCY_MS

    def __init__(self, device: str = "@DEFAULT_MONITOR@"):
        self.device = device
        self._proc: subprocess.Popen | None = None
        self._started = 0.0
        self._heard: float | None = None
        self._peak = 0.05  # loudest moment lately; levels are relative to it, so a quiet voice still moves

    @staticmethod
    def available() -> bool:
        return bool(shutil.which("parec"))

    def start(self, on_levels: Callable[[list[float], float], None]) -> None:
        self.stop()
        self._started, self._heard = time.monotonic(), None
        try:
            proc = self._proc = subprocess.Popen(
                ["parec", f"--device={self.device}", "--raw", f"--rate={self.RATE}", "--format=s16le", "--channels=1",
                 f"--latency-msec={self.LATENCY_MS}"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            return
        threading.Thread(target=self._listen, args=(proc, on_levels), name="meter", daemon=True).start()

    def stop(self) -> float | None:
        """Stop listening. Returns how long after start() sound first came out, or None if none did."""
        proc, self._proc = self._proc, None
        if proc and proc.poll() is None:
            proc.kill()
        return self._heard

    def level(self, chunk: bytes) -> float:
        """Loudness of one piece of 16-bit audio, from 0 to 1 relative to the loudest lately."""
        samples = array.array("h", chunk[:len(chunk) // 2 * 2])
        rms = math.sqrt(sum(x * x for x in samples) / max(1, len(samples))) / 32768
        self._peak = max(rms, self._peak * 0.995, 0.02)
        return round(min(1.0, rms / self._peak) ** 0.8, 2) if rms > 0.002 else 0.0

    def _listen(self, proc: subprocess.Popen, on_levels: Callable[[list[float], float], None]) -> None:
        size = int(self.RATE * self.STEP) * 2
        fd, kept = proc.stdout.fileno(), b""
        while True:
            data = os.read(fd, 65536)  # whatever has come: a burst at a time
            if not data or self._proc is not proc:
                return
            kept += data
            levels = []
            while len(kept) >= size:
                levels.append(self.level(kept[:size]))
                kept = kept[size:]
            if any(levels) and self._heard is None:
                self._heard = time.monotonic() - self._started
            if levels:
                on_levels(levels, self.STEP)


def make_engine(name: str, kokoro_dir: str, speed: float, fallback_voice: str, custom_dir: str = "", device: str = "cpu"):
    """`name` is kokoro, null, one of CommandEngine.COMMANDS, or auto (the best one installed)."""
    kokoro = os.path.isfile(f"{kokoro_dir}/kokoro-v1.0.onnx") and importlib.util.find_spec("kokoro_onnx")
    if name in ("kokoro", "auto") and kokoro and shutil.which("paplay"):
        return KokoroEngine(kokoro_dir, speed, fallback_voice, custom_dir, device=device)
    for command, build in CommandEngine.COMMANDS.items():
        if name in (command, "auto", "kokoro") and shutil.which(command):
            return CommandEngine(build)
    return NullEngine()


def fallback_engine():
    """The voice to fall back on when the chosen one fails to load: the first system voice
    installed, or none."""
    return make_engine("auto", "", 1.0, "")


class SpeechQueue:
    """Speaks one utterance at a time, most urgent first.

    `label_for(utterance)` is asked just before speaking, so the label reflects the sessions
    active at that moment. `on_change(utterance or None)` fires when a line starts and when it
    ends. `on_done(utterance, label, waited, first_audio, outcome)` is for logging.
    With a `meter`, `on_audio(utterance, levels, step)` reports how loud the voice is as it plays.
    All of them are called without the queue's lock held, so they may take the hub's lock.
    """

    def __init__(self, engine, *, max_age: float = 60.0,
                 label_for: Callable[[Utterance], str] = lambda u: "",
                 on_change: Callable[[Utterance | None], None] = lambda u: None,
                 on_done: Callable[..., None] = lambda *a: None,
                 on_audio: Callable[..., None] = lambda *a: None,
                 on_load_failed: Callable[..., None] = lambda queue, error: None,
                 on_loaded: Callable[..., None] = lambda engine: None):
        self.engine, self.max_age = engine, max_age
        self.label_for, self.on_change, self.on_done, self.on_audio = label_for, on_change, on_done, on_audio
        self.on_load_failed = on_load_failed  # (queue, error): the engine failed to load and a system voice took over
        self.on_loaded = on_loaded  # (engine): it loaded, for the log to say where it runs
        self.meter: Meter | None = None  # set by the hub when there is an overlay to draw the voice on
        self.queued: list[Utterance] = []
        self.current: Utterance | None = None
        self._cond = threading.Condition()
        self._closed = False
        self._paused = False
        self._paused_at = 0.0
        self._cut: Utterance | None = None  # the line push-to-talk cut; resume() brings it back
        self._stopped = False  # the line being spoken was stopped by us, so it was not heard in full
        self._thread = threading.Thread(target=self._run, name="speech", daemon=True)
        self._thread.start()

    def waiting(self) -> list:
        """The lines that are being said or are still to be said: the current one, the queued
        ones, and one that push-to-talk cut and will bring back."""
        with self._cond:
            return [u for u in [self.current, self._cut, *self.queued] if u]

    def put(self, u: Utterance, keep_asks: bool = False) -> None:
        """`keep_asks`: the session still needs you, so its waiting "needs you" line stays."""
        with self._cond:
            if u.session and u.kind not in FEEDBACK:  # a session's newer line replaces its queued one
                self.queued = [q for q in self.queued if q.session != u.session or q.kind in FEEDBACK
                               or (keep_asks and q.kind == "needs_you" and u.kind != "needs_you")]
            self.queued.append(u)
            self._cond.notify_all()

    def drop_session(self, session: str, spare: tuple = ()) -> None:
        """Forget everything a session wanted to say, including the line being spoken.
        `spare`: the kinds of line that stay (a session muted by itself may still ask for you)."""
        with self._cond:
            self.queued = [q for q in self.queued if q.session != session or q.kind in spare]
            if self._cut and self._cut.session == session and self._cut.kind not in spare:
                self._cut = None
            if self.current and self.current.session == session and self.current.kind not in spare:
                self._stop()

    def _unheard(self) -> bool:
        """A line is being said and its last word has not yet played. Call with the lock held."""
        return self.current is not None and time.monotonic() < getattr(self.engine, "heard_at", math.inf)

    def _stop(self) -> None:
        """Stop the sound. Call with the lock held."""
        self._stopped = self._unheard()
        self.engine.stop()

    def pause(self) -> None:
        """Go quiet (the user is talking): cut the current line and hold the rest."""
        with self._cond:
            if not self._paused:
                self._paused, self._paused_at = True, time.monotonic()
                self._cut = self.current if self._unheard() else None
            self._stop()

    def resume(self, answering: str = "") -> None:
        """Speak again. The line that was cut is said again from its start, before the others,
        unless it belongs to the session the user was `answering` (they cut it on purpose).
        The quiet time does not count towards a line's age, however long the user spoke."""
        with self._cond:
            if self._paused:
                cut, self._cut = self._cut, None
                # A cut "Sent." or "Allowed." answers what is already done: not said again.
                if cut and not (answering and cut.session == answering) and cut.kind not in ("allowed", "denied"):
                    self.queued.append(cut)
                now = time.monotonic()
                for q in self.queued:  # only the quiet time it spent waiting: some came during it
                    q.created += max(0.0, now - max(q.created, self._paused_at))
            self._paused = False
            self._cond.notify_all()

    def warm(self) -> None:
        """A line is likely soon (a prompt was sent): have the voice ready for it. Not while one is
        said or waits: on the processor it would hold up that line's next part."""
        with self._cond:
            if self.current or self.queued or not hasattr(self.engine, "warm"):
                return
        threading.Thread(target=self.engine.warm, name="warm", daemon=True).start()

    def drop_src(self, src: str) -> None:
        """Forget the lines from one place (`src`), the one being spoken too: a preview pressed
        again starts over instead of waiting behind the first (the author, 2026-11-21)."""
        with self._cond:
            self.queued = [q for q in self.queued if q.src != src]
            if self._cut and self._cut.src == src:
                self._cut = None
            if self.current and self.current.src == src:
                self._stop()

    def skip(self) -> None:
        """Cut the line being spoken; queued lines follow as usual."""
        with self._cond:
            if self.current:
                self._stop()

    def stop_all(self) -> None:
        with self._cond:
            self.queued.clear()
            self._cut = None
            self._stop()

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self.queued.clear()
            self._cut = None
            self._stop()
            self._cond.notify_all()

    _settling = False

    def _settled(self) -> None:
        with self._cond:
            self._settling = False
            self._cond.notify_all()

    def wait_idle(self, timeout: float = 5.0) -> bool:
        """Block until nothing is queued or being spoken, and what follows the last line (the
        overlay told it ended, the line logged) has run. For tests and clean shutdown."""
        with self._cond:
            return self._cond.wait_for(lambda: not self.queued and self.current is None and not self._settling, timeout)

    def snapshot(self) -> dict:
        with self._cond:
            return {
                "speaking": self.current.session if self.current else None,
                "queued": [{"session": q.session, "kind": q.kind, "text": q.text} for q in self.queued],
            }

    def _next(self) -> Utterance:
        """The line to say next. Call with the lock held and something queued."""
        return min(self.queued, key=lambda q: (PRIORITY.get(q.kind, 2), q.created))

    def _parts(self, u: Utterance) -> tuple[str, list[str]]:
        label = self.label_for(u) if u.label is None else u.label
        return label, ([label + "."] if label else []) + sentences(u.text)

    def _upcoming(self) -> tuple | None:
        """The first part and voice of the line that would be said next (`KokoroEngine.upcoming`)."""
        with self._cond:
            if self._paused or not self.queued:
                return None
            u = self._next()
        parts = self._parts(u)[1]
        return (parts[0], u.voice) if parts else None

    def _run(self) -> None:
        try:
            self.engine.load()
            self.on_loaded(self.engine)
        except Exception as e:  # noqa: BLE001  a damaged model, or no memory for it: speak with a
            # system voice rather than not at all (the hooks do not fall back while the hub is up)
            self.engine = fallback_engine()
            self.on_load_failed(self, e)  # the queue itself: a failure at once comes before the hub has kept it
        self.engine.upcoming = self._upcoming
        while True:
            with self._cond:
                self._cond.wait_for(lambda: (self.queued and not self._paused) or self._closed)
                if self._closed:
                    return
                u = self._next()
                self.queued.remove(u)
                self._settling = True  # until what follows a line (on_change, on_done) has run
                waited = time.monotonic() - u.created
                stale = waited > self.max_age  # old news by now; saying it late would only confuse
                if stale:
                    self._cond.notify_all()
                else:
                    self.current, self._stopped = u, False
                    self.engine.arm()  # under the lock, so a stop arriving from now on is kept
            if stale:
                self.on_done(u, "", waited, None, "dropped-stale")
                self._settled()
                continue
            label, parts = self._parts(u)
            self.on_change(u)
            meter = self.meter
            if meter:
                meter.start(lambda levels, step: self.on_audio(u, levels, step))
            failed = False
            try:
                first = self.engine.speak(parts, u.voice)
            except Exception:  # noqa: BLE001  a line the engine cannot say must not end this thread, and all speech with it
                first, failed = None, True
            finally:
                if meter:
                    u.heard = meter.stop()
            with self._cond:
                self.current = None
                outcome = "failed" if failed else "cut" if self._stopped else "spoken"
                self._cond.notify_all()
            self.on_change(None)
            self.on_done(u, label, waited, first, outcome)
            self._settled()
