"""Of the turns that got the VOICE MODE reminder, how many final messages carry a speak line, and where."""
import json, glob, os, re, sys, time, collections
since = time.time() - 14 * 86400
tag = re.compile(r"^\s*<speak(\s[^>]*)?>.*</speak>\s*$", re.M)
anytag = re.compile(r"<speak")
stats = collections.Counter(); models = collections.Counter(); first = collections.Counter(); miss_examples = []
for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(f) < since: continue
    turn = None  # {"reminded": bool, "last_text": str, "model": str}
    def close(t):
        if not t or not t["reminded"]: return
        if t["last_text"] is None: stats["no final text (interrupted/none)"] += 1; return
        txt = t["last_text"]
        if tag.search(txt):
            stats["line"] += 1
            first["first line" if tag.match(txt.split("\n",1)[0]) or txt.lstrip().startswith("<speak") else "not first"] += 1
        elif anytag.search(txt): stats["tag but not own line"] += 1
        else:
            stats["no tag"] += 1; models[t["model"]] += 1
            if len(miss_examples) < 12: miss_examples.append((os.path.basename(os.path.dirname(f))[-25:], t["model"], txt[:90].replace("\n"," | ")))
    for line in open(f, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        if d.get("isSidechain"): continue
        t = d.get("type")
        if t == "user":
            c = (d.get("message") or {}).get("content")
            real = isinstance(c, str) or (isinstance(c, list) and not any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c))
            if real and not d.get("isMeta"):
                close(turn); turn = {"reminded": False, "last_text": None, "model": ""}
        elif t == "attachment" and turn is not None:
            a = d.get("attachment") or {}
            if a.get("hookEvent") == "UserPromptSubmit" and "VOICE MODE" in str(a.get("stdout", "")): turn["reminded"] = True
        elif t == "assistant" and turn is not None:
            m = d.get("message") or {}
            texts = [x.get("text", "") for x in m.get("content") or [] if isinstance(x, dict) and x.get("type") == "text"]
            if texts: turn["last_text"] = "\n".join(texts); turn["model"] = m.get("model", "")
    close(turn)
print(dict(stats)); print("where:", dict(first)); print("misses by model:", dict(models))
for e in miss_examples: print(e)
