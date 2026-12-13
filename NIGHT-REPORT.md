# Night report: hooks (branch `swarm/hooks`), 2026-12-13

Owner of: `hooks/*` (not `kokoro-say.py`), `bin/sidetone`, `install.sh`, `uninstall.sh`,
`vscode/`, `.githooks/`; tests `test_hooks.py`, `test_install.py`, `test_vscode_extension.py`.

**In one breath.** The hooks Claude Code waits for now take about half as long: `stop.sh`, on
every tool call, from 2.9 ms to 1.2 ms; `display.sh`, on every streamed batch, from 2.3 ms to
1.1 ms. Most of the time went to starting two small programs, `env` and `cat`, which on this
Ubuntu are the slow Rust versions (1.2 to 1.4 ms each). **To get it, run `./install.sh
--hooks-only` once after the merge**: the hook lines in `settings.json` change. The three
step-2 mends are built: `install.sh` asks all its questions before it downloads anything,
`sidetone status` works without `column`, and two errors now say what is wrong in a plain
sentence. In a lab session I found one case where spoken words wait: a session open in two
terminals, after one of them closes. That is the hub's code; it is in section 5 for you.

Later, from the inbox: **a commit or a push now leaves nothing in `/tmp`** (it was 355 folders,
30 MB, a quick run; `/tmp` is memory here and had 3.4 GB of them by 02:17). One of my tests
fetched the 338 MB voice into `/tmp` twice; it cannot now. The hub's commits are cross-read:
nothing broken found.

Status: done at 03:00 (usage 51% at 02:19). Every commit is pushed through the full tests.
Nothing half done.

## Morning (after the 06:00 reset)

**The job given, "Voice Instruction at Start": built nothing, because its reason is gone.** On
Claude Code 2.1.346 a background session (`claude --bg`) does get the reminder: the
`UserPromptSubmit` hook's output reached it for its first task and again for a prompt typed after
`claude attach` (`docs/dev/facts.md` says it did not, measured on 2.1.333). `SessionStart`'s
reaches it too, and both reach `claude -p`. So a session started with its task already has the
voice instruction on every prompt; a second one from `SessionStart` would only say it twice.

**Found instead, and fixed: with the hub running, `claude -p` never returned.** It printed
nothing and was still running when killed at 45, 60 and 120 s. `claude -p` waits for its hooks,
and the listener waits on the hub for up to 24 hours. Now the listener leaves at once in print
mode: `claude -p` answers in 2.0 to 2.5 s (B13). Still open, for you: its output now starts with
the spoken line ("🔊 The answer is 5...") above the answer, which a script reading it gets too
(section 5, M1).

Then, from the orchestrator's hunt list: **`sidetone` with no hub running gave wrong answers**:
`settings list` printed nothing and succeeded, and `allow`, `answer`, `follow-up`, `sound` and
`overlay layout` gave a wrong reason. Fixed (B14). Where `permission.sh` and `listen.sh` meet on
one session, and a listener whose session ends while the hub is down: checked in a lab, nothing
wrong. A session renamed mid-turn and two sessions in one folder touch only the hub's code (the
hooks know sessions by id, never by name): not hunted here.

Status at 06:50: done (usage 25%). Every commit pushed through the full tests. Cleaned up: my lab
hub stopped, my `/tmp` folders deleted, the background lab session stopped and removed with its
job folder. Left: the lab transcripts under `~/.claude/projects/-tmp-swhk-bg-ukFL-*`, and the two
lab folders' trust lines in `~/.claude.json` (not edited: other sessions write that file).

## 1. Found

Ranked by how much it would hurt a user.

