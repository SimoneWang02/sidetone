"""Writes parts.json next to this file: 60 distinct first parts of lines from voice.log (seed 7), as the other scripts read."""
import json, os, random, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hub"))
from tts import sentences
seen = []
for line in open(os.path.expanduser("~/.local/state/sidetone/voice.log"), errors="replace"):
    m = re.search(r"voice=([a-z]{2}_\w+) .*speech=(.*)", line.replace("\0", ""))
    if m:
        p = sentences(m.group(2))
        if p and p[0] not in seen and len(p[0]) < 400:
            seen.append(p[0])
random.seed(7)
json.dump(random.sample(seen, 60), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts.json"), "w"))
