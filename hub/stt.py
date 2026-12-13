"""Push-to-talk: record the microphone while the key is held, then turn the recording into text.

Both parts run locally: `parec` (PulseAudio) for the microphone, faster-whisper for the words.
"""
from __future__ import annotations

import array
import ctypes
import gc
import importlib.util
import inspect
import json
import os
import shutil
import subprocess
import threading
import time

RATE = 16000  # what Whisper expects
SIZES = ("tiny", "base", "small", "medium")  # the Whisper sizes that also come English-only (".en")
ANY = ("auto", "any", "all")
# The languages Whisper has (the list in faster-whisper, kept here so a choice can be checked
# without loading it; a test compares the two).
LANGUAGES = frozenset("""
    af am ar as az ba be bg bn bo br bs ca cs cy da de el en es et eu fa fi fo fr gl gu ha haw
    he hi hr ht hu hy id is it ja jw ka kk km kn ko la lb ln lo lt lv mg mi mk ml mn mr ms mt my
    ne nl nn no oc pa pl ps pt ro ru sa sd si sk sl sn so sq sr su sv sw ta te tg th tk tl tr tt
    uk ur uz vi yi yo yue zh
""".split())


def gpu_libraries(roots=None) -> list:
    """The .so files of NVIDIA's packages Whisper needs on the graphics card (see gpu.py; imported
    here, not at the top, since `sidetone languages` runs this file on its own)."""
    import gpu

    return gpu.libraries(gpu.WHISPER_PARTS, roots)


def gpu_ready(roots=None) -> str:
    """"" when Whisper can run on the graphics card here, else why not."""
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() < 1:
            return "no NVIDIA graphics card found"
    except Exception as e:
        return f"ctranslate2: {e}"
    import gpu

    return gpu.load(gpu.WHISPER_PARTS, roots)


