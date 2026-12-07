# Speak-line count, cut at Claude Code's own Stop records

Run with `python3` (read-only over `~/.claude/projects`). Result on 2026-12-07, 14 days:

```
('other', 'SILENT') 21
('other', 'said') 11
('reminded', 'SILENT') 7
('reminded', 'said') 892
('woken', 'SILENT') 10
('woken', 'said') 42
```

"other" (no reminder, no wake marker) is left out of the report: labs and times the voice was off.

**Correction, same night**: the "woken" rows above mix in times the voice was off. Counted
again with the woken turns split by whether the session's last typed prompt got the reminder:
woken with the voice on, 37 said and 0 silent; woken in a session that never had a typed
prompt (labs, background sessions, `diary`), 5 said and 13 silent. The report uses these.

```python
"""Turns cut at Claude Code's own Stop record (system/stop_hook_summary with speak.sh in it): was
anything said? The line counts if it is in any text since the previous Stop (display.sh speaks
it as it streams)."""
import json, glob, os, re, time, collections
since = time.time() - 14 * 86400
tag = re.compile(r"<speak[\s>]")
c = collections.Counter(); ex = []
for f in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(f) < since: continue
    texts, reminded, woke = [], False, False
    for line in open(f, errors="replace"):
        try: d = json.loads(line)
        except ValueError: continue
        if d.get("isSidechain"): continue
        t = d.get("type")
        if t == "attachment":
            a = d.get("attachment") or {}
            if a.get("hookEvent") == "UserPromptSubmit" and "VOICE MODE" in str(a.get("stdout", "")): reminded = True
        elif t == "user":
            m = (d.get("message") or {}).get("content")
            s = m if isinstance(m, str) else json.dumps(m)
            if "<task-notification" in s or "agent-message" in s or "cross-session-message" in s or "Stop hook feedback" in s: woke = True
        elif t == "assistant":
            m = d.get("message") or {}
            if m.get("model") == "<synthetic>": continue
            texts += [x.get("text", "") for x in m.get("content") or [] if isinstance(x, dict) and x.get("type") == "text"]
        elif t == "system" and d.get("subtype") == "stop_hook_summary" and "speak.sh" in str(d.get("hookInfos")):
            if texts:
                kind = "reminded" if reminded else "woken" if woke else "other"
                said = any(tag.search(x) for x in texts)
                c[(kind, "said" if said else "SILENT")] += 1
                if not said and len(ex) < 10: ex.append((kind, os.path.basename(os.path.dirname(f))[-22:], texts[-1][:70].replace("\n", " ")))
            texts, reminded, woke = [], False, False
for k, v in sorted(c.items()): print(k, v)
for e in ex: print(e)
```