| # | What goes wrong | Where | Fixed |
|---|---|---|---|
| 1 | `install.sh` set up Python and fetched the voice (350 MB) before asking which languages you speak, and fetched the speech model before asking about the graphics card. Someone who walks away comes back to a question, with the rest not begun. A wrong `--languages` code stopped the install only after the downloads. | `install.sh:45-123` (before) | B4 |
| 2 | `sidetone status`, `voices` and `terminal` need `column` (in `bsdextrautils`, not checked by `install.sh`): without it the session list is empty, with "column: command not found". | `bin/sidetone:91,107,293` (before) | B5 |
| 3 | A session open in two terminals (`claude --resume` of one still open): when one of them exits, the other gets no spoken words until someone types into it. The hub says "queued", then "waiting for the session to stop" while the session sits at its prompt. Measured in a lab (section 3). Nothing is lost, only late. | `hub/talk.py:1446-1460` (`listen` releases the other terminal's listener), `hub/hub.py:291-298` | no: the hub's code, in `inbox/hub.md`; the hub session declined it for tonight; section 5 |
| 4 | **Every hook spends 1.2 ms starting `env`.** The scripts start with `#!/usr/bin/env bash`; on Ubuntu 26.04 `env` is the Rust rewrite (uutils), 1.2 ms to start against 0.35 ms for `true`. It was half of `stop.sh`, which runs before and after every tool call. | `hooks/*.sh:1` | B1 |
| 5 | `cat` is uutils too (1.4 ms): `speak.sh`, `notify.sh`, `report.sh` read their input with it. | `hooks/speak.sh:4`, `notify.sh:4`, `report.sh:4` | B2 |
| 6 | Every hook forked a subshell to find its own folder (0.33 ms). | `hooks/lib.sh:3` | B3 |
| 7 | `sidetone hub start` (and `say`, `demo`) in a run folder another user made said only "mkdir: Not a directory". A read-only `settings.json` made `install.sh`, `uninstall.sh` and `mode-events` say "settings-lib.sh: line 16: .../settings.json.tmp: Permission denied", about a file the person never made; a read-only folder, a bare `cp` line. | `hooks/lib.sh:31`, `hooks/settings-lib.sh:8,16` (before) | B6 |
| 9 | **Mine, found by the hub session's review:** `read_input` (B2) stopped at 16 MB where `$(cat)` had no limit, so a step whose result is larger (a big file read) reached the hub cut and was lost. | `hooks/lib.sh:25` | B11 |
| 10 | **Mine, found by the hub session's review:** `sidetone status` without `column` (B5) dropped an empty cell in the middle of a row: a muted session with no voice name showed "muted" under the voice. | `bin/sidetone:79,83` | B12 |
| 8 | A resumed session (`claude --resume`, `claude -c`) shows every earlier spoken line as a raw `<speak title="...">...</speak>` tag in its history: Claude Code replays the history without running the MessageDisplay hook. Seen on 2.1.346. No hook runs then, so the hooks cannot change it. | Claude Code | no: cannot be, from a hook; text for `facts.md` in section 6 |
| 11 | **Morning.** With the hub running, `claude -p` never returned: no answer, still running when killed at 45, 60 and 120 s. `claude -p` waits for its hooks before it answers and before it exits, and `listen.sh` (on `SessionStart`, `UserPromptSubmit` and `Stop`) waits on the hub for up to 24 hours. Without a hub it waited the listener's 10 s for one, but the session's own `report.sh --start` starts one. Anyone who scripts `claude -p` (a commit message, a summary) with Sidetone installed. Reproduce: `claude -p "What is 2+3?"` with the hooks on and the hub up. From before tonight. | `hooks/listen.sh:13` | B13 |
| 12 | **Morning.** `claude -p` output carries the spoken line: `claude -p "What is 2+3?"` prints "🔊 The answer is 5. Nothing else is needed from you.", a blank line, then "5". A script that reads the answer gets the line too. The hub's own `claude -p` calls turn hooks off for this (`hub/usage.py:49`). Unseen until B13, because the call never ended. | `hooks/voice-reminder.sh`, `hooks/display.sh` | no: whether a print-mode call is a Sidetone session at all is yours to decide (section 5, M1) |
| 13 | **Morning.** `sidetone` with no hub running: `settings list` printed nothing and exited 0; `allow`/`deny` said "no permission prompt is waiting", `answer` "no question is waiting", `follow-up` "no such session", `sound` "no such sound", `overlay layout bar` "layouts: bar, island". The hub's empty answer went straight into `jq`, whose success hid the failure. Someone whose hub has stopped retypes a session's name, or thinks a prompt was answered. | `bin/sidetone:175,183,206,217,254,280` | B14 |

**Cross-review of the hub's commits** (`85899a1..swarm/hub`, read only; also in
`inbox/hub.md`): nothing broken found. Each fix's hub change was taken back on a copy and its
new tests run: all of them fail without the fix and pass with it (06da917, fc02515, cae4115,
7d37b24, c48b2e4, 9237f9f, c8dd0c1). The speed change 53ddff6's test passes both ways, as it
should. Where they meet the hooks: the new reads (`agent_id` on steps, requests and
`SubagentStop`) come from Claude Code's payloads, which `report.sh` and `permission.sh` forward
unchanged; no event, path or socket changed. One worry cleared: fc02515 resets its new
`turn_ended` only on a prompt, which a turn woken by spoken words also sends (measured,
`facts.md:876`).

