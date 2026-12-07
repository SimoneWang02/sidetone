# Night report: research (2026-12-07)

Branch `night/research`. No code changed: this session reads, runs and reports. Bugs found in
other sessions' files are also in their inboxes.

Status: done at 01:50 (started 00:15); merge rehearsal added 05:20 to 05:50 and again at 07:19 (section 11); the morning merge sheet in `night-notes/morning.md`.
Sections 1 to 6 are the ones the rules ask for; 7 to 10 are what the brief asks for
(evaluation, outward, what to build next, test health); 11 is the morning's merge rehearsal.

**The point, first.** The core works: 99.2% of prompted turns are spoken, and 97% of lines
are said while the reply still streams. The weak spots: a turn that ends without its line is
silent (rare, about one every two days, but it is the failure an eyes-free user never
notices), every permission prompt waits six seconds before it is spoken, the context arc
counts against a window sessions never reach, and the project has grown wide (pixel-art
characters, voice cloning, a settings window the size of the hub) faster than the newcomer's
path through it has been tried. My top three to build: a line for a turn that ends without
one, a prompt spoken at once when you are not looking at its terminal, and a Claude Code
version check (it also opens the door to the new `Interrupt` event).

## 1. Found

Ranked by how much it would hurt a user.

1. **A turn that ends without a speak line is silent.** `hub/hub.py:391`: on `Stop` with no
   line the hub only flashes "done" on the overlay. Measured over the author's last 14 days of
   transcripts, each turn cut at Claude Code's own record of its `Stop` and counted as spoken
   when its line streamed at any point (read-only; `night-notes/speak-line-count.md`): of 899
   turns that began with a reminded prompt, 892 were spoken (99.2%) and 7 were silent, about
   one every two days. Turns that woke by themselves (a background task ending, another
   session's message, a spoken follow-up) in a session with the voice on: 37 of 37 spoken.
   The 7 misses look alike: "v0.2 is written. Two test sessions are running now ...", "The
   commit is in, and the push is running the full test suite. I'll wait for it to finish."
   Claude does not count a reply that waits on background work as its final message. Apart
   from those: a session that never got a typed prompt (a background session, or one started
   with its task) never gets the reminder, and 13 of its 18 turns were silent; `TODO.md:440`
   already knows this for `claude --bg`. Rare, but for an eyes-free user it is the worst
   failure: the session stopped and nothing tells you. Not a code bug; see section 4, item 1.
2. **The context arc is measured against a window the sessions never reach.** `hub/base.py:376`
   `context_window: int = 1_000_000`. Claude Code 2.1.334 "Changed auto-compact's per-model
   auto setting to near 400K on most current 1M models". The author's last three compactions
   (all automatic) came at 332K, 383K and 250K tokens. So the arc reads a quarter to two fifths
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
6. **Every word you say is kept in plain text, for good.** `hub/talk.py:157` writes each
   transcript in full to `hub.log`, and `voice.log` keeps every spoken line; `log`
   (`hub/base.py:823`) only appends, and nothing trims or rotates either file. The author's
   `hub.log` holds 1751 transcripts in 1.36 MB after three weeks. Recordings are off by default
   (`keep_recordings`), so a newcomer would not expect the words to stay. Not a disk problem
   (about 35 MB a year at the author's pace); a privacy one for a public tool. The `TODO.md`
   item "What Sidetone does to your machine" (line 754) lists recordings but not the logs.
   For the author: say it on that page, and perhaps a setting that keeps only the last N days
   or leaves the words out.
7. **Dead code**: `SessionTable.active_count` and `ACTIVE_WINDOW` (`hub/state.py:35`, `:404`)
   are called by nothing, not even tests; left by the change in item 3. The rest is clean:
   every one of the 166 settings (`Config`, `overlay.DEFAULTS`, `terminal.DEFAULTS`) is read
   outside the settings window; every other function in `hub/` is called (three only by tests
   or tools: `sndfile.write_ogg` by `tests/record_samples.py`, `stt.gpu_libraries` by
   `install.sh`, `SpeechQueue.wait_idle` by tests); every endpoint the hooks and `sidetone`
   call is served. The two `shortcut:` comments still hold: `hub/base.py:30` (the mode key
   guesses the next permission mode; still no hook reports a switch, only the opt-in
   telemetry) and `hub/hub.py:438` (a record per subagent kept for the session's life).
8. **Documentation that the code no longer matches** (details in section 5):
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
9. **TODO.md items the code shows are stale** (details in section 5): the "Found on the way"
   note under "Ending shows its progress" (the `shell` status is handled since commit
   400ebf4, `hub/claude_sessions.py:25`); "Today `install.sh` fetches only English" under
   "Languages as packs" (it runs `sidetone languages`, which fetches packs); the Mac branch
   "has gone apart from main (19 and 21 commits)": it is now 205 commits behind and 21
   ahead, untouched since 2026-11-24.

Test-suite health is in section 10.

## 2. Fixed

Nothing: this branch changes no code.

## 3. Measured

- **Speak-line compliance**, 14 days of the author's transcripts, turns cut at Claude Code's
  `Stop` record: 99.2% of turns after a reminded prompt were spoken (892 of 899); turns that
  woke by themselves with the voice on, 37 of 37; turns of sessions that never had a typed
  prompt, 5 of 18. Two first counts (`night-notes/compliance.py`, `woken.py`) put the woken
  turns at 83%: they counted turns from times the voice was off, which get no reminder, and
  are superseded. Of the 808 lines the first count found, 805 were the reply's first line, as
  asked. Spoken lines in `voice.log` by source since 2026-11-16: 1812 while streaming, 53 at
  `Stop` (the stream missed it), 4 from hooks with no hub.
- **Where sessions compact**: 332K, 383K, 250K tokens (the last three automatic compactions,
  2026-12-03 to 2026-12-07, from `compactMetadata` in the transcripts).
- **The reminder's size**: 763 characters, 144 words (1030 characters in plan mode).
- **The live hub's memory** (`ps`, read-only, 00:37, started 10 minutes before, the voice on
  the graphics card): 2.26 GB resident. The README's "about 0.5 GB ... about 1.2 GB while the
  Whisper model is loaded" are figures for the processor; the graphics card's libraries take
  host memory too. Belongs to the `TODO.md` item "Graphics card or processor, in the
  documentation" (line 743).
- **Test suite**: see section 10 (601 tests, five runs of 111 to 115 s, no failure; 89% of
  the hub's lines covered).
- **Live hub log since 2026-11-16** (read-only): 3 tracebacks in three weeks, none since
  2026-12-01 (a `NameError` on 2026-11-16, fixed long ago; two connection resets from a client
  hanging up). One onnxruntime error with a "terminate called" line on 2026-11-17, as the
  voice model loaded; the hub answered a hotkey a minute later. Eight "overlay could not
  start: Input/output error: 'powershell.exe'", each just after the overlay exited and before
  a gap of an hour to a day in the log (Windows going down: the PC's crashes and shutdowns),
  so not a Sidetone fault as far as the log shows.

## 4. For the author to decide

1. **What to say when a turn ends with no line** (Found 1). Today: silence and a flash.
   Options: (a) say "<name> is done" in the session's voice; (b) say the first sentence of
   the final message when it is short and plain; (c) keep silence. My recommendation: (a) as
   a setting, on by default, because a silent stop defeats the point of the tool, and a fixed
   line cannot read out code or paths. When the session file says `shell` (a command left
   running), the line could be "<name> is waiting on background work".
2. **Speak a permission prompt at once when you are not looking at its terminal** (section 9,
   item 2). Today every prompt and question waits about 6 s for Claude Code's notification.
3. **The context arc's window** (Found 2): count against the auto-compact window (about 400K;
   Claude Code's status line now does the same) or keep 1M? I recommend 400K as the new
   default, since "full" should mean "about to compact". The window is already a setting.
4. **The Mac and Linux port branch** is 205 commits behind main and untouched for 13 days.
   The first version is meant to cover every platform; each day makes the merge harder. My
   recommendation: decide now whether the first version waits for it; if yes, merge main into
   it before any more features land.
5. **Label spoken words in the terminal**: one line, `"rewakeSummary": "Your words, by
   voice"` (or another text) beside each `listen.sh` entry in `hooks/settings-snippet.json`,
   in place of "Stop hook feedback" (seen live tonight). The field is internal to Claude Code
   and may change or vanish; a version that does not know it ignores it, as far as I can
   tell (not tried). With "Your Words in the Terminal" (`words_in_terminal`) on, the words
   themselves still follow above the reply, so the two fit together. My recommendation: take
   it, with the README's limit rewritten, since it costs one line. It changes what you see,
   so it is yours to choose.

## 5. Proposed text for TODO.md / features.md

Corrections first (each checked against the code by me or by the read-only audit in
`night-notes/features-vs-code.md`, which I spot-checked: items a, d and e below are
confirmed by hand), then new items.

**`docs/dev/features.md`, corrections** (line: what to write instead):

- a. 91-95: the Italian list is Sara, Nicola, Paola, in that order (`hub/tts.py:32`), so
  the first Italian session gets Sara, not Paola.
- b. 97-99 and 2401-2402: the Chinese four are `zf_049`, `zf_006`, `zm_056`, `zm_057`, "the
  four clearest as measured" (`hub/tts.py:33`); `settings.CHINESE_SHOWN` is gone, the window
  lists `PREFERRED_VOICE["zh"] + CHINESE_CLARITY[:MOST_VOICES]` (`hub/settings.py:675`, `:795`).
- c. 671-674: `label` is `always` or `never`, `never` by default; the automatic rule (name
  said only with several sessions and no overlay) was dropped on 2026-11-20. "A pool of 13"
  is now 7 (`hub/state.py:15`), and the order at 2356 is heart, bella, emma, michael, fenrir,
  puck, george.
- d. 1935: `base.CLEAR_CONFIRM` is 75 s, as line 986 already says, not 10 s.
- e. 1241 and 1906-1907: the extension knows a fixed table of five keys (`escape`, `clear`,
  `exit`, `confirm`, `mode`, `vscode/extension.js:82`) and types `claude` into a terminal it
  opens; the hub still cannot have any other text typed. ("It knows no other key" was true
  before 0.5.0.)
- f. 1231: `cancel_stops` is true or false (`hub/base.py:328`); the old `"sent"` counts as on,
  so "only when taking words back" no longer exists.
- g. 1171: a quick tap of the talk key does nothing by default (`talk_tap`: `none`).
- h. 361: `stt.GPU_PACKAGES` is now `gpu.WHISPER_PACKAGES` and `gpu.VOICE_PACKAGES`, loaded
  by `gpu.load` (`hub/gpu.py`).
- i. 1173: the window's label is "Talking to a Busy Session" (`hub/settings.py:121`).
- j. 2358: `settings.ENGLISH_GRADES` is `KOKORO_GRADES`.
- k. Small: 1170, the sent sign stays `max(2.5, unsend_seconds)`, 4 s by default
  (`hub/talk.py:772`); 2078, the window is 790 wide; 2079-2080, the sections are Speech and
  Colors, not Voice and Figures; 2113-2116, Clear the Chat is under Sessions with New and End
  Session; 21, the `report.sh` row also has SubagentStart and SubagentStop; 1132 and 1161,
  `Request` is in `base.py` and the talk methods in `talk.py`; 1380 `Orb.Shocked` and 2368
  `FASTER` are gone; 2313, the test count is 601.

**`docs/dev/features.md`, new** (under the first section, "How a line is spoken"):

> **A turn with no line** (measured 2026-12-07 from 14 days of transcripts, cut at Claude
> Code's own `Stop` records): 99.2% of turns after a reminded prompt are spoken (892 of 899);
> turns that wake by themselves with the voice on, 37 of 37; a session that never had a typed
> prompt never gets the reminder (5 of 18 spoken). The misses after a prompt are replies that
> wait on background work ("I'll wait for it to finish"). With no line, `Stop` only flashes
> "done" (`hub/hub.py:391`); nothing is said.

**`docs/dev/facts.md`, new** (Claude Code 2.1.337, 2026-12-07; "seen live" is from a
throwaway haiku session, "read" from Claude Code's program):

> - `Interrupt` hook event (2.1.335), seen live: Escape on a streaming reply sends the common
>   fields plus `"source": "user", "reason": "stop", "via": "terminal"`, and no `Stop`. Read
>   in the program: `reason` can also be `rewind`, `permission_denied`, `other`; `source`
>   `system`; `via` `client`. Not sent for a shutdown or a turn sent to the background.
> - `asyncRewake` cap (2.1.333, read): `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8, summed over
>   hooks; a wake from a hook that ran 2 s or more resets that hook's count, one that ran
>   60 s or more always wakes, and any tool call clears the counts. Over the cap the output
>   waits for the next turn ("started no turn: hook wake limit reached").
> - `rewakeSummary`, `rewakeMessage` (internal): a hook's own settings, the line shown in the
>   terminal in place of "Stop hook feedback" (seen live) and the prefix Claude sees (read).
>   Printed as JSON by the hook they count only for plugins from an official marketplace.
> - Session files: `name`, `nameSource` (`auto`, `user`, `derived`), `nameSince`,
>   `statusUpdatedAt`.
> - Auto-compact near 400K on 1M models (2.1.334): the author's sessions compacted at 332K,
>   383K and 250K (`compactMetadata.preTokens`, 2026-12-03 to 07).

**`TODO.md`, stale text to change**:

- Step 1, "Ending shows its progress": take out "Found on the way, not looked at: ... may go
  on showing as working". `shell` counts as at its prompt since commit 400ebf4
  (`hub/claude_sessions.py:25`).
- Step 5, "Languages as packs": take out "Today `install.sh` fetches only English; Paola and
  ... nothing fetches them." `install.sh:65` runs `sidetone languages`, which fetches.
- Step 5, the Mac paragraph: "(19 and 21 commits)" is now 205 behind and 21 ahead
  (2026-12-07), untouched since 2026-11-24.

**`TODO.md`, new items**:

- Step 2, To decide: what is said when a turn ends with no line (section 4, item 1); the
  context arc's window, 1M or the auto-compact window (item 3); whether the first version
  waits for the Mac and Linux branch, and if so merging main into it now (item 4).
- Step 4, Small extras: "A waiting prompt said at once when its terminal is not in front"
  (section 9, item 2); "Waiting on background work as a state of its own" (section 9, item 3);
  "The `Interrupt` event for Esc, rewind and a denied prompt" (section 9, item 4).
- Step 4: "`rewakeSummary` beside each `listen.sh` entry, so spoken words are not labelled
  Stop hook feedback (seen working in a lab, 2026-12-07; section 4, item 5)".
- Step 6, before the repo is public: "`install.sh` checks the Claude Code version and says
  what is needed"; "hook paths with a space" (in the hooks inbox); "a line in `hub.log` and
  `sidetone status` when the overlay cannot start, and why" (in the hub inbox); the README's
  stale lines (section 1, items 3 and 8).
- Tests: "The push runs its test files side by side, as the commit does (about 52 s instead
  of 115 s)"; "Compile `Overlay.cs` in the suite where Windows' compiler is found (0.24 s,
  measured tonight; skipped elsewhere)", "a test for each answer of `sidetone voice add` and
  `voice mix`, which no test runs" and "`test_characters.py` waits for the push as
  `test_hub.py` does: it alone makes every commit take 52 s" (section 10).

**`TODO.md`, items that depend on each other** (to keep in order when the list is cut):

- A version check comes before the `Interrupt` event (or any new hook event): a Claude Code
  that does not know an event named in settings shows a dialog at start. `install.sh` has
  no check today.
- "Never end in silence" and "Waiting on background work" are one change: the same `Stop`
  branch, and the silent turns are mostly the waiting ones.
- "A prompt spoken at once" needs the extension to report losing the keyboard, so a new
  extension version; the hub must keep today's 6 s wait for an older extension or none.
- Packaging as a plugin (step 5) moves the hooks out of the checkout into the plugin's own
  folder: `install.sh`, `uninstall.sh`, `settings-snippet.json`, the rule that `listen.sh`
  and `permission.sh` stay one function, and CLAUDE.md's "the live hooks run from this repo"
  all change with it. A plugin from an official marketplace could also print
  `rewakeSummary` itself (section 8, item 4), so spoken words would show as words.
- Making the repo public (step 6) waits on the full bug hunt, the documentation (step 7),
  the plugin, and the choice about the Mac and Linux branch; the README's stale lines
  (section 1) are part of the documentation step, not separate work.
- The phone items under "Later" all wait on "Decide the safety line first" (`TODO.md:782`).
- "Any language" (step 5) builds on "Languages as packs" (built, not tried by the author).
- Hotkeys on AltGr layouts (step 5) before any release outside the US and UK: most of Europe
  types `@`, `[`, `]` or `#` with Ctrl+Alt.

**`CLAUDE.md`**: Deps, "nothing in the project uses it yet" becomes "push-to-talk and the
voice run on it when its libraries are installed (`hub/gpu.py`)"; "Where the code is" gains
`characters.py` and `sketch.py` (figures beside the bubble, off by default), `clone.py`
(copied voices, Pocket TTS), `gpu.py`, `language.py`; the extension is 0.9.0; Testing, "4 s"
and "52 s" become about 52 s and 115 s (section 10).

## 6. Not checked

- **The real installer** was not run (the rules forbid it on this machine). The newcomer path
  in section 7 is read from `README.md`, `install.sh` and the code; the space in a path was
  proved with the same `jq` step, not a real install. `tests/test_install.py` (18 tests) runs
  both scripts in a throwaway home.
- **What an older Claude Code does with `MessageDisplay` in settings**: inferred from the
  2.1.332 changelog line about another event; no old version was run.
- **The wake cap** was read in Claude Code's program (2.1.337), not seen live. The
  `Interrupt` payload and `rewakeSummary` were seen live in a throwaway haiku session (its
  transcript is in `~/.claude/projects/-tmp-st-research-lab-fndG`, nothing else of it kept).
- The projects marked unverified in `night-notes/similar-projects-new.md` were not read on
  their own pages (`ccsend`'s README was).
- **`docs/dev/facts.md`** (1054 lines) was not checked against the code, only searched for
  versions; `features.md` was checked for names and constants only, not for behaviour.
- **`TODO.md`** was read for its open items (lines 1 to 900) and searched; the "Done" half
  (lines 900 to 2556) was not read.
- **The overlay** was compiled once (0.24 s, one warning) but not run; no picture was taken.
- **Coverage** counts only code run inside the test process: the hub processes that tests
  start, the hook scripts and the extension under Node are not counted (section 10).
- The speak-line count covers sessions that had the hooks and the voice on; turns while
  `~/.claude/voice-off` existed get no reminder and are not counted. Sessions are the
  author's, mostly Opus, so the numbers may differ for other models.

## 7. Evaluation

**What works.** The core loop is reliable and quick. 99.2% of prompted turns are spoken;
97% of lines are said while the reply streams; since the speech moved to the graphics card
(2026-12-01) a line is heard a median 0.37 s after it is written (p90 0.40 s), and push-to-talk
is text in a median 0.25 s (p90 0.70 s; `voice.log`, `hub.log`). Push-to-talk is the author's
main way in: 1751 recordings in three weeks, 1541 sent at once, 220 held for a busy session,
57 read after a step, 21 answering a question, and only 7 taken back, so the wrong session
rarely gets the words. The hub logged 3 tracebacks in three weeks, none since 2026-12-01. The
601 tests pass and drive the real hook scripts and real hub processes.

**Where the design is weakest**, most important first:

1. **Silence is the failure mode nobody hears.** Everything rests on Claude writing its own
   line. It does, 99.2% of the time, and the reminder carries over to the turns that wake by
   themselves; but a reply that waits on background work goes without, a session that never
   had a typed prompt never hears of the line at all, and the hub has no fallback (Found 1).
   A fallback line closes it; an instruction that reaches every session would lower it. Two
   ways to try, not measured: the same text from a `SessionStart` hook (once per session and
   after each compaction, so also
   about 180 fewer tokens per prompt), or an output style. Output styles are exclusive, and
   the author already runs one (Holdup), so a Sidetone style would push out the user's own:
   the `SessionStart` way is the one that fits, and `TODO.md:440` already plans it for
   background sessions (`claude --bg`), which never get the reminder at all.
2. **It leans on Claude Code's insides, which change every few days.** 2.1.327 was measured
   on 2026-11-17 and 2.1.337 arrived on 2026-12-04: ten versions in 17 days. The hub reads
   the undocumented `~/.claude/sessions/*.json` (its `status` values already changed once:
   `shell`), counts context from transcripts, parses the text
   `/usage` prints, and uses `MessageDisplay` and `asyncRewake`. Nothing checks the version:
   not `install.sh`, not the hub. An update that renames a field shows up as a wrong light,
   not an error. The `TODO.md` idea of a weekly task that reads the release notes (line 859)
   is the cheap guard; tonight's notes (section 8) are a first pass of it.
3. **The overlay is one 6196-line file in C# 5, Windows only, tested by pictures.** All the
   logic is in the hub, where it is tested, which is the right split; but every look and key
   lives in a file that cannot be unit-tested, is compiled at run time, and must be rewritten
   for each other platform. The Mac and Linux port (branch `mac-overlay`) is 205 commits
   behind main and untouched since 2026-11-24.
4. **Breadth has outgrown the newcomer's path.** The parts by size (lines of code):

   | Part | Lines | What it does |
   |---|---:|---|
   | Hooks (`hooks/*.sh`) | 370 | everything on Claude Code's side |
   | Hub core (`hub.py`, `state.py`, `server.py`, `base.py`) | 3025 | sessions, queue, settings |
   | Talking (`talk.py`, `stt.py`) | 1929 | push-to-talk, follow-ups, side questions, stop, clear |
   | Permissions (`permissions.py`) | 424 | prompts and questions by key or voice |
   | Speech (`tts.py`, `packs.py`, `clone.py`, `language.py`, `gpu.py`, `sounds.py`, `sndfile.py`) | 1576 | voices, languages, cloning |
   | Overlay drawing (`Overlay.cs` less its settings window, `overlay.py`) | 5146 | bar, island, bubble, keys |
   | Settings window (`settings.py` + `SettingsWindow` in `Overlay.cs`) | 2948 | the largest single feature |
   | Characters (`characters.py`, `sketch.py`) | 2384 | pixel-art figures, **off by default** |
   | Usage and context (`usage.py`) | 499 | plan usage, context arc |
   | Terminal tint and VS Code (`terminal.py`, `vscode/extension.js`) | 445 | which terminal is which |

   The characters are the clearest case: off for every new install, yet as large as talking
   and permissions together, 46 commits, and 50.6 s of the 114 s the tests take (59 tests,
   drawing every frame). The documentation that steers the work is as large as the code it
   steers: `TODO.md` 2556 lines (about 900 of them open items), `features.md` 2517,
   `facts.md` 1054. `TODO.md` reads as a diary; the questions waiting on the author are
   spread through it instead of in one place.
5. **Six seconds before a prompt is spoken**, by design, so as not to talk over someone
   answering in the terminal (`docs/dev/features.md:1132`). Yet 67 of the author's 87
   prompts were answered by hotkey or voice, 17 in the terminal. The extension already knows which
   terminal is in front and whether VS Code has the keyboard; the wait could apply only when
   you are looking at that terminal (section 9, item 2).

**What breaks first for a newcomer**, reading the README and running `install.sh` (read, not
run; the real installer was not run):

1. Not on Windows 11 with WSL2: no overlay and no keys, so push-to-talk, hotkey answers and
   the settings window are gone, and nothing says why (Found 5). The README's status line
   says it, once, near the top.
2. An older Claude Code: the README asks for "a recent Claude Code (built on 2.1.325)", and
   nothing checks it. Claude Code's own changelog says a settings file naming an event an
   older version does not know "opens a dialog at start" (2.1.332, about another event); the
   same likely holds for `MessageDisplay` on a version before it. Not tried.
3. A checkout path with a space: every hook fails (Found 4, proved with the same `jq`).
4. The README says things that are no longer so (Found 3 and 8): a spoken name that is never
   said, 128 tests, cloning impossible.
5. Downloads: about 350 MB for the voice and 460 MB for Whisper, asked for up front; 4.5 GB
   more if they accept the graphics card. Said clearly, so not a break.
6. On a keyboard with AltGr (most of Europe), Ctrl+Alt keys and AltGr characters collide; a
   fix is built but has only met injected keys (`TODO.md:498`).

**Most likely to fail in daily use**: a silent turn (Found 1); a light that says "done" while
work goes on in the background (the same replies); after a Claude Code update, a state read
wrong from the session files (point 2 above). Not a likely failure, checked and fine: the new
cap on `asyncRewake` wakes (section 8).

## 8. Outward

Notes with every changelog line quoted: `night-notes/claude-code-changes.md`; new projects:
`night-notes/similar-projects-new.md`. Claude Code here is 2.1.337; `facts.md` last measured
2.1.335 (2026-12-03), the README names 2.1.325. Items marked "read in the program" were checked
by me in the installed 2.1.337 itself, not only in the changelog.

**Claude Code, what matters to the hooks**, most important first:

1. **New `Interrupt` hook event** (2.1.335: "fires when a turn is interrupted and says whether
   a person, another session or the system stopped it"). Not in the hooks reference yet.
   **Seen live tonight** (`night-notes/lab-interrupt-rewake.md`): Escape on a streaming reply
   sent `{"hook_event_name": "Interrupt", "source": "user", "reason": "stop", "via":
   "terminal"}` with the common fields, and no `Stop`. Read in the program, the other values:
   `reason` `rewind`, `permission_denied`, `other`; `source` `system`; `via` `client`. Today
   the hub learns of an Esc from `PostToolUse` with `is_interrupt`, or from the session file a
   few seconds later (`hub/hub.py:584`, quiet over
   3 s). Caution: Claude Code versions that do not know an event named in settings show a
   dialog at start, so using it means a minimum version.
2. **A cap on `asyncRewake` wakes** (2.1.333: "wakes now stop after 8 in a row"). Read in the
   program: only a wake within 2 s of the hook's start counts (a hook that ran 2 s or more
   resets its count; one that ran a minute always wakes), and any tool call clears the count.
   `listen.sh` waits for your voice, so its wakes almost never count; at most, eight queued
   follow-ups each answered with no tool call. No risk in practice.
3. **Auto-compact near 400K on 1M models** (2.1.334) and the status line's
   `used_percentage` now counted against that window (2.1.336). Hence Found 2.
4. **`rewakeSummary`** (marked internal in the program, not documented): a hook setting that
   replaces "Stop hook feedback", the label your spoken words get in the terminal (a limit
   the README lists). **Seen live tonight**: with `"rewakeSummary": "Your words, by voice"`
   beside `"asyncRewake": true`, the terminal showed "● Your words, by voice" where it would
   say "Stop hook feedback". Fixed text only: printed as JSON by the hook it counts only for
   plugins from an official marketplace, so the words themselves cannot be shown this way.
   Internal, so it may change; one line in `hooks/settings-snippet.json` (section 4, item 5).
5. **Session files** now carry `name`, `nameSource` (`auto`, `user`, `derived`), `nameSince`
   and `statusUpdatedAt`; `facts.md` does not record them. The hub already reads `name`.
6. Fixes that touch Sidetone's paths: a session that stopped answering prompts with no error
   (a regression in 2.1.335, the version last measured; fixed 2.1.336); a finished tool call
   run again when its permission answer was repeated in a transcript over 5 MB (2.1.336); a
   background session running a cancelled turn again after a restart (2.1.336, 2.1.337: such a
   turn would have been spoken twice).
7. Not useful here: `http` hooks still only POST to a URL, no Unix socket, so they do not fit
   a hub that listens only on a socket. `terminalSequence` output allows only titles and
   notifications (OSC 0/1/2/9/99/777), not colors, so the tint stays as it is.
8. **Claude Code still does not speak.** `/voice` is dictation only (hold to talk, tap mode,
   VS Code Ctrl+D). Requests for spoken output are open issues (#37369, #45863, #50720).

**Others since `similar-projects.md`** (read on their own pages by the research agent; star
counts as seen tonight):

- **OpenAI Codex now talks back**, in the ChatGPT desktop app and Codex on iOS: start tasks,
  check them, follow up and switch between them by voice, one voice chat at a time, through a
  cloud model. Inside its own app, not next to your terminals.
- **aq, "attention queue"** (nodo-labs-uk/attention-queue, 15 stars, Show HN): the same story,
  "your brain is serial, your agents are not": everything that needs you from Claude Code,
  Codex and Antigravity in one queue, answered with one key. Silent, Linux and tmux only.
- **Readback** (badedokun/readback, 2 stars, 2026-11-24): a plugin that speaks a 1 to 2
  sentence summary at the end of each turn (by rules, or a Haiku call) and approves or denies
  prompts by voice; never a destructive command by voice. Not while streaming; one voice.
- **10-voice** (suraud/claude-code-voice-skill, a Japanese skill for Apple-silicon Macs):
  push-to-talk, several projects taking turns, a tab picks who you talk to. The closest in
  features; speaks through a tool Claude calls, so after the reply.
- **CVA** (dakshgarg114/claude-code-voice-agent, Mac): talk over it to stop it, permission
  popups by voice; sessions must be started inside the app.
- **ccsend** (tcsenpai/ccsend, 5 stars, 2026-11-20, README read tonight): writes one line to
  the local socket every session runs, the cross-session inbox under Claude Code's own
  `SendMessage`, so the text lands as another session's message at the next turn boundary.
  Not a way in for spoken words: Claude is told such a message is a peer's and "never user
  approval" (this very session receives its helpers' reports that way, marked as not from
  the user), where `listen.sh` says "The user said this by voice". Unofficial and
  undocumented besides.

**What is still Sidetone's own**: speaking while the reply streams, from a line Claude writes,
with no extra model call: nothing found does that. Several sessions in turn with your voice to
a chosen one now exists elsewhere, but inside other apps or on the Mac. Answering prompts
from outside the terminal is now common; a Windows overlay with hotkey answers and a voice
per session is not.

## 9. What would cut attention latency next

Ranked by how much waiting it removes, times how often. Sizes are rough.

**From the session to you**

1. **Never end in silence** (Found 1; section 4, item 1). A stop with no line says something:
   "<name> is done", or "<name> is waiting on background work" when the session file says
   `shell`. Removes the worst wait there is, the one that never ends: 7 silent stops in 14 days
   of the author's prompted turns, and every stop of a session that never had a prompt.
   Small: the `Stop` branch in `hub/hub.py` and one setting.
2. **Speak a prompt at once when you are not looking at its terminal** (section 4, item 2).
   Every permission prompt and question waits about 6 s today. The extension reports the
   terminal in front and when VS Code gains the keyboard (`vscode/extension.js:217`); it would
   also need to report losing it. Keep the wait only when that session's terminal is in front
   in a focused VS Code. Of the 87 prompts and questions in the author's `hub.log`, 47 were
   answered by hotkey and 20 by voice, only 17 in the terminal: the wait protects one answer
   in five and delays the rest. About half a minute on a busy day for the author (1 to 11 a
   day), far more for anyone not in auto mode. Small to medium (extension and hub).
3. **"Waiting on background work" as a state of its own**, not "done". The silent replies of
   Found 1 are exactly these turns, and a "done" light invites a switch that finds nothing to
   do. Small: the session file's `shell` status and open tasks are already read.
4. **The `Interrupt` event** (section 8, item 1): the light leaves "working" the moment you
   press Esc or deny a prompt, instead of about 3 s later, and the hub knows who stopped it.
   Small, but needs a version check first (see section 7, point 2), which is worth having
   anyway.
5. **Roll call** (`TODO.md:447`, from Happy): one key says one line for every session ("hub
   needs you, docs is working, tests finished four minutes ago"). Today the eyes-free way to
   learn where everything stands is to look at the overlay. Small: the hub has every state
   and note already.
6. **A phone notification when you are away** (`TODO.md` "Later"): the voice cannot reach an
   empty room. Medium to large; after the release.

**From you to the session**

7. **One path for spoken words into a session** (research first): today each session keeps a
   bash listener on the hub and is woken by `asyncRewake`, the words show in the terminal as
   "Stop hook feedback", and words for a busy session wait for its next tool step (a test
   run of minutes holds them that long; `stop.sh` is not on `PostToolUseFailure`, so a step
   that fails passes them on to the one after, not checked whether a non-zero Bash exit
   counts as a failure). `ccsend` is not that way: it delivers as another session's message,
   which Claude does not take as yours (section 8). `rewakeSummary` labels the words today
   (section 8, item 4, seen live).
8. Not worth doing now, measured: the wrong session getting your words (7 taken back of
   1541), push-to-talk speed (0.25 s), the voice's start (0.37 s), the reload of the speech
   model after 10 idle minutes (about 0.5 s more on the first press).

## 10. Test-suite health

**The point**: the suite is sound and steady (601 tests, five runs, no failure, no flaky test;
89% of the hub's lines run inside the tests), but it has doubled in time, and half of that is
the pixel-art characters, which are off by default. The largest file of all, the overlay, is
never even compiled by it.

- **Runs** (`~/.local/share/kokoro/venv/bin/python -I -m unittest discover -s tests`, each
  under the hooks' own lock, logs in `night-notes/tests/`): all five passed, 114.6, 115.2,
  113.8, 113.3 and 111.6 s, load 0.5 to 1.7 on 24 threads. A run under coverage also
  passed (177.6 s). A crowded run, four copies at once (in a 4 GB memory scope), passed all
  four in 112 s each, as fast as one alone.
- **What the crowded run shows**: the suite's two minutes are waiting (real hub processes,
  timers), not computing. Two things follow, neither built:
  - The push runs every file one after another (`.githooks/check.sh:37-41`), while the
    commit already runs them side by side. Run the same way, the push would take about as
    long as its slowest file, about 52 s instead of 115 s. With the commit change below, a
    commit would take a few seconds and a push about 52 s.
  - The lock that lets one check run at a time across all sessions says "some tests wait on
    real processes and fail on a crowded machine" (`.githooks/check.sh:19`, written
    2026-11-25). Four suites at once did not fail tonight. One sample on a quiet machine is
    not enough to drop the lock; it is worth trying again before the next night of several
    sessions, as tonight four pushes queued behind it for up to six minutes. (Since then the
    lock has a reason again: a new hooks test fails when two suites overlap, section 11.)
- **Flaky**: none seen in five runs, nor in the four crowded ones. The same test never took
  more than 0.65 s longer in one run than in another
  (`Companions.test_one_whose_request_failed_goes_without_a_cheer`, 1.84 to 2.49 s).
- **Slowest**: by file, `test_characters` 50.6 s (59 tests), `test_hub` 47.4 s (278), all
  the others 14 s together. By test: the three `test_every_row_repeats_without_a_jump` (4.4 to
  4.6 s each), `test_feet_stay_on_the_ground` (2.4 to 3.9 s), `Companions.test_events_in_any_
  order...` (3.9 to 4.2 s), the editor-extension tests in `test_hub.HubProcess` (2.2 to 3.2 s).
- **The commit hook is no longer quick.** CLAUDE.md says the commit runs the quick tests in
  4 s and the push all of them in 52 s. The quick run starts each file but `test_hub` at once,
  so it takes as long as its slowest file: `test_characters.py` alone took 51.7 s tonight. So
  every commit of code waits about 52 s, and every push about 115 s, one at a time across all
  sessions (tonight four pushes queued behind each other, the longest waiting over 6 minutes).
  The cheap mend is the one already made for `test_hub.py`: let `test_characters.py` wait for
  the push (`.githooks/check.sh`, the `continue` for `test_hub.py`), which takes the commit
  back to a few seconds. Drawing every frame of every figure is also the obvious target if
  the push must get faster (a sample of frames, not all).
- **No tests at all**:
  - `overlay/Overlay.cs`, 6196 lines: tests read it as text (setting names, colors) but
    never compile it. A C# error passes every test. Compiling it with Windows' `csc.exe`, the
    same way `hub/overlay.py:build` does, took 0.24 s tonight (one warning, CS0618 at line
    653); a test could do it where the compiler is found (in the overlay inbox).
  - The overlay's behaviour (keys, hover, the panel) is tested by pictures
    (`tests/overlay_check.py`) and by hand, not by the suite.
  - The VS Code extension is run under Node with a stand-in for VS Code in 7 tests (skipped
    where there is no `node`), so its key table and requests are covered; how real VS Code
    reacts (`sendText` timing, hidden windows) is not.
- **Coverage** (coverage 7.18 installed outside the shared venv, `--source=hub`; table in
  `night-notes/tests/coverage.txt`): 89% of the hub's 8075 statements run inside the test
  process. The lowest numbers mislead: `server.py` (60%), `hub.py`'s `main` and `overlay.py`
  (53%) run in the real hub processes `test_hub.HubProcess` starts, which coverage does not
  follow. Left once those are set aside:
  - **`sidetone voice add` and `voice mix`** (`Hub.add_voice`, `hub/hub.py:864`): no test
    at all, in the test process or through a hub; 28 of its 29 lines never ran. It reads a
    file the user names (`np.load` with `allow_pickle=False`, so not unsafe) and has six
    error answers, none tried. The one real gap I would close: a test per answer, no model
    needed (the `NullEngine` lacks `save_custom`, so it needs a stand-in engine).
  - Expected, as they need hardware or the network: the real recorder (`stt.Recorder.stop`,
    `tts` `_listen`, the tests use `FakeRecorder`), the graphics card (`gpu.py`, 63%),
    loading the real voice model (`tts` `load`, `reload_piper`), and the downloads
    (`packs.install_piper`, the settings window's Pocket TTS install and Hugging Face login).

## 11. Merge rehearsal (05:20 to 05:50)

**The point**: the six branches merge onto main without one code conflict, and three full
runs of the merged code fail only two tests, the same two each time, which fail on main too
under the night's isolation settings. No failure shows up only when two branches meet. The one conflict is the report itself: every branch adds `NIGHT-REPORT.md` at the root.
The 29 tests the four code branches added are steady when run alone (20 runs, all pass), but
one of the hooks' errors when two copies of the suite run at once (1 in 20 copies), as every
copy uses the same socket name in `/dev/shm`.

- **How**: a scratch worktree of main (`2399376`), merged with `git merge --no-ff` in the
  order asked: hooks `49f7559`, hub `44db6cb`, voice `552411f`, overlay `639b818`, design
  `3304aa6`, research `ff0a95c`. Since then voice (`486d78b`) and overlay (`76df39d`) added
  only report text, so the merged code is still theirs. Nothing pushed, no branch made or
  moved; the worktree is removed.
- **Conflicts**: only `NIGHT-REPORT.md`, an add/add conflict at the hub, overlay and research
  merges. Two more hide: voice's and design's reports merge without a word whenever the root
  has none at that moment, and the next branch's report then conflicts with theirs. How I
  would solve it (the owners decide): before merging, move each branch's report to a file of
  its own (for example `docs/dev/night/2026-12-07/<name>.md`, or out of the repo); then the
  six merge with no conflict at all, and in any order, as no code file is changed by two
  branches (31 files across the four code branches, each in one only). Research and design
  also add `night-notes/` (no clash, different files): worth deciding whether those notes
  belong in main at all.
- **Full suite on the merged tree**, three runs one after another, each isolated as
  RULES.md says (own `CS_RUN`, `CS_STATE`, `XDG_CONFIG_HOME`, `SIDETONE_OVERLAY=off`,
  `SIDETONE_TTS=null`, `SIDETONE_TERMINAL=off`), under the hooks' lock, in a 4 GB memory
  scope: 630 tests (601 on main plus the 29 new), 117.7, 117.6 and 115.9 s, load 5.9, 5.7
  and 1.3 at the start (other sessions' hooks were running). Each run: 628 passed, the same
  two failed, in `tests/test_settings.py` (`Chosen`, lines 327 and 377).
- **Those two are not the merge**: they fail on main alone too, and only because of
  `SIDETONE_TERMINAL=off`, which `Config.load` honours (`hub/base.py:545`) and the tests'
  `patch.dict` leaves in place. Without it they pass on the merged tree. The push hook runs
  without the variable, so it never sees them; anyone who runs the suite the isolated way
  CLAUDE.md and RULES.md describe sees two red tests. Sent to the overlay inbox (it owns the
  file) with a one-line mend.
- **Where the branches meet, read by hand** (the suite passing does not prove these fit):
  - Words for a session whose background agent works on after its turn: hooks and hub each
    fixed half. The hooks no longer let an agent's step take the words (`hooks/stop.sh`, the
    `agent_id` check); the hub hands them over at once when only an agent is working
    (`Talk._in_turn`, `Session.resting`). Together: during the session's own turn, words wait
    for the session's own next step, not its agent's; after its turn, they wake it at once.
    Neither half undoes the other.
  - Two recordings close together: voice made the transcriber take one recording at a time
    (`hub/stt.py`, `_busy`), the hub reads the language and marks right after the words
    (`hub/talk.py:149`). They fit. Left: `leaned` and `parts` are still read from the shared
    transcriber afterwards (`hub/talk.py:155-157`), but only for a line in `hub.log`.
  - The hub's new `_feeding` lock and the overlay's `build(folder=...)` do not touch.
- **For the morning merge**: the live hooks run from the main checkout, so they change the
  moment main does, while the old hub keeps running. No hook changed what it sends the hub or
  expects back (read: `display.sh`, `speak.sh`, `stop.sh`, `voice-reminder.sh`, `lib.sh`), so
  new hooks with the old hub are safe. The hub fixes (`hub.py`, `permissions.py`, `state.py`,
  `talk.py`, `stt.py`, `tts.py`) need `sidetone hub restart`, and `Overlay.cs` changed, so
  `sidetone overlay restart`; look first with `pgrep -x parec -a`.
- **Each merge commit runs the commit hook** (the quick tests, behind the shared lock): about
  a minute per merge tonight, longer while other sessions push. `night/hub` never went
  through the push hook (its push was refused), so these three runs are the first full runs of
  its tip I know of outside its own session.
- **The 29 new tests** (hooks 11, hub 8, voice 7, overlay 3), on the merged tree, isolated
  as above (counts in `night-notes/merge/flaky.txt`, the failing log beside it):
  - 20 runs one at a time: all pass, 3.9 s each. No test's time varies by more than 0.04 s
    between runs; the slowest is the editor extension's two terminals (1.5 s).
  - 5 rounds of 4 copies at once: 19 pass, 1 error,
    `test_hooks.SomeoneElsesRunFolder.test_a_socket_there_cannot_answer_a_permission_prompt`
    (`tests/test_hooks.py:62`, "Address already in use"). That class's two tests use fixed
    names, `/dev/shm/hub.sock` and `/dev/shm/steer`, shared by every copy: a check that the
    name is free, then the bind, leave room for another copy in between. The same two
    skipped ("is in use") in 12 of the 20 crowded copies, so when suites overlap they also
    quietly test less. The hooks' lock keeps two hook runs apart, not a run by hand beside a
    hook run (tonight several sessions ran tests by hand). Not a product bug; sent to the
    hooks inbox with a one-line mend (skip on a failed bind, as on a name in use). Weaker,
    not seen: a run killed mid-test leaves the socket behind, and both tests then skip on
    every later run.
- **Not checked in the rehearsal**: a real Claude session on the merged hooks (the suite runs
  the real hook scripts against a real hub, but not Claude Code itself), the overlay's look
  (its source compiles in the suite; no pictures taken), and the hub branch's own report text
  against its code. The scratch worktree is removed; the merge exists nowhere now.
- **Again at 07:19, on the newest commits** (hooks ebf855d, hub 8f78e45, voice 6b3f0d3,
  overlay d9952f9, design 3304aa6, research 6d2115f): no conflict once each report is set
  aside; two full runs, 658 tests, all pass (123.8 and 122.7 s). The two `test_settings`
  failures are gone (overlay b4a47e1), and the hooks test that collided is mended (hooks
  609a73a). The morning merge sheet is `night-notes/morning.md`.
- **This section's own push**: the push hook failed one test the first time (`FAILED
  (failures=1)`) and passed the whole suite on the second try a few minutes later. Which test
  failed is lost: I kept only the last three lines of the hook's output, and the hook deletes
  its logs. The commit changes no code (the report and test logs), so it was one of the tests
  that fail with other sessions' tests running; others were running at that moment.
