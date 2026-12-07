# Night report: research (2026-12-07)

Branch `night/research`. No code changed: this session reads, runs and reports. Bugs found in
other sessions' files are also in their inboxes.

Status: in progress (started 00:15). Sections 1 to 6 are the ones the rules ask for; 7 to 9 are
what the brief asks for (evaluation, outward, what to build next).

**The point, first.** The core works: 98.8% of replies carry their spoken line, and 97% of
lines are said while the reply still streams. The weakest spots are where nothing is said at
all (a turn that ends without a line: one in six of the turns that wake by themselves), the
six-second wait before a permission prompt is spoken, and a project that has grown wide
(pixel-art characters, voice cloning, a settings window the size of the hub) faster than the
path a newcomer takes through it has been tried.

## 1. Found

Ranked by how much it would hurt a user.

1. **A turn that ends without a speak line is silent.** `hub/hub.py:390`: on `Stop` with no
   line the hub only flashes "done" on the overlay. Measured over the author's last 14 days of
   transcripts (read-only; `night-notes/compliance.py`, `night-notes/woken.py`): of 818 real
   replies to a prompt that got the reminder, 808 carry the line (98.8%). Of 84 turns that
   woke without a prompt (another session's message, a background task ending), which get no
   reminder at all, 70 carry it: one in six ends in silence. The misses look alike: "The
   commit is in, and the push is running the full test suite. I'll wait for it to finish."
   Claude does not count a reply that waits on background work as its final message. For an
   eyes-free user this is the worst failure: the session stopped and nothing tells you. Not
   a code bug; see section 4, item 1.
2. **The context arc is measured against a window the sessions never reach.** `hub/base.py:376`
   `context_window: int = 1_000_000`. Claude Code 2.1.334 "Changed auto-compact's per-model
   auto setting to near 400K on most current 1M models". The author's last three compactions
   (all automatic) came at 332K, 383K and 250K tokens. So the arc reads a quarter to a third
   full at the moment Claude Code compacts, and never gets near full. See section 4, item 3.
3. **README promises a spoken name that no longer exists.** `README.md`, "Several sessions
   take turns": "without an overlay the project's name is spoken first when more than one
   session is active." That was `label: auto`, dropped on 2026-11-20 (commit b46c975);
   `label` is now `always` or `never`, `never` by default (`hub/hub.py:1256`). A Linux user
   (no overlay) with two sessions hears lines with nothing to say whose they are but the voice.
4. **A checkout path with a space breaks every hook.** `install.sh:134` writes the checkout's
   path into each hook command unquoted; Claude Code runs the command through a shell, so
   `/home/me/my code/sidetone/hooks/report.sh` splits at the space. Claude Code 2.1.337 now
   detects this ("the hook's command passes ... without quotes, so the shell split it at the
   space", read in its program), but the install is still broken. Rare on WSL (home folders
   seldom have spaces), likely for anyone who clones under `/mnt/c/Users/First Last/`. Not
   run; read from the code. Owner: hooks (in their inbox).
5. **No word on why the overlay did not start.** `hub/hub.py:1298`: when `powershell.exe` or
   `wslpath` is not found (WSL with `appendWindowsPath = false`, or plain Linux) the hub skips
   the overlay and logs nothing; `sidetone status` (`bin/sidetone:81`) says nothing about the
   overlay either. A newcomer whose overlay never appears has no line to read. Read from the
   code. Owner: hub (in their inbox).
6. **Dead code**: `SessionTable.active_count` and `ACTIVE_WINDOW` (`hub/state.py:35`, `:404`)
   are called by nothing, not even tests; left by the change in item 3.
7. **Documentation that the code no longer matches** (details in section 5):
   - `CLAUDE.md`, Deps: "An NVIDIA RTX 5070 ... nothing in the project uses it yet". Push-to-talk
     and the voice run on it (`hub/gpu.py`, `whisper_device`, `voice_device`; `hub.log`: "the
     voice is made on the graphics card").
   - `CLAUDE.md`, "Where the code is": leaves out `characters.py` (2184 lines, the largest hub
     file), `sketch.py`, `clone.py`, `gpu.py`, `language.py`; `tts.py` is said to hold
     Kokoro, Piper and Kokoro's Chinese model, and now holds Pocket TTS too.
   - `CLAUDE.md`: the VS Code extension is "(0.8.0)"; `vscode/package.json` says 0.9.0.
   - `CLAUDE.md`, Testing: "all of them on each push (52 s)". Measured tonight: 114 to 115 s.
   - `README.md`, Tests: "128 tests". There are 601.
   - `README.md`, Costs: "Cloning a voice from a recording is not something Kokoro can do."
     True of Kokoro, but Sidetone now clones (`sidetone voice clone`, Pocket TTS); the README
     never mentions it.
   - `README.md`, Costs: "A few dozen extra tokens per prompt". The reminder alone is 763
     characters, 144 words, about 180 tokens, on every prompt (1030 characters in plan mode),
     and each stays in the conversation.
   - `README.md` lists 12 keys and about 35 commands; `bin/sidetone` has more (`mute`,
     `voice clone`, `new-session`, `talk`, `settings reset`, `terminal jump|window|new`,
     `recordings`, `mode-events`), and the keys for mute, end, clear, mode and new session are
     not in the table. Expected: documentation is step 7 of `TODO.md`.
8. **TODO.md items the code shows are stale** (details in section 5): the "Found on the way"
   note under "Ending shows its progress" (the `shell` status is handled since commit
   400ebf4, `hub/claude_sessions.py:25`); "Today `install.sh` fetches only English" under
   "Languages as packs" (it runs `sidetone languages`, which fetches packs); the Mac branch
   "has gone apart from main (19 and 21 commits)": it is now 204 commits behind and 21
   ahead, untouched since 2026-11-24.

(more coming: test health from five runs, features.md against the code)

## 2. Fixed

Nothing: this branch changes no code.

## 3. Measured

- **Speak-line compliance**: 98.8% of reminded replies (808 of 818), 83% of turns that woke
  without a prompt (70 of 84), over 14 days of the author's transcripts. Of the 808, 805 have
  the line first, as asked. Spoken lines in `voice.log` by source since 2026-11-16: 1812 while
  streaming, 53 at `Stop` (the stream missed it), 4 from hooks with no hub.
- **Where sessions compact**: 332K, 383K, 250K tokens (the last three automatic compactions,
  2026-12-03 to 2026-12-07, from `compactMetadata` in the transcripts).
- **The reminder's size**: 763 characters, 144 words (1030 characters in plan mode).
- **Test suite**: each run passed, 601 tests, 114.6 s and 115.2 s (runs 1 and 2) on an idle
  machine (load 1.1 to 1.7 on 24 threads). Time by file: `test_characters` 50.6 s for 59
  tests, `test_hub` 47.4 s for 278, everything else 14 s. Five runs: in progress.
- **Live hub log since 2026-11-16** (read-only): 3 tracebacks in three weeks, none since
  2026-12-01 (a `NameError` on 2026-11-16, fixed long ago; two connection resets from a client
  hanging up). One native crash on 2026-11-17 (onnxruntime, "terminate called", the voice
  model at start). Eight "overlay could not start: Input/output error: 'powershell.exe'",
  each right before the PC went down (Windows interop gone), so not a Sidetone fault.

## 4. For the author to decide

1. **What to say when a turn ends with no line** (Found 1). Today: silence and a flash.
   Options: (a) say "<name> is done" in the session's voice; (b) say the first sentence of
   the final message when it is short and plain; (c) keep silence. My recommendation: (a) as
   a setting, on by default, because a silent stop defeats the point of the tool, and a fixed
   line cannot read out code or paths. When the session file says `shell` (a command left
   running), the line could be "<name> is waiting on background work".
2. **Speak a permission prompt at once when you are not looking at its terminal** (section 9,
   item 1). Today every prompt and question waits about 6 s for Claude Code's notification.
3. **The context arc's window** (Found 2): count against the auto-compact window (about 400K;
   Claude Code's status line now does the same) or keep 1M? I recommend 400K as the new
   default, since "full" should mean "about to compact". The window is already a setting.
4. **The Mac and Linux port branch** is 204 commits behind main and untouched for 13 days.
   The first version is meant to cover every platform; each day makes the merge harder. My
   recommendation: decide now whether the first version waits for it; if yes, merge main into
   it before any more features land.

## 5. Proposed text for TODO.md / features.md

(filling in)

## 6. Not checked

(filling in)

## 7. Evaluation

(filling in)

## 8. Outward

(filling in)

## 9. What would cut attention latency next

(filling in)