The hub session's review of my commits (in `inbox/hooks.md`, 02:29) found 9 and 10, now
fixed. Its other two points: `settings_write` says "may not be written" also when the JSON it
was handed is broken, but only after a filter before it failed with its own error shown above,
and the file is left alone: left as it is. And one of my install tests does not prove
`ltrimstr("bash ")` by itself; three other tests do: no change.

Found in my own changes on a second look, and fixed the same night (B7, B8): the language
check could refuse every answer on a system whose `python3` is too old to read `stt.py`; the
table without `column` counted a Chinese character as one column (`column` counts two), so
`column` is used again wherever it is; and a hub started by `sidetone` showed `bin/..` in its path.

## 2. Built

| | Commit | Proof |
|---|---|---|
| B1 | 238da2d "Hooks 1.3 ms faster each: bash in front of every command, not env" | numbers in section 3; `test_install.py`: every command of the snippet starts with `bash`; new `test_hooks_of_an_install_from_before_bash_was_written_in_front_are_replaced`; without the `install.sh` half three install tests fail (checked) |
| B2 | 918eedb "speak.sh, notify.sh, report.sh 1.8 ms faster: their input read without cat" | numbers in section 3 |
| B3 | 7cbe329 "Every hook 0.35 ms faster: lib.sh finds its folder without a subshell" | numbers in section 3; five forms of the path checked by hand; a hub started from a hook and from `sidetone` in a fresh run folder |
| B4 | f9c9e0e "install.sh asks every question first, then downloads" | `test_every_question_comes_before_the_first_download`, `test_a_wrong_language_code_stops_the_install_before_anything_is_fetched`: both fail on the old script, pass on the new |
| B5 | 8996aef "sidetone status lines up its sessions without column" | `TheCommand.test_status_lines_up_its_sessions_without_column` (fails before); `status`, `voices`, `terminal` print the same before and after on a silent hub |
| B6 | 93f1475 "Plain sentences for a run folder that is not yours and a settings.json that cannot be written" | `SomeoneElsesRunFolder.test_the_command_says_in_a_sentence_why_no_hub_starts`, `test_a_settings_file_that_may_not_be_written_is_named_in_a_plain_sentence` (both fail before) |
| B7 | 65e4657 "Two corrections to tonight's install.sh and status changes" | the status test now runs with a PATH that has no `column` at all, and fails on the old command; an old `python3` (a stand-in that fails as one does) no longer blocks the question |
| B8 | 3714291 "sidetone: its own folder without bin/.. in it, and one dirname fewer" | the hub's command line, started through a link as `~/.local/bin/sidetone` is |
| B10 | af8c834 "A commit or push leaves nothing in /tmp: the tests' folders go in the hook's own" | one quick run, as `pre-commit` makes it: left behind, before 355 folders, 30 MB; after nothing (section 3). Every test passes with a longer path than a real run has (sockets stay under 108 characters). Takes effect once on `main`: git runs the hooks of the main checkout |
| B11 | ebd81dd "A hook's input over 16 MB was cut: read_input reads it whole" | `ALargePayload.test_a_payload_over_16_mb_is_read_whole` (17 MB: fails before, read whole after). A small payload: the same 3.5 MB and 0.00 s with either count; 20 MB in 0.21 s. `display.sh:14` keeps 16 MB: a streamed batch is never that large, so there is nothing to prove |
| B12 | 3b50cab "sidetone status without column kept an empty cell's place" | the status test has a muted session with no voice; the line expected is what `column` prints; fails before |
| B9 | 9f51557 "Install tests never fetch: a curl that fetches nothing for every one" | my wrong-code test stood in only `uv`; run against the old `install.sh` (to see it fail), the real `curl` fetched the 338 MB voice into `/tmp`, twice tonight (the voice session saw it) and the test still passed. Now every install test has a `curl` that fetches nothing: on the old script both B4 tests fail and nothing is fetched; on the new they pass |
| B13 | 07a81fa "claude -p never returned while the hub ran: its listener held it" | `APrintModeSession.test_its_listener_leaves_at_once`: a stand-in hub that never answers; a typed session's listener asks it, a print-mode one (`CLAUDE_CODE_ENTRYPOINT=sdk-cli`) leaves at once. Without the fix it times out. Lab: `claude -p` with every real hook and a silent hub, before: never returned (four runs, killed at 45 to 120 s); after: 2.0, 2.5, 2.4 s, exit 0, the line spoken, the session ended in the hub, no listener left |
| B14 | bf0253b "sidetone without a hub: settings list printed nothing, others a wrong reason" | `TheCommandWithoutAHub.test_each_says_the_hub_is_not_running` (fails before, on the first command). With a silent hub up, the old and the new command print the same for `settings list`, `allow`, `deny`, `answer 1`, `follow-up` (a session that is there and one that is not), `sound` (a sound and no sound) and `overlay layout`. `overlay hover` left as it was: a running overlay answers a wrong value with an HTTP error, which would then read as "no overlay" |

