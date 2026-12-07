"""Turns that did not start with a reminded prompt: what started them, and whether the final message has a speak line."""
import json, glob, os, re, time, collections
since = time.time() - 14 * 86400
tag = re.compile(r"^\s*<speak(\s[^>]*)?>.*</speak>\s*$", re.M)
c = collections.Counter(); ex = collections.defaultdict(list)
for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(f) < since: continue
    starts = []  # (kind, reminded, last_text)
    cur = None
    for line in open(f, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        if d.get("isSidechain"): continue
        t = d.get("type")
        if t == "user":
            m = (d.get("message") or {}).get("content")
            if isinstance(m, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in m): continue
            text = m if isinstance(m, str) else " ".join(x.get("text", "") for x in m or [] if isinstance(x, dict))
            kind = "task-notification" if "<task-notification" in text else "meta" if d.get("isMeta") else "command" if text.lstrip().startswith("<command") or "<local-command" in text else "prompt"
            cur = {"kind": kind, "reminded": False, "text": None}; starts.append(cur)
        elif t == "attachment" and cur is not None:
            a = d.get("attachment") or {}
            if a.get("hookEvent") == "UserPromptSubmit" and "VOICE MODE" in str(a.get("stdout", "")): cur["reminded"] = True
            if a.get("type") not in (None, "hook_success") and cur["kind"] == "prompt" and not cur["reminded"]:
                pass
        elif t == "assistant" and cur is not None:
            m = d.get("message") or {}
            texts = [x.get("text", "") for x in m.get("content") or [] if isinstance(x, dict) and x.get("type") == "text"]
            if texts and m.get("model") != "<synthetic>": cur["text"] = "\n".join(texts)
    if not any(s["reminded"] for s in starts): continue  # sessions without the hooks (labs)
    for s in starts:
        if s["reminded"] or s["text"] is None: continue
        k = (s["kind"], "line" if tag.search(s["text"]) else "none")
        c[k] += 1
        if len(ex[k]) < 4: ex[k].append(s["text"][:80].replace("\n", " | "))
for k, v in sorted(c.items()): print(k, v)
for k, v in ex.items(): print(k, v)
