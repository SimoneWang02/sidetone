# Lab, 2026-12-07 00:35: the Interrupt event and rewakeSummary (Claude Code 2.1.337, haiku)

A throwaway folder `/tmp/st-research-lab-fndG` with only its own `.claude/settings.json` (`--setting-sources project`, no Sidetone hooks, no hub). Settings:

```json
{
  "hooks": {
    "Interrupt": [{"hooks": [{"type": "command", "command": "/tmp/st-research-lab-fndG/dump.sh Interrupt"}]}],
    "Stop": [{"hooks": [{"type": "command", "command": "/tmp/st-research-lab-fndG/dump.sh Stop"},
                        {"type": "command", "command": "/tmp/st-research-lab-fndG/wake.sh", "asyncRewake": true, "timeout": 60, "rewakeSummary": "Your words, by voice"}]}]
  }
}
```

1. A long reply, Escape 4 s in. Only an `Interrupt` payload was written, no `Stop`:

```json
{"session_id":"80cb9d14-a8a1-4ace-9107-e9e64ad7e175","transcript_path":"/home/WangoNYU/.claude/projects/-tmp-st-research-lab-fndG/80cb9d14-a8a1-4ace-9107-e9e64ad7e175.jsonl","cwd":"/tmp/st-research-lab-fndG","scratchpad_dir":"/tmp/claude-1000/s/488212752422/scratchpad","prompt_id":"4dd7e12c-2207-4641-a1cd-c9bbf5db9b3a","permission_mode":"default","effort":{"level":"medium"},"hook_event_name":"Interrupt","source":"user","reason":"stop","via":"terminal"}

```

2. A short turn; `wake.sh` (asyncRewake) slept 4 s and exited 2. The terminal showed:

```
● hello
✻ Sautéed for 1s · done 12:35 AM
● Your words, by voice
● PINEAPPLE
```

So the hook setting `rewakeSummary` replaces "Stop hook feedback" (marked internal in Claude Code's program).