How each works, in a line:

- **B1** The hook commands in `hooks/settings-snippet.json` are now `bash $HOME/.../hooks/x.sh`.
  Claude Code runs each with `/bin/sh -c`; `sh` then finds `bash` itself, with no `env`. The
  scripts keep their `#!/usr/bin/env bash`, so they still run by themselves (tests, by hand).
  `install.sh` and `uninstall.sh` know both forms as theirs: an install from before is
  replaced, not doubled. **What you will notice:** nothing until `./install.sh --hooks-only`
  is run once in `~/personal/sidetone` after the merge; then the hook lines in
  `~/.claude/settings.json` start with `bash `. Same need as before: `bash` on the PATH.
  Tried in a real session (lab): spoken lines, listeners, permission prompts all work.
- **B2** `lib.sh` has `read_input`: bash's own `read -N`, as `display.sh` already did; an
  older bash than 5 keeps `cat`.
- **B3** `CS_ROOT` is cut from the absolute path Claude Code gives, in place; only a relative
  path (a hook run by hand) takes the subshell.
- **B4** The order is now: the checks, the three questions (languages, graphics card, VS
  Code), then Python, the voice, the language packs, the speech model, the graphics card's
  libraries, the hooks. Every question and answer is word for word as before. A language code
  is only checked at the question (by any `python3`, since the environment may not exist
  yet); it is turned on, and Chinese's voices fetched, with the downloads, as before.
  Not built: the design report's "opening screen" (what it will download and change) and a
  longer last line. Those are new text, so they stay proposals (section 4).
- **B5** Chose "print without it" over a check in `install.sh`: no new dependency, and it
  also holds for `--hooks-only`, which checks nothing. `column` is used where it is there
  (B7), so nothing changes on this machine; without it a small `table` function lines the
  columns up.
- **B6** The sentences are mine (the item only asked for plain ones):
  - "The run folder /tmp/sidetone-1000 is not yours (another user made it, or it is a link),
    so no hub can start there. Set XDG_RUNTIME_DIR to a folder of your own, or have it removed."
  - "Could not change ~/.claude/settings.json: it, or the folder it is in, may not be written.
    It is left as it was."
  - "Could not make a backup of ~/.claude/settings.json: the folder it is in may not be
    written. Nothing was changed." (`mode-events` now stops there too, instead of going on
    with no backup and failing a line later.)