def loudness(pcm: bytes) -> float:
    """Peak level of a recording, 0 to 1. Near zero means the microphone heard nothing."""
    samples = array.array("h", pcm[: len(pcm) // 2 * 2])
    return max(max(samples, default=0), -min(samples, default=0)) / 32768


class Recorder:
    """Captures 16 kHz mono from the default microphone between start() and stop()."""

    def __init__(self, source: str = ""):
        self.source = source  # PulseAudio source name; empty = the default one
        self.on_chunk = None  # called with each 0.05 s of audio as it arrives (to show the voice)
        self.proc: subprocess.Popen | None = None
        self._chunks: list[bytes] = []
        self._reader: threading.Thread | None = None

    @staticmethod
    def available() -> bool:
        return bool(shutil.which("parec"))

    def start(self) -> None:
        cmd = ["parec", f"--rate={RATE}", "--channels=1", "--format=s16le", "--raw", "--latency-msec=50"]
        if self.source:
            cmd.append(f"--device={self.source}")
        self._chunks = []
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self._reader = threading.Thread(target=self._read, args=(self.proc,), daemon=True)
        self._reader.start()

    def _read(self, proc: subprocess.Popen) -> None:
        while True:
            chunk = proc.stdout.read(1600)  # 0.05 s
            if not chunk:
                return
            self._chunks.append(chunk)
            if self.on_chunk and self.proc is proc:
                self.on_chunk(chunk)

    def stop(self, tail: float = 0.0) -> bytes:
        """Stop recording and return what was captured (16-bit little-endian samples).

        `tail` keeps listening that many seconds first: the last word is still on its way
        through the audio system when the key comes up.
        """
        proc, self.proc = self.proc, None
        if not proc:
            return b""
        if tail:
            time.sleep(tail)
        proc.terminate()
        if self._reader:
            self._reader.join(2)
        try:  # reaped, so a finished parec does not stay in the process list looking like a recording
            proc.wait(2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        if proc.stdout:
            proc.stdout.close()
        return b"".join(self._chunks)


def runs(stretches: list, languages: list, least_sure: float = 0.7, least_long: int = int(0.75 * RATE)) -> list:
    """[(language, start, end)]: each stretch of speech ({language: likelihood}, start, end) given
    the likeliest of `languages` (any, when none are named), and neighbours in one language
    joined. A stretch shorter than `least_long` samples or less sure than `least_sure` (among
    `languages` alone) goes with the one before it (the first such with the one after); one
    run means no mix."""
    found = []
    for likely, start, end in stretches:
        if languages:
            total = sum(likely.get(code, 0.0) for code in languages) or 1.0
            likely = {code: likely.get(code, 0.0) / total for code in languages}
        lang = max(likely, key=likely.get)
        sure = likely.get(lang, 0.0) >= least_sure and end - start >= least_long
        if found and (not sure or found[-1][0] in (lang, None)):
            if found[-1][0] is None and sure:
                found[-1][0] = lang
            found[-1][2] = end
        else:
            found.append([lang if sure else None, start, end])
    found = [r for r in found if r[0] is not None]
    return [tuple(r) for r in found] if len(found) > 1 else []


class Named:
    """The speech model, asked which of the user's languages a recording is.

    faster-whisper can take the language from the pass it makes anyway (`multilingual=True`), but
    then it takes the likeliest of all hundred. This stands in for the model inside it and puts
    the likeliest of the named languages first, so one pass does both (a pass of its own cost
    about 0.6 s). With no languages named it only notes what was heard.
    """

    def __init__(self, model, languages: list):
        self._model, self._languages, self.heard = model, set(languages), ""
        self.sure = 1.0  # how likely the model found that language, 0 to 1

    def __getattr__(self, name):  # everything else is the model's own
        return getattr(self._model, name)

    def detect_language(self, encoder_output):
        results = self._model.detect_language(encoder_output)  # per recording: [("<|en|>", 0.9), ...], likeliest first
        if self._languages:
            results = [sorted(one, key=lambda pair: pair[0][2:-2] not in self._languages) for one in results]
        if results and results[0]:
            self.heard, self.sure = results[0][0][0][2:-2], results[0][0][1]
        return results


class Transcriber:
    """Whisper kept loaded after its first use. `small.en` reads a short sentence in under a second on CPU.

    `language` is for multilingual models such as `small`: one code ("it"), several ("en,it":
    each recording is taken as whichever of them it sounds most like), or "auto" for any language.
    Naming the languages you speak matters for short sentences, which are easily mistaken for
    some other language. English-only models (names ending in ".en") ignore it.
    """

    # Leaning to the last language. A short recording is easily taken for another language;
    # measured on short clips, the wrong guesses were all unsure (0.65), real English ones 0.97
    # or more. So when the model is less sure than UNSURE of a language other than the one you
    # last spoke clearly in, the recording is also written in that one, and kept that way unless
    # the first reading is better by more than MARGIN (Whisper's own mean log-probability per
    # token).
    UNSURE = 0.9
    MARGIN = 0.1
    LONG = 4.0  # seconds; a recording this long tells its language well enough by itself
    # Mixed languages. Whisper takes one language per half minute, so a message that went from
    # Italian to English to Chinese came back all English. When a long recording leaves the
    # model unsure (under UNSURE), the language of each stretch of speech between pauses is
    # found too, and if they differ each run of one language is written in it. A stretch counts
    # only when it is MIXED_LONG seconds or more and MIXED_SURE sure of its language, weighed
    # among the languages you speak alone; others go with the stretch before them. 0.7 was
    # chosen on real recordings: 0.6 also split an Italian sentence with an English phrase in
    # it.
    MIXED_SURE = 0.7
    MIXED_LONG = 0.75
    MARK = "(?)"

    def __init__(self, model: str = "small.en", language: str | list = "en", device: str = "cpu",
                 gpu_model: str = "large-v3-turbo"):
        self.name = model
        # Where it runs: "cpu", "gpu", or "auto" (the graphics card when it can, see gpu_ready).
        # On the card it is `gpu_model`, a larger model that the card runs as fast as the
        # processor runs `small` and that gets more words right (docs/dev/facts.md).
        self.device, self.gpu_model = device, gpu_model
        self.running = ""  # what the loaded model is and where: "large-v3-turbo on the graphics card"
        self.why_not_gpu = ""  # why it is on the processor although the card was wanted
        self.languages = ["en"] if model.endswith(".en") else codes(language)  # empty: any language
        self.heard = ""  # the language of the last recording
        self.lean = True  # see UNSURE; `whisper_lean` in the settings
        self.mixed = True  # see MIXED_SURE; `whisper_mixed` in the settings
        self.mixed_cpu_max = 60.0  # seconds; `whisper_mixed_cpu_max`
        self.parts: list = []  # the languages of the last recording, in order, when it mixed them
        self.last = ""  # the language last heard for sure (or in a long recording)
        self.leaned = False  # the last recording was taken in `last` instead of the model's guess
        self.unsure = 0.4  # words the model was less sure of than this are marked; 0: none. `whisper_unsure`
        self.marked = ""  # the last recording's words, those it was unsure of followed by MARK
        self._model = None
        self._named = None  # Named, when the language is found in the same pass as the words
        self._lock = threading.Lock()
        # One recording at a time: a second hold can end while the first is being written down,
        # and the language and marks are kept on this object (and on Named) between steps.
        self._busy = threading.Lock()

    @staticmethod
    def available() -> bool:
        return importlib.util.find_spec("faster_whisper") is not None

    def load(self) -> None:
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel  # slow import, and downloads the model once

                model = None
                if self.device in ("gpu", "auto"):
                    self.why_not_gpu = gpu_ready()
                    if not self.why_not_gpu:
                        try:
                            model = WhisperModel(self.gpu_model, device="cuda", compute_type="float16")
                            self.running = f"{self.gpu_model} on the graphics card"
                        except Exception as e:  # out of memory, a driver too old for the libraries
                            self.why_not_gpu = f"{type(e).__name__}: {e}"
                if model is None:
                    model = WhisperModel(self.name, device="cpu", compute_type="int8")
                    self.running = f"{self.name} on the processor"
                # Several languages, or any: find the language in the pass that writes the words.
                # Needs a faster-whisper that can do that (1.1 or later); older ones go the long way.
                if len(self.languages) != 1 and "multilingual" in inspect.signature(model.transcribe).parameters:
                    self._named = model.model = Named(model.model, self.languages)
                self._model = model
                if self.running.endswith("on the graphics card"):
                    self._warm()

    def _warm(self) -> None:
        """One pass on a second of silence. On the card the first pass after a load took 0.65 s
        and each later one 0.2 s; on the processor this saved 0.05 s for 0.7 s, so not there."""
        import numpy as np
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        silence = np.zeros(RATE, np.float32)
        try:
            get_speech_timestamps(silence, VadOptions())  # the voice filter's own model loads on first use
            segments, _ = self._model.transcribe(silence, language=(self.languages or ["en"])[0], beam_size=1,
                                                 vad_filter=False, condition_on_previous_text=False,
                                                 word_timestamps=self.unsure > 0,
                                                 **({"multilingual": True} if self._named else {}))
            list(segments)
        except Exception:  # noqa: BLE001  only a head start: the user's own words are written down anyway
            pass

    def unload(self) -> None:
        """Give the model's memory back; the next use loads it again. A recording being written
        down keeps it until it is done."""
        with self._busy, self._lock:
            self._model = self._named = None
        gc.collect()
        # glibc keeps freed memory for the process: a hub-like process still held 1.4 GB of it
        # after the card's model was let go (0.46 GB for the processor's) until trimmed.
        libc = ctypes.CDLL(None)
        if hasattr(libc, "malloc_trim"):  # glibc only
            libc.malloc_trim(0)

    def transcribe(self, pcm: bytes) -> str:
        with self._busy:
            return self._transcribe(pcm)

    def _transcribe(self, pcm: bytes) -> str:
        import numpy as np

        self.load()
        audio = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
        named, options = self._named, {}
        language = self.languages[0] if len(self.languages) == 1 else None
        if named:  # the language is decided inside, half a minute at a time; the one given here is only a start
            named.heard, language, options = "", (self.languages or ["en"])[0], {"multilingual": True}
        elif len(self.languages) > 1:  # which of the user's languages is this? (a pass of its own)
            likely = dict(self._model.detect_language(audio)[2])
            language = max(self.languages, key=lambda code: likely.get(code, 0.0))
            sure = likely.get(language, 0.0)
        text, score, info, marked = self._write(audio, language, options)
        self.heard = named.heard if named else getattr(info, "language", language or "")
        if named:
            sure = named.sure
        elif len(self.languages) <= 1:
            sure = 1.0
        long = len(audio) / RATE >= self.LONG
        self.leaned = False
        if (self.lean and text and not long and sure < self.UNSURE and self.last and self.last != self.heard
                and self.last in self.languages):
            other, other_score, _, other_marked = self._write(audio, self.last, {})
            if other and score <= other_score + self.MARGIN:
                text, marked, self.heard, self.leaned = other, other_marked, self.last, True
            else:
                sure = 1.0  # clearly the other language: a change of language
        self.parts = []
        slow = self.mixed_cpu_max and self.running.endswith("on the processor") and len(audio) / RATE > self.mixed_cpu_max
        if self.mixed and long and not slow and text and sure < self.UNSURE and len(self.languages) != 1:
            runs = self._runs(audio)
            if len(runs) > 1:
                written = [(lang, *self._write(audio[start:end], lang, {})[::3]) for lang, start, end in runs]
                written = [part for part in written if part[1]]
                if len({lang for lang, _, _ in written}) > 1:
                    text = " ".join(words for _, words, _ in written)
                    marked = " ".join(m for _, _, m in written)
                    self.parts = [lang for lang, _, _ in written]
                    spoken = {}
                    for lang, start, end in runs:
                        spoken[lang] = spoken.get(lang, 0) + end - start
                    self.heard, self.leaned = max(spoken, key=spoken.get), False
        if self.heard and (sure >= self.UNSURE or long):  # none when the voice filter left nothing
            self.last = self.heard
        self.marked = marked
        return text

    def _runs(self, audio) -> list:
        """[(language, start, end)] in samples: the recording cut at its pauses, each stretch's
        language found, and neighbours in one language joined."""
        from faster_whisper.audio import pad_or_trim
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        spans = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=300, speech_pad_ms=150))
        if len(spans) < 2:
            return []
        model = self._model
        inner = getattr(model.model, "_model", model.model)  # past Named, which would reorder them
        found = []
        # One stretch at a time: each is taken as 30 s of sound, and all of a minute's take at once
        # needed 2.7 GB more on the processor's `small` (one at a time 0.14 GB, and quicker).
        for span in spans:
            features = pad_or_trim(model.feature_extractor(audio[span["start"]:span["end"]]))[None]
            found += inner.detect_language(model.encode(features))
        return runs([({token[2:-2]: p for token, p in likely}, span["start"], span["end"]) for span, likely in zip(spans, found)],
                    self.languages, self.MIXED_SURE, int(self.MIXED_LONG * RATE))

    def _write(self, audio, language: str | None, options: dict) -> tuple:
        """The words in a recording, Whisper's mean log-probability per token for them, its info,
        and the words again with those it was less sure of than `unsure` marked."""
        # The voice filter drops silence first; without it Whisper invents words for an empty recording.
        # Each word's probability comes with its timing: 4 ms more on the card (docs/dev/facts.md).
        segments, info = self._model.transcribe(audio, language=language, beam_size=1, vad_filter=True,
                                                condition_on_previous_text=False, word_timestamps=self.unsure > 0,
                                                **options)
        segments = list(segments)  # the work happens here, as the pieces are read
        sizes = [max(1, len(getattr(s, "tokens", None) or ())) for s in segments]
        score = (sum(getattr(s, "avg_logprob", 0.0) * n for s, n in zip(segments, sizes)) / sum(sizes)
                 if segments else float("-inf"))
        text = " ".join(s.text.strip() for s in segments).strip()
        words = [w for s in segments for w in (getattr(s, "words", None) or ())]
        marked = "".join(w.word + (self.MARK if w.probability < self.unsure else "") for w in words).strip()
        return text, score, info, marked or text


def codes(languages: str | list) -> list:
    """`"en, IT"`, `"en it"` or a list, as lower-case codes. "auto" (any language) gives none."""
    text = languages if isinstance(languages, str) else ",".join(languages)
    found = [c.lower() for c in text.replace(",", " ").split()]
    return [] if any(c in ANY for c in found) else list(dict.fromkeys(found))


def setup(languages: str | list, model: str = "small.en") -> tuple:
    """The `whisper_model` and `whisper_language` for someone who speaks `languages`.

    English alone gets the English-only model of the same size. Anything else gets the
    multilingual one, told which languages to expect; "auto" lets it guess among all of them.
    Measured (tests/stt_speed.py): the two models are equally quick, and several languages
    cost no more than one since the language is found in the same pass (see Named). What
    naming them buys is that a short recording is not taken for a language you never speak.
    Raises ValueError for a code Whisper does not have.
    """
    text = languages if isinstance(languages, str) else ",".join(languages)
    wanted = codes(text)
    if not wanted and not any(c.lower() in ANY for c in text.replace(",", " ").split()):
        raise ValueError("name at least one language, for example: en  or  en,it  (auto = any language)")
    unknown = [c for c in wanted if c not in LANGUAGES]
    if unknown:
        raise ValueError(f"not a language code the speech model knows: {', '.join(unknown)}"
                         "  (examples: en English, it Italian, es Spanish, fr French, de German, zh Chinese)")
    size = model[:-3] if model.endswith(".en") else model
    if wanted == ["en"]:
        return (size + ".en" if size in SIZES else size), "en"
    return size, ",".join(wanted) or "auto"


def save_languages(path: str, languages: str | list) -> tuple:
    """Write the choice into the user's config.json, keeping everything else in it."""
    try:
        with open(path) as f:
            saved = json.load(f)
    except FileNotFoundError:
        saved = {}
    model, language = setup(languages, saved.get("whisper_model") or "small.en")
    saved.update(whisper_model=model, whisper_language=language)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(saved, f, indent=2)
    os.replace(path + ".tmp", path)
    return model, language


def describe(model: str, language: str) -> str:
    spoken = "English" if model.endswith(".en") else "any language" if not codes(language) else ", ".join(codes(language))
    return f"push-to-talk listens for: {spoken}  (model {model})"


if __name__ == "__main__":  # stt.py languages CONFIG [CODES]: show or choose; used by `sidetone languages`
    import sys

    if len(sys.argv) < 3 or sys.argv[1] != "languages":
        sys.exit("usage: stt.py languages CONFIG [CODES]")
    try:
        if len(sys.argv) > 3:
            print(describe(*save_languages(sys.argv[2], " ".join(sys.argv[3:]))))
        else:
            try:
                with open(sys.argv[2]) as f:
                    saved = json.load(f)
            except FileNotFoundError:
                saved = {}
            print(describe(saved.get("whisper_model") or "small.en", saved.get("whisper_language") or "en"))
    except ValueError as e:  # an unknown code, or a config.json that is not JSON (left untouched)
        sys.exit(str(e))
