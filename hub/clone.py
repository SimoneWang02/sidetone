"""Voices copied from recordings, said by Pocket TTS (English only): which recordings to copy
from, and the example clip made from them. The voice itself is that clip, `<voices_dir>/<Name>.wav`."""
from __future__ import annotations

import importlib.util
import json
import os
import re

import sndfile

RATE = 24000  # Pocket's and Kokoro's
MAX_SECONDS = 15
MIN_SECONDS = 3
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ]{0,31}")
PREFIX = "clone:"
TERMS = "https://huggingface.co/kyutai/pocket-tts"


def has_pocket() -> bool:
    return importlib.util.find_spec("pocket_tts") is not None


def refused(e: Exception) -> bool:
    """Whether Pocket could not copy a voice because Kyutai's terms are not accepted on Hugging
    Face (or nobody is logged in there): its cloning weights are kept behind them."""
    return isinstance(e, ValueError) and "huggingface" in str(e)


def speech(samples, rate: int) -> list:
    """The spoken parts of a recording as floats, the talk key's clicks and the pauses cut out.
    The first 0.35 s and the last 0.5 s go (the key going down, and coming up after the release
    delay); then each stretch within 35 dB of the loudest 20 ms and longer than 0.25 s (shorter is
    a click or a knock), with 0.12 s kept around it. A cloned voice copies whatever noise its
    example has, at the start and end of every line."""
    import numpy as np

    x = np.asarray(samples, dtype=np.float32)[int(0.35 * rate):max(0, len(samples) - int(0.5 * rate))]
    hop = int(0.02 * rate)
    n = len(x) // hop
    if n == 0:
        return []
    level = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9)
    loud = np.concatenate([[False], level > level.max() - 35, [False]])
    edges = np.flatnonzero(loud[1:] != loud[:-1])  # where a loud stretch starts, then where it ends
    pad = int(0.12 * rate)
    return [x[max(0, a * hop - pad):b * hop + pad] for a, b in zip(edges[::2], edges[1::2])
            if (b - a) * hop > 0.25 * rate]


def speech_seconds(path: str) -> float:
    """How many seconds of `path` a copy would use: its speech, the clicks and pauses cut."""
    samples, rate = sndfile.read(path)
    return sum(len(part) for part in speech(samples, rate)) / rate


def example(paths: list) -> bytes:
    """The clip a voice is copied from: the speech of each file in turn, each part evened out,
    up to MAX_SECONDS, as 16-bit mono at RATE. ValueError if there is too little speech."""
    import numpy as np

    out, total = [], 0
    for path in paths:
        samples, rate = sndfile.read(path)
        for part in speech(samples, rate):
            part = part / (np.abs(part).max() + 1e-9) * 0.9
            if rate != RATE:
                part = np.interp(np.arange(0, len(part), rate / RATE), np.arange(len(part)), part)
            out.append(part)
            total += len(part)
        if total >= MAX_SECONDS * RATE:
            break
    if total < MIN_SECONDS * RATE:
        raise ValueError(f"too little speech to copy a voice from: {MIN_SECONDS} seconds at least")
    return (np.concatenate(out)[:MAX_SECONDS * RATE] * 32767).astype("<i2").tobytes()


def recordings(folder: str, count: int = 8) -> list:
    """Kept English recordings fit to copy a voice from, newest first: 6 to 15 s each. Each is
    the line of list.jsonl with "path", and "ticked" on the first ones that make MAX_SECONDS."""
    try:
        with open(os.path.join(folder, "list.jsonl")) as f:
            lines = [json.loads(line) for line in f if line.strip()]
    except (OSError, ValueError):
        return []
    found, total = [], 0.0
    for line in reversed(lines):
        path = os.path.join(folder, str(line.get("file", "")))
        if line.get("language") != "en" or not 6 <= float(line.get("seconds") or 0) <= 15 or not os.path.isfile(path):
            continue
        found.append({**line, "path": path, "ticked": total < MAX_SECONDS})
        total += float(line["seconds"])
        if len(found) == count:
            break
    return found