## 3. Measured

How: `bench.py` (15 lines, in my scratch folder; it runs a command N times with the same input
and prints the median wall time) ran each hook as Claude Code runs it: `/bin/sh -c "<command>"`.
That is how Claude Code runs them: in `/proc`, a live `listen.sh` is the child of `/bin/sh -c
$HOME/personal/sidetone/hooks/listen.sh`, itself the child of `claude`. A silent hub of my own
(`CS_RUN=/tmp/sw-hooks-run`, `SIDETONE_TTS=null`, `SIDETONE_OVERLAY=off`). Before and after were
run in turn, two or three rounds of 300 to 400 runs; the rounds agree within 0.1 to 0.3 ms.
Load average 0.2 to 10 (other sessions' tests). Same input, same output, before and after.

How long the small programs the hooks use take to start (300 runs each):

| Program | Start |
|---|---|
| `/bin/true` (GNU) | 0.35 ms |
| `bash -c :` | 0.66 ms |
| `env`, `cat`, `mkdir`, `mktemp`, `seq`, `date`, `tail` (uutils, Rust) | 1.33 to 1.47 ms |
| `jq` | 0.56 ms |
| `curl` | 3.44 ms |

The hooks Claude Code waits for (median, ms):

| Hook | Before tonight | After B1 | After B2 | After B3 |
|---|---|---|---|---|
| `stop.sh` (before and after every tool call) | 2.84 | 1.56 | (no `cat` in it) | **1.23** |
| `display.sh`, a batch without a tag | 2.34 | **1.05** | | (no `lib.sh` on this path) |
| `display.sh`, a batch with a tag | 6.88 | 5.40 | | **5.0 to 5.4** |
| `voice-reminder.sh` (no `config.json`) | 2.18 | **1.02** | | |
| `speak.sh` (Stop) | 8.81 | 7.19 | 5.96 | **5.1 to 5.3** |
| `notify.sh` | 8.43 | 7.21 | **5.77** | |
| `report.sh` (SessionEnd waits for it; the others are async) | about 8.4 | 7.18 | **5.42** | |

(The B2 "before" column was measured again at the time of B2: `speak.sh` 7.80, `notify.sh` 7.66.)

`sidetone` itself, typed by a person (100 runs): `status` 19.3 ms, `target` 14.5 ms, `settings
list` 11.9 ms. About 4.5 ms of each was starting (`env`, `readlink`, `dirname`, all uutils); B8
removed `dirname`. Not taken further: nobody feels 3 ms after typing a command.

**Lab sessions** (Claude Code 2.1.346, haiku, this worktree's hooks written as `HOME=<stand-in>
bash <path>` because `~/.claude/voice-off` is on, my silent hub, a script that empties the
environment so nothing reaches the live hub):

| Step | Result |
|---|---|
| A turn with a spoken line, hooks in the new `bash` form | "🔊 Hello, I'm here and ready to help..." |
| `claude --resume <id>` in a second terminal while the first is open | the same session id (`SessionStart` with `source: resume`); the first terminal's listener released, the second's waiting |
| `sidetone follow-up` then | answered in the second terminal ("Two plus two is four.") |
| `/exit` in the second terminal | hub: "ended in one terminal, still open in another"; **no listener left** |
| `sidetone follow-up` to the first terminal, at its prompt | "queued"; hub: "waiting for the session to stop"; not delivered until I typed a prompt there (found 3) |
| The second terminal's history | every earlier spoken line as a raw `<speak title=...>` tag (found 8) |
| A permission prompt, Esc in the terminal | hub: "no answer (hook ended)", session idle, no hook left running |
| A permission prompt, the cancel key (`sidetone talk cancel`) | hub: "deny (the cancel key)", "stopped 2.8 s after the key"; the command was not run |
| `/exit` | no listener or hook of mine left |

**Morning, checked and nothing wrong:**

- `claude -p` that needs a permission (`--permission-mode default`, "run `date > made.txt`"):
  refused at once, no `permission.sh` left waiting, 14.5 s in all (the model). So only the
  listener held print mode.
- A listener whose session ends while the hub is down (lab: hub stopped, then `/exit`): Claude
  Code ends the hook with the session; nothing left running, its reply file removed.
- `sidetone hub stop` with a run folder that has no hub says "hub stopped" and touches nothing
  else (it only asks the socket of its own run folder); the live hub was not affected.
- `permission.sh` and `listen.sh` on one session at once (lab, `--permission-mode default`): a
  follow-up sent while the permission prompt was open. The hub declined the prompt ("the user is
  answering by voice with more details"), the turn's own line was not spoken, and the words then
  woke the session, which answered them. No hook left waiting after `/exit`.
- B13 on itself: its listener now leaves before reading its input. A hook that reads nothing
  and an 84 KB payload (a `claude -p` prompt, more than a pipe holds): Claude Code answered and
  exited 0 in 1.6 s, so leaving early breaks nothing.
- A session started in the same folder after one ended while the hub was stopped is named
  "p2 2": the hub keeps the ended one's place, and lets it go after `KEPT_FOR` (`hub/state.py:294`).
  By design, and only after a hub stop.

**Morning lab: what reaches a session started with its task** (2.1.346, haiku, a project of its
own whose hooks only print a marker word, so no hub is reached; `--setting-sources project`):

| Session | `SessionStart`'s `additionalContext` | `UserPromptSubmit`'s output | `CLAUDE_CODE_ENTRYPOINT` | `CLAUDE_CODE_SESSION_ATTENDED` | Its terminal |
|---|---|---|---|---|---|
| `claude -p "..."` | reached | reached | `sdk-cli` (also when `cli` was inherited) | `0` | none (stdin `/dev/null`) |
| `claude --bg "..."`, first task | reached | reached | `cli` | `0` | a pty of the background service |
| the same, a prompt typed after `claude attach` | | reached | | | |
| `claude` in a terminal | (not asked) | | `cli` | `1` | its pty |

The session quoted the marker sentences back each time, and its transcript has a
`hook_additional_context` entry and two `hook_success` entries. A background session's hooks run
in the background service's environment, not the one `claude --bg` was typed in: a lab with the
real hooks there would reach the live hub, so it was not done. A `SessionStart` payload of
`claude -p` has no `model` or `scratchpad_dir` field.

**`/tmp` after one quick run of the tests** (the old and the new `.githooks/check.sh`, each
sourced and run as `pre-commit` does, with `TMPDIR` an empty folder; the hook's own folder deleted
as `pre-commit` does; all tests passed both times):

| | Left in `/tmp` | Files and folders in them | Size |
|---|---|---|---|
| Before | 355 folders (275 `cs-test-*`, 13 `cs-test-_*`, 7 `cs-packs-*`, 5 `cs-sprites-*` …) | 8,579 | 30 MB |
| After | nothing | 0 | 0 |

A full run (`pre-push`) left about 680 folders and 35 MB before (the voice session's count).

Also seen: every hook has `CLAUDE_PID` (its terminal's Claude process) and
`CLAUDE_CODE_MESSAGING_SOCKET` in its environment (read from `/proc/<pid>/environ`).

## 4. Proposed

1. **One listener per terminal** (the fix for found 3). Who: anyone who resumes a session in
   a second terminal while the first is open, then closes one. Rare; the words arrive late,
   none are lost. How: `listen.sh` sends `CLAUDE_PID` with its request (2 lines, mine); the hub
   keeps one listener per session and terminal, a newer one from the same terminal replaces
   the older (as now, for `/clear`), and a terminal's end releases only its own (about 40
   lines in the hub with tests, the hub session's estimate; an older hook without the pid
   still works). Not a setting: a fix. The two halves must be merged together.
2. **The rest of the design report's F15 for `install.sh`**: one opening screen saying what it
   will download (about 1 GB on the processor, 4.5 GB more with the graphics card) and what it
   changes (`~/.claude/settings.json`, with a backup), and a last line that adds the talk key,
   `sidetone off`, and that sessions already open need a restart. Who: every new user, once.
   New text, so not built. Small (about 10 lines).
3. **A lead, not a plan:** Claude Code hands each hook `CLAUDE_CODE_MESSAGING_SOCKET`, a socket
   per Claude process (what lets one local session send another a message). If it can deliver a
   message to an idle session, spoken words would not need a listener hook at all (found 3 and
   the `/clear` races would go). Undocumented and internal; worth an hour of the scout's time
   before the first public version, not more.
4. **The tests' own cleanup, the full mend for `/tmp`.** B10 covers the git hooks only: a plain
   `python -m unittest discover -s tests` by hand still leaves about 680 folders and 35 MB in
   `/tmp` a run. Each `tempfile.mkdtemp(prefix="cs-test-")` (66 in `tests/`, `test_hub.py:40` the
   biggest, 311 a run) would get an `self.addCleanup(shutil.rmtree, path, True)` beside it, or one
   shared `HubCase` helper. Not built: those files have several owners. Who it helps: whoever
   runs the tests by hand, and every night of the swarm.
5. **Not taken: the scout's proposal for `.githooks/pre-push`** (a new branch with only
   documentation still runs every test on its first push). Correct as proposed, but it saves
   one test run per new branch, for developers only, and needs a test with a bare repository
   to be safe. I left it; yours if the swarm nights go on.

## 5. For the author to decide

1. **Run `./install.sh --hooks-only` after the merge** (in `~/personal/sidetone`). That is what
   turns B1 on: the hook lines in `settings.json` become `bash /home/.../hooks/x.sh`. Without
   it nothing breaks; you just keep the old speed. Recommendation: yes. Rollback: the backup it
   writes beside `settings.json`.
2. **Found 3, the session open in two terminals.** Recommendation: build it with the hub, after
   the first public version; it is rare and loses nothing. The hub session's report has it too.
3. **Found 8, raw tags on resume.** Nothing to do in the hooks; say if you want it raised with
   Claude Code (a MessageDisplay run for replayed history).
4. **M1. Is a `claude -p` call a Sidetone session?** (found 12) Today, after B13: it shows in
   the overlay while it runs, its line is spoken, and its output starts with that line, which a
   script reading the answer gets too. Recommendation: **no, not by default**: a print-mode
   call belongs to the program that made it, as the hub's own calls already are (hooks off,
   "so the call neither speaks nor shows up as a session", `hub/usage.py`). Build: every hook
   leaves at once when `CLAUDE_CODE_ENTRYPOINT` is `sdk-cli`, as `listen.sh` now does (about
   6 lines, the hooks only). Setting, if you want the choice: "Speak Print-Mode Calls", off.
   Skipping only the reminder is not enough: the hub would then say "<title> is done" for each
   call (`unspoken_end`).
5. **The scout's question 3, "Voice Instruction at Start" on by default?** No longer needed on
   2.1.346 (morning lab above): sessions started with their task, in the background too, get the
   reminder on every prompt. Recommendation: drop the proposal, and correct `facts.md`.

## 6. Proposed text for TODO.md / features.md

**TODO.md, step 2:** tick "`install.sh` downloads before it asks", "`sidetone status` needs
`column`" and "Plain sentences for two errors", each with "**Built 2026-12-13** (night swarm,
hooks); tests only, not tried by the author".

**TODO.md, step 5 or later:** "A session open in two terminals: after one exits, spoken words
wait until the other is typed into (found 2026-12-13 in a lab). One listener per terminal,
from `CLAUDE_PID` (hooks and hub together, about 40 lines)."

**CLAUDE.md** (the hook table, and "Keep `hooks/display.sh` fast"): `stop.sh` "About 1.2 ms when
nobody asked" (was 2.5); `display.sh` "about 1 ms without a tag, 5 ms with one" (was 5 and 10).
Status: "`hooks/settings-snippet.json` is that block" holds again once `install.sh --hooks-only`
has been run after the merge.

**features.md, the hooks:** "Claude Code runs each hook's command with `/bin/sh -c`. The
commands start with `bash ` (2026-12-13): the scripts' own `#!/usr/bin/env bash` cost 1.2 ms
a hook where `env` is uutils' (Ubuntu 26.04), as does every `cat`, `mkdir`, `date`, `seq`,
`mktemp` (1.3 to 1.5 ms each, against 0.4 for GNU's), so the hooks read their input with
`read -N` (`read_input` in `lib.sh`) and find their folder without a subshell. Measured:
`stop.sh` 2.84 to 1.23 ms, `display.sh` 2.34 to 1.05 ms without a tag. `install.sh` asks its
three questions before any download; a language code is checked at the question and turned on
with the downloads. `sidetone status`, `voices` and `terminal` line their columns up
themselves where `column` is missing."

**facts.md, Claude Code:** "`claude --resume <id>` of a session open in another terminal keeps
its id (`SessionStart` `source: resume`; 2.1.346). A resumed session's history is replayed
without MessageDisplay: earlier speak lines show as raw tags. Every hook's environment has
`CLAUDE_PID` and `CLAUDE_CODE_MESSAGING_SOCKET`."

**facts.md, "Background sessions" (correcting its third point):** "On 2.1.346 (2026-12-13,
marker hooks in a lab) `UserPromptSubmit` output does reach a background session, for its first
task and for a prompt typed after `claude attach`; `SessionStart`'s `additionalContext` too. The
session's hooks run in the background service's environment, not the shell `claude --bg` was
typed in. Its hooks see `CLAUDE_CODE_SESSION_ATTENDED=0`, a terminal session's `1`."

**facts.md, Claude Code, `claude -p`:** "`claude -p` waits for its hooks, asynchronous ones
too, before it answers and before it exits (2.1.346): an `asyncRewake` hook that waits holds it.
Its hooks see `CLAUDE_CODE_ENTRYPOINT=sdk-cli`, set even when `cli` was inherited; a terminal
or background session's is `cli`. `listen.sh` leaves at once on `sdk-cli` (2026-12-13)."

**features.md, the listener:** "Not in print mode (`claude -p`, entrypoint `sdk-cli`): it waits
for its hooks, so a listener held it for 24 hours (2026-12-13)."

## 7. Not checked

- Nothing on a Mac, nor with bash older than 5 (the `cat` path is kept for it, not run tonight).
- A real old `python3` (B7 was tried with a stand-in that fails as one does).
- `sidetone vscode install` from a WSL terminal outside VS Code, where `code` is the Windows
  one: whether it puts the extension on the WSL side, where it must run. Trying it would
  change the author's VS Code.
- The VS Code extension in a real VS Code: read and its four tests only. On reading, with no
  hub it asks again every 5 s and says nothing; a run folder not ours is never asked; I found
  nothing to prove.
- Sound: every hub tonight was silent (`SIDETONE_TTS=null`).
- Morning: a message sent to a background session with `SendMessage`, which `facts.md` also
  lists as not reaching it on 2.1.333: not tried. Nor the Agent SDK or VS Code's Claude panel
  (entrypoints other than `cli` and `sdk-cli`): whether they also wait for a listener is unknown,
  and their listener is left as it was.
- The tests that run `listen.sh` (`test_hub.py`) pass on the caller's environment: run inside a
  `claude -p` (entrypoint `sdk-cli`), their listener would now leave at once and they would
  fail. Every session here is a terminal one (`cli`), so no change; noted for the hub's owner.

Cleaned up: my silent hub is stopped, and its folders and the lab's in `/tmp` are deleted. Left:
the lab's transcripts under `~/.claude/projects/-tmp-swhk-lab`. Accepting the lab folder's trust dialog wrote a line for
`/tmp/swhk-lab` into `~/.claude.json`. Five empty `/tmp/tmp.*` folders from a slip of mine at
about 01:03 (a `mktemp -d` in a loop); I could not tell them from other sessions', so I left them.
