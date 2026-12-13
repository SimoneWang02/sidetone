# Night report: scout (2026-12-13)

Branch `swarm/scout`. No code changed: this session reads, measures and proposes. Notes as
they were written are in `swarm-notes/` (Claude Code changes, a lab's events, two research
helpers' notes, the transcript count script).

Status: list done at about 01:00 (started 00:34). The orchestrator's next job (flaky tests,
01:24) done at 01:45: section 8. The merge rehearsal (02:25) done at about 02:50: section 9.
The worktree `~/personal/sidetone-swarm/flaky` holds the rehearsal merge (a5fdb14) for the
final one. Morning (06:09): voice's two claims measured again, both hold: section 10. The
final merge rehearsal (07:24) done at 07:40: section 9, "The final rehearsal". All six branches
merge, 804 tests pass twice.

**The point, first.** Claude Code still does not speak, nine versions on, and nothing found
speaks while the reply streams; one new rival on Windows comes close in features. Nothing in
Claude Code 2.1.339 to 2.1.346 breaks Sidetone. Three things are worth knowing: hooks now say
the model's real context window; in Claude Code's graphical VS Code panel the line most likely
comes only after each message ends, and nobody has tried Sidetone there; and Claude Code already
pushes "needs you" to Anthropic's phone app, so Sidetone's own phone ideas can wait or go. My
three to build first: the version check with the `Interrupt` event, background sessions that
get the voice instruction at their start, and a roll call key. Two borrowed ideas measured and
dropped: checking spoken "tests pass" claims (0 false claims in 769 lines) and the "tiny"
items of `TODO.md` step 4 (the hub already does what matters).

## 1. Found

Ranked by how much it would hurt a user.

1. **Claude Code's graphical VS Code panel has never been tried with Sidetone.** The
   project has only ever run terminal sessions (all 151 of the author's sessions in the last
   14 days have `"entrypoint": "cli"`; `docs/dev/` never mentions the panel). Claude Code's
   docs say the VS Code extension and Claude Desktop host Claude Code through the Agent SDK,
   and that there `MessageDisplay` "runs once per assistant message ... after the message
   completes" (hooks.md, MessageDisplay). That sentence names "Agent SDK queries", not the
   panel, so most likely, not surely: in the panel the spoken line cannot start while the
   reply streams, only at the message's end. The panel also has no terminal, so
   following the terminal, Jump, clear and the extension's Escape have nothing to act on;
   whether `listen.sh`'s `asyncRewake` wakes a panel session is not known. VS Code is where
   70 to 76% of developers work (`docs/dev/developers.md`), and the panel is what Claude
   Code's extension opens. Not run (it needs the real VS Code); read in the docs. See section
   5, item 1.
2. **On Claude Code 2.1.338 or older, a turn that ends with no text can say the previous
   turn's line again.** Before 2.1.339, Claude Code put "an earlier turn's reply in
   `last_assistant_message` when a turn ended with no text" (its changelog). The hub's Stop
   branch (`hub/hub.py:412-418`) takes the speak tag from that field and says it when it
   differs from `s.spoken`, which every prompt resets (`hub/hub.py:353`). Read, not run; the
   author is on 2.1.346, where it cannot happen. A reason for the version check (`TODO.md`
   step 5) to ask for 2.1.339 or later. Not fixed (no code here; the fix is the check).
3. **A flaky test: `test_clone.Window.test_a_voice_named_made_from_the_ticked_recordings_and_kept`**
   (`tests/test_clone.py:271`). Failed 1 time in 9 full runs of main tonight (section 8), with
   "Expected: _show(hub, 'Voices') / Actual: _show(hub)". A race in the test: Keep
   (`hub/settings.py:1148-1151`) redraws once on the calling thread, and the worker redraws
   with "Voices" only after it has stopped being busy and published; the test waits for "not
   busy", then for any redraw, which has already happened. Made to fail every time by slowing
   only the worker's `publish` (`swarm-notes/flaky/repro_clone.py`). A one-line mend of the
   test (wait for the call it checks) passes 3 of 3 under the same slowdown. In voice's inbox
   (the test is theirs); a note on the redraw order in overlay's (the file is theirs). Not
   fixed here. My first push's unnamed failure (00:37) may have been this one; its name is
   lost.
4. **A new branch's first push runs every test, even with only documentation**
   (`.githooks/pre-push:10`: the remote side is all zeros, so the documentation skip cannot
   compare). Each swarm branch pays about 133 s once per night. A proposal with the code is in
   hooks' inbox.

Checked and fine (no break from 2.1.339 to 2.1.346):

- 2.1.345 shows a failing background hook and gives Claude the message of an `async` hook
  that exits 2. Every Sidetone hook ends on `exit 0`; `report.sh`, the only plain `async`
  one, exits 0 on every path; `listen.sh`'s `exit 2` is `asyncRewake`, as meant.
- 2.1.341 lowered dialog key hints (`enter to confirm`); nothing in `hub/`, `hooks/` or
  `vscode/` reads dialog text.
- 2.1.339 removed question previews and "Chat about this"; the hub's answers use neither.
- A finished background command starts a turn whose prompt is `<task-notification>...`
  (seen in the lab); `base.typed` already keeps it from moving the focus.

## 2. Built

Nothing: this branch changes no code.

## 3. Measured

- **A lab on Claude Code 2.1.346** (00:40 to 00:45; a haiku session in tmux whose only hook
  logs every event to a file, started with `--setting-sources project` and a clean
  environment, so no Sidetone hook ran and no hub was reached; events in
  `swarm-notes/lab-2.1.346-events.jsonl`):
  - `Stop` carries `"model": "claude-haiku-5-5"`, `"context_window": {"context_window_size":
    1000000}`, `"effort": {"level": "medium"}` and `background_tasks` (a running shell:
    `id`, `type`, `status`, `description`, `command`).
  - Esc at a Write permission prompt: `Interrupt` with `"source": "user", "reason":
    "permission_denied", "via": "terminal"`, at once, and no `Stop`. The
    `permission_prompt` notification had come 6.0 s after `PermissionRequest`.
  - A background command finishing: `UserPromptSubmit` with the prompt
    `<task-notification>...`, its `Stop` 1.4 s later.
  - `/compact` on a tiny conversation: `PreCompact` (`trigger: manual`), then
    `SessionStart` with `source: compact` 7.4 s later, then `PostCompact` with the whole
    `compact_summary`.
  - The folder-trust question now opens on "No, exit": a lab must press Down, then Enter.
  - To take it again: a folder with `.claude/settings.json` naming a logger command for each
    event and `"theme": "dark"`; `claude --model haiku --setting-sources project
    --permission-mode default` from a launcher script that sets a short PATH (the inherited
    one has spaces from Windows and breaks `env -i` inside `tmux new-session`).
- **Spoken claims against test results** (`swarm-notes/claims.py`, 1.0 s, read-only, the
  author's transcripts of the last 14 days, 151 files): 769 spoken lines; 153 in a turn that
  ran tests (this repo's tests run in its commit and push hooks, so commits and pushes
  count); 14 after a test run that failed; of those, 0 said the tests pass. The one match
  was "nothing was committed or pushed". Every line after a failure said so plainly.
- **How the author uses Claude Code**, same 14 days: all 151 sessions `cli` (no VS Code
  panel, no SDK); Esc or a denial ended a turn about 73 times (about 5 a day; a count of
  "Request interrupted by user" in the transcripts), 30 of them during a tool.
- **Claude Code's pace**: 2.1.337 (Dec 4) to 2.1.346 (Dec 11), six versions in eight days
  (337, 339, 340, 341, 345, 346; dates from npm, the research helper).

## 4. Proposed

Ranked by how much it helps. "Latency" is attention latency: session to you, or you to
session. ★ marks the three I would build first. Sizes: S is under a day, M one to three days.

| # | What | Who, how often | Latency saved | Size | Setting (default keeps today) | Depends on |
|---|---|---|---|---|---|---|
| 1 ★ | **Version check, then the `Interrupt` event.** `install.sh` and `sidetone status` say the Claude Code version and what is needed (2.1.339 or later); then an `Interrupt` hook: the light leaves "working" the moment Esc or a denial ends the turn, and the cancel key's "Stopped" comes when the turn really ends | everyone installing; Esc about 5 times a day for the author, plus every denial and cancel | a broken first start (Claude Code shows a dialog for an event it does not know); about 3 s of a stale light after Esc (today read from the session file); "Stopped" on time | S + S | none needed: nothing looks different, it is sooner | step 5, with the author; the snippet gains `Interrupt` only after the check exists |
| 2 ★ | **Sessions without a typed prompt get the voice instruction.** Background sessions (`claude --bg`, Agent View) and sessions started with their task never get the reminder (`UserPromptSubmit` output does not reach a background session, `docs/dev/facts.md`). Give it from `SessionStart` when the session has no terminal | Agent View users (Anthropic's own multi-session way, growing); the swarm nights | today such a session says only "<title> is done" (since 12-07); with it, what it did | S | "Voice Instruction at Start", off (today); I recommend on, for sessions with no terminal only (section 5) | a test against a silent hub; facts.md says such sessions also took the focus with each prompt (2026-11-30, not re-checked tonight) |
| 3 ★ | **Roll call.** One key says one short line for all sessions, waiting ones first: "Two need you: api, docs. Tests is working. Three are done." | anyone with three or more sessions, eyes elsewhere; a few times a day | replaces a look at the overlay; the only eyes-free way to know where everything stands | S | "Roll Call" key, none by default (pick one in Keys) | nothing; the hub has every state. Already listed in `TODO.md` step 4 (from Happy); Heard sells the same as "Two things need you" |
| 4 | **Away from the desk: point to Claude Code's own push.** Claude Code pushes "needs you" to the Claude phone app for Remote Control sessions (`/config`, "Push when actions required"; a maintainer's comment on issue 29438, not tried here) and Remote Control answers prompts from the phone | anyone who leaves the desk | minutes to hours: today nothing reaches an empty room | a README paragraph | none | the documentation step (7). Makes most of "Later: away from the PC" unneeded: no phone work of our own until this is tried |
| 5 | **The context arc's window from the hook.** Since 2.1.345, `Stop` and tool hooks carry `context_window.context_window_size`. Use the smaller of it and `context_window` (400K) | anyone on a model with a window under 400K; nobody on the author's models (all 1M) | none; a right arc | XS | none, a mend | nothing |
| 6 | **tmux panes without VS Code.** Session files now hold `"tmux": "<session>:@<window>.%<pane>"` when Claude Code runs in tmux. Jump selects the pane, the cancel and clear keys `send-keys` to it, and a tmux `pane-focus-in` hook tells the hub which session you look at | tmux users (worktrees plus tmux is the common setup, `developers.md`); today the focus, Jump, clear and Escape are VS Code only | the same as the extension gives VS Code users | M | "Follow tmux", off | after the first version, unless the author wants tmux users in it |
| 7 | **Check the VS Code panel** (section 1, item 1). Not an addition: an hour to learn what works there | everyone who uses Claude Code's VS Code panel | unknown until tried | S to try; unknown to mend | none | the author's VS Code, or a lab through the Agent SDK |
| 8 | A terminal that needs you turns amber (cmux's rings), with the same write as the tint | people who look at their terminals more than the overlay | a glance | S | "Needs You Tint", off | `TODO.md` step 4 has it; a look, so a picture first |

**Not worth it** (looked at tonight, with the reason):

- **Saying when a "tests pass" line is wrong** (HalbonLabs/agent-voice does this): 0 false
  claims in the author's 769 lines (section 3).
- **The two "tiny" items of step 4.** "No done line while your words are on their way": the
  line is the turn's summary and is still news when your words wake the session. "The same
  line not said twice in a row": a newer line already replaces a session's waiting one
  (`SpeechQueue.put`), and two turns that end alike are two ends.
- **A compacting state** (`PreCompact`, `PostCompact`): 7.4 s on a small conversation, and
  2.1.341 made compaction faster; a compacting session looks "working", which it is.
- **A "while you were away" digest** (ElMastho/Agent-Voice, Heard): the author removed the
  catch-up key on 2026-11-20 ("I will use the replay anyway"). Roll call (3) says where things
  stand, not what was said.
- **Ducking other sound and a tone per outcome**: Sidetone has ducking ("Other Sound While
  Speaking", `other_volume`) and tones for done, failed, sent, queued, cleared, ended and
  stopped (`hub/sounds.py`); only a tone for "needs you" is missing, and the line itself says it.
- **A wake phrase** (Agent-Voice): an always-open microphone, against push-to-talk's design.
- **The weekly release-notes task** stays where the author put it, after the release; tonight
  was one by hand, and the two findings that matter (items 1 and 2 of section 1) are in it.

## 5. For the author to decide

1. **Does the first version support Claude Code's VS Code panel?** (Found 1.) Try it once: in
   VS Code, open Claude Code's panel (not a terminal), ask for something small, and listen:
   is the line said, and when? Then speak to that session with the talk key. My
   recommendation: try it before the release, since VS Code users are the largest group and
   the panel is the default there. If the line comes only at the end, say so in the README
   ("starts while the reply streams in the terminal; after the reply in the panel").
2. **Phone work (`TODO.md`, "Later: away from the PC")**: my recommendation is to try Claude
   Code's Remote Control with "Push when actions required" first, as the TODO itself says
   ("check what it does before building any of this"); it now pushes prompts and finished
   tasks to the Claude app and answers prompts there. If it is enough, the section becomes a
   README paragraph.
3. **"Voice Instruction at Start" on by default** (proposal 2)? The rules for tonight keep
   today's behaviour as the default, so it is proposed off. I recommend on for sessions with no
   terminal only: they are silent today but for "<title> is done", and a typed session keeps
   its reminder on every prompt as now, so nothing changes for it.
4. **Roll call's words**: count first ("Two need you: api, docs"), or name by name ("api needs
   you, docs needs you, tests is working")? I recommend count first, as Heard does: it is
   shorter with many sessions and the first word says if anything waits.

## 6. Proposed text for TODO.md / features.md / facts.md

**`TODO.md`, step 2 (To decide), new:**

> - [ ] Claude Code's graphical VS Code panel (scout, 2026-12-13): never tried with Sidetone.
>       The docs say `MessageDisplay` runs once per message there, after it ends, so the line
>       cannot start while the reply streams; no terminal, so the focus, Jump, clear and
>       Escape do nothing; whether spoken words wake it is unknown. — Try it once before the
>       release; say in the README what differs.

**`TODO.md`, step 4, the `Interrupt` item, add:** "Documented since 2026-12 (hooks.md,
"Requires Claude Code v2.1.335"): `source` is `user`, `session` (another Claude session) or
`system`; seen again on 2.1.346: Esc at a permission prompt gives `reason:
permission_denied` at once, with no `Stop`. Esc ended a turn 73 times in the author's last 14
days."

**`TODO.md`, step 4, new small items:**

> - [ ] The context arc's window from the hook (scout, 2026-12-13): since Claude Code 2.1.345
>       `Stop` and tool hooks carry `context_window.context_window_size`; use the smaller of it
>       and `context_window`, for models with a window under 400K. `hub/usage.py:29` says "The
>       record does not say it": the hook now does.
> - [ ] Roll call: count first ("Two need you: api, docs. Tests is working.") (scout's
>       recommendation, 2026-12-13); Heard's paid app does the same.

**`TODO.md`, step 5, the version check, add:** "Ask for 2.1.339 or later: before it, a turn
with no text got an earlier turn's reply in `last_assistant_message`, and the hub would say
that old line again (scout, 2026-12-13, read in the code)."

**`TODO.md`, "Later: away from the PC", under "A phone notification":** "Claude Code's Remote
Control pushes to the Claude phone app (`/config`: 'Push when actions required', 'Push when
Claude decides'), per a maintainer's answer on anthropics/claude-code#29438 (read
2026-12-13, not tried). Try it before building anything here."

**`TODO.md`, "After the release", new:**

> - [ ] tmux without VS Code (scout, 2026-12-13): Claude Code's session file names the tmux
>       pane (`"tmux": "name:@1.%1"`). Jump with `select-pane`, the keys with `send-keys`,
>       the focus from tmux's `pane-focus-in` hook.

**`docs/dev/facts.md`, new section:**

> ## Claude Code 2.1.339 to 2.1.346 (2026-12-13; "seen" in a throwaway haiku session whose
> only hook logged every event, "read" in the changelog or docs)
>
> - `Stop`, `PreToolUse`, `PostToolUse` and `PermissionRequest` carry `model` and
>   `context_window.context_window_size` (2.1.345, read; seen on `Stop`: `claude-haiku-5-5`,
>   1000000), and `effort.level` (seen).
> - `Interrupt` is documented (requires 2.1.335): `source` `user`, `session` (Claude in
>   another session), `system` (a hook, plugin, permission check or service); `reason`
>   `stop`, `permission_denied`, `rewind`, `other`; `via` `terminal`, `client`. Output and
>   exit code ignored except `terminalSequence`; 30 s default timeout; not run while
>   exiting or for Ctrl+Enter's queued messages. Seen: Esc at a permission prompt gives
>   `user` / `permission_denied` / `terminal` at once, and no `Stop`.
> - Before 2.1.339 a turn with no text gave `Stop` an earlier turn's reply in
>   `last_assistant_message` (read).
> - 2.1.345: a failing background hook is shown, and Claude gets the message of an `async`
>   hook that exits 2 (read). Every Sidetone hook exits 0 except `listen.sh`'s deliberate 2.
> - `/compact`: `PreCompact` (`trigger`), `SessionStart` with `source: compact`, then
>   `PostCompact` with the whole `compact_summary` (seen; 7.4 s on a tiny conversation).
> - In sessions hosted through the Agent SDK (Claude Code's VS Code panel, Claude Desktop),
>   `MessageDisplay` runs once per message after it completes, and `permission_prompt` comes
>   about six seconds after the request whatever you type (hooks.md, read).
> - Session files also have `formerNames` (`{name, until, sessionId}`), `sessionSince`,
>   `entrypoint`, `peerFeatures`, `peerProtocol`, `pidDomain`, `procStart`,
>   `asksForConvertedSkills`, and `tmux` (a pane such as `"swarm-hub:@1.%1"`, or null).
> - The folder-trust question opens on "No, exit" (seen); dialog key hints are lower case
>   (`enter to confirm`, 2.1.341).
> - Hook events now (hooks.md): those already listed, plus `DirectoryAdded`, `PostToolBatch`,
>   `TeammateIdle`, `PreCompact` and `PostCompact`, none named in `docs/dev/` before.

**`docs/dev/similar-projects.md`, new (found 2026-12-13; details in
`swarm-notes/others-since-dec7.md`):**

> - **Agent-Voice** (ElMastho), github.com/ElMastho/Agent-Voice, 0 stars, Oct 2026, GPL-3.0.
>   The closest on Windows: a Windows 11 .exe, local Piper or Kokoro and Whisper, a notch
>   with a dot per conversation, approvals by click or voice, each conversation its own color
>   and voice pitch, one at a time; many agents; a wake phrase, a "while you were away"
>   digest, ducking. Speaks after the reply; no hotkeys; words only to a session that waits.
> - **agent-voice** (HalbonLabs), 0 stars: a `<spoken>` tag at the end of each reply, said at
>   Stop; says so when the model claims success over failing tests; a tone per outcome.
> - **Heard** now about 2,300 stars; unchanged since Dec 1: after the reply, Windows headless
>   and experimental, push-to-talk paid.
> - Claude Code up to 2.1.346: no spoken replies; `/voice` is dictation. Its VS Code start
>   screen shows which session needs you (2.1.340). Issue #42700 (replies read aloud): 97
>   reactions (82 in November), no answer. Cursor and Copilot have voice modes (dates not
>   checked).

**`docs/dev/developers.md`, new (from `swarm-notes/what-developers-ask.md`):**

> - What Claude Code users ask for, by reactions (2026-12-13): a question that moved on
>   after 60 s while the person was away, 413 (fixed in two days); hooks for "waiting on
>   you", 252 in four issues (Anthropic: they exist; the 60 s idle notice is still not
>   configurable); a notice when a session needs you, 136; replies read aloud, 127; prompts
>   answered away from the desk, 113 (shipped: push to the phone app); state in the terminal
>   title, 85; two-way voice with any session, 72, all opened Oct–Nov 2026.
> - On Hacker News, multiplexers that show "which agents are waiting" are praised (Rex 1117
>   points, Herdr 368), and two complaints recur: a beep "about a minute later", and being
>   interrupted every few minutes.

**`CLAUDE.md`, Testing, the lab paragraph, add:** "The folder-trust question opens on 'No,
exit' (Down, then Enter). A PATH with spaces from Windows breaks `env -i ...` inside the tmux
command: start the session from a small launcher script."

## 7. Not checked

- **The VS Code panel** (Found 1): read in the docs only; needs the real VS Code.
- **Remote Control's push**: read in a maintainer's comment the research helper found; not
  tried, and not read by me.
- **Cursor's and Copilot's voice modes**: dates and details from search snippets only;
  Reddit was not reachable; four Hacker News threads were not opened.
- **The lab** saw `Interrupt` for Esc at a prompt only (the night of 12-07 saw it for Esc
  while streaming); `source: session` and `system` were not produced.
- **`claims.py`** finds test runs by command name and failures by text; a test run under
  another name, or a failure printed without "FAILED", is missed. The conclusion (no false
  claims) rests on 14 failed runs, a small number.
- **Background sessions' focus**: the 2026-11-30 measurement says their prompts took the
  focus; the hub has skipped markup and other sessions' messages since 2026-11-26, so this
  may be only a first task typed with `claude --bg`. Not re-run tonight.
- The lab's transcript stays in `~/.claude/projects/-tmp-sw-scout-lab-VAix/` (Claude Code
  writes it there); the lab folders in `/tmp` are removed.

## 8. Flaky tests (the orchestrator's job of 01:24)

**The point**: one flaky test found, `test_clone.Window.test_a_voice_named_made_from_the_ticked_recordings_and_kept`,
1 failure in 9 full runs, only when three suites ran at once. The cause is proven and a
one-line mend tried; both are in the owners' inboxes. Nothing else failed.

- **How**: a detached worktree of main (`~/personal/sidetone-swarm/flaky`, 85899a1, kept for
  the merge). Each run isolated as RULES.md says (own `CS_RUN`, `CS_STATE`,
  `XDG_CONFIG_HOME`; `SIDETONE_OVERLAY=off`, `SIDETONE_TTS=null`, `SIDETONE_TERMINAL=off`),
  in a 4 GB memory scope, without the hooks' lock, so it overlapped the other sessions'
  commit and push tests. Scripts: `swarm-notes/flaky/run.sh` (one after another) and
  `crowd.sh` (copies at once); a load sample every 5 s in `logs/load.txt` and
  `logs/crowd-load.txt`.
- **Three runs one after another** (01:19 to 01:26, the task as asked): 748 tests each, all
  pass, 133.9, 133.1 and 133.4 s; load 2.0 to 3.6; 3 to 8 other test processes running (another
  session's commit hook among them).
- **Two rounds of three copies at once** (01:26 to 01:32; added because three quiet runs prove
  little): round 1, all three pass (137.5 to 138.1 s, load 2.8 to 3.5); round 2, two pass
  (182.3, 185.1 s) and one fails (166.2 s) on the clone test, load 6.5 to 7.9. Memory never
  under 4.3 GB free.
- **The suite has grown**: 748 tests in about 133 s alone (601 in 115 s on 2026-12-07), so a
  push takes over two minutes, plus the wait for the shared lock.
- **Sent**: voice's inbox (the test, the proof, the mend); overlay's inbox (the redraw order
  in `_clone_job`, optional); hooks' inbox (the first-push proposal, Found 4).
- **Not checked**: rounds of four or more copies; the full suite on the other branches' tips
  (that is the merge rehearsal); whether the mend should also bound the wait with a clearer
  failure message than the 2 s loop's.

## 9. Merge rehearsal (the orchestrator's job of 02:25)

**Tips merged** (in this order, onto main 85899a1): hooks `4ca9b5a`, hub `da797a9` (its local
tip; pushed later), voice `fb1170c`, overlay `19a5001`, design `d8ee5f2`, scout `2cf6d66`.
Result `a5fdb14` in `~/personal/sidetone-swarm/flaky`, nothing pushed. Since then hooks
(`9f51557`), voice (`a2c0412`) and overlay (`5ad2b7f`) moved on: the final rehearsal takes
those.

**The point**: no code conflict; two full runs on the merged tree, 774 tests, one failure in
one run, which is not the merge: a new test of hub's that is flaky on hub's tip alone, proven
and mended in a scratch copy, in hub's inbox. Voice's warm-up has no caller until the merge
adds hub's one line, as both their reports already say.

- **Conflicts**: only `NIGHT-REPORT.md`, added by hooks, hub, voice, design and scout (overlay
  has none yet): add/add at the hub, voice, design and scout merges. No other file is changed
  by two branches (78 files in all). For the rehearsal I let `-X ours` settle that one file,
  safe only because the file count shows nothing else can conflict; the report in the merged
  tree is a blend and means nothing. For the real merge: keep the reports on their branches
  (as on 2026-12-07) or move each to a file of its own first. `swarm-notes/` of design and
  scout land in one folder with no clash; whether they belong in main is the author's call.
- **No hook ran on these merges**: a merge that completes by itself makes its commit without
  the pre-commit hook, and `.githooks` has no `pre-merge-commit`. The two full runs below are
  the check instead.
- **Full suite on the merged tree**, isolated as RULES.md says, in a 4 GB scope, beside the
  others' tests: run 1, 774 tests in 137.6 s, 1 failure; run 2, 774 in 137.9 s, all pass. Load
  1.2 to 5.3.
- **The failure**: `test_prompts_at_once.SaidAtOnce.test_a_notice_is_said_once_the_agent_whose_prompt_was_said_has_ended`
  (hub's c8dd0c1), "['I need your input'] != ['Permission needed: Run tests', 'I need your
  input']". On hub's tip alone, looped: 0 of 300 quiet, 1 of 300 under load (8 busy loops); on
  the merged tree 0 of 300 under load. So not caused by the merge. Cause: the test sends the
  next notice without waiting for the first line to be said, and a session's newer needs-you
  line replaces its waiting one (`hub/tts.py:707-709`, right for the product). Made to fail
  every time by starting the speech worker 0.3 s late (`swarm-notes/merge/repro_notice.py`);
  one added line (wait for the first line, as the sibling test does) passes 3 of 3 that way and
  0 of 300 under load. In hub's inbox; hub took the mend (`swarm/hub` a8c1e05).
- **Where the branches meet, read by hand**:
  - The speech-to-text model's life: hub now counts `whisper_unload_minutes` again from each
    press of the talk key (`Talk._unload_later`, 9237f9f); voice warms the model on the card
    with a pass on silence inside `load` (521bea6) and gives its memory back when let go
    (1e5410f). They fit: the warm pass runs under `load`'s lock, which a real transcription
    waits on, and the timer cannot fire during a hold.
  - Voice's `SpeechQueue.warm()` (49408c1, 8cb8289) has no caller in the merged tree. Hub's
    report has the one line for the merge (`self.speech.warm()` in `_apply`), asked by voice
    and the orchestrator. Planned, not a gap; the final rehearsal should include it.
  - My clone-test mend is in voice's branch (76b500a), so the merged tree has it.
- **A probe for more of the same**: `swarm-notes/merge/late_start.py` runs a test file with the
  speech worker starting late, which shows tests that assume a line leaves the queue at once.
  At 20 ms (a delay a busy machine can give) on hub's tip: the test above, plus
  `test_hub.State.test_a_turn_from_prompt_to_stop` (hub, on main since 12-07: a waiting "I need
  your input" replaced by "alpha is done") and
  `test_voice_edges.WhereTalkingMeetsTheRest.test_words_for_a_session_whose_turn_ends_while_you_talk_reach_it_once`
  (voice: "Sent." goes ahead of a waiting "A is done."). Neither failed in tonight's 11 full
  runs: latent, sent as lower priority to hub and voice; hub mended its one the same way. At 0.3 s, 11 tests of `test_hub.py`
  and 3 of `test_voice_edges.py` fail, but that delay is beyond a real scheduler's and many of
  them test the queue's order on purpose; not reported. `test_prompts_at_once.py`,
  `test_silent_end.py`, `test_session_keys.py`, `test_talk_order.py`, `test_long_day.py`,
  `test_timing.py`: nothing at either delay.
- **Scratch**: `~/personal/sidetone-swarm/hubtip` (hub's tip da797a9, clean) was made for the
  loops; removed after this section. Nothing left in `/tmp`.

### The final rehearsal (the orchestrator's job of 07:24)

**The point**: all six branches merge onto main with one conflict in code, a planned one, and
the full suite passes twice on the merged tree: 804 tests, 138.4 s and 139.7 s, hub's two
roll-call tests included. Nothing to send to an owner.

**Tips merged**, fetched and checked against the orchestrator's list, in this order onto main
85899a1 (every branch's base): hooks `b6e3256`, hub `b7457c0`, voice `fa45a4f`, overlay
`362f022`, design `2b2588b`, scout `6d6b56a`. Result `8b6f808` in
`~/personal/sidetone-swarm/flaky`, detached, nothing pushed; each tip is an ancestor of it.

- **Conflicts**:
  - `NIGHT-REPORT.md`, add/add at the hub, voice, overlay, design and scout merges: I kept
    hooks' copy each time (the first merged). The merged tree's report is hooks' alone; the
    others stay on their branches.
  - `hub/hub.py:369-370`, hub against voice, in `_apply` under `UserPromptSubmit`: hub changed
    the line `s.turn_started, s.spoken = ...` to also reset `s.turn_ended`, and voice added
    `self.speech.warm()` right under that line (bd25114, the one line both reports name for
    the merge). Kept both: hub's line, then `self.speech.warm()`. Only one call of `warm()` in
    the tree (hub's branch has none).
- **Files two branches both changed** (106 files in all, 114 changes): `NIGHT-REPORT.md`
  (all six); `hub/hub.py` (hub, voice; the conflict above, nothing else of voice's in it);
  `hub/overlay.py` (hub adds the `roll_call` hotkey, overlay adds `seen_done`: different keys of
  `DEFAULTS`, merged by itself); `hub/settings.py` (hub adds the Roll Call line under Keys;
  overlay adds Seen Done, and refuses a key another hotkey already has: merged by itself).
- **Where they meet, read by hand**: overlay's refusal (`_taken_by`) goes through every
  hotkey, hub's new `roll_call` among them. Its default is empty, so it clashes with nothing;
  given a key another has, it is refused with the label "Roll Call", found from hub's line in
  `SECTIONS`. No method name is defined twice across `hub.py`, `talk.py` and
  `permissions.py` (the break of 2026-12-07).
- **Hooks on the merges**: each merge that needed resolving was committed through the
  pre-commit hook, so the quick tests passed on the tree after hub, voice, overlay, design and
  scout were each added; the hooks merge completed by itself, without the hook.
- **Full suite**, hub's `swarm-notes/test_roll_call_meets.py` copied into `tests/` (left
  uncommitted in the merged tree), run with `swarm-notes/flaky/run.sh` (the silent variables
  of RULES.md, own folders, a 4 GB scope): run 1, 804 tests in 138.4 s, OK; run 2, 804 in
  139.7 s, OK. No other test run was going (load 1.0 to 2.2), so this is the quiet case; the
  crowded runs of the night (section 8) are where flaky tests showed. Summary in
  `swarm-notes/final/summary.txt`.
- **Not checked**: that the two roll-call tests fail on either branch alone (hub's report says
  so); runs under load; the overlay itself (`Overlay.cs` changed on overlay's branch only, and
  no picture was taken of the merged tree).

## 10. Voice's two claims, measured again (the orchestrator's job of 06:09)

**The point**: both hold. Whisper's first pass after a load: 0.65 s before, 0.25 s after
(voice said 0.68 and 0.25). Memory after letting Whisper go: 3.21 to 3.23 GB before, 1.78 to
1.79 GB after (voice said 3.03 to 3.17 and 1.74): a saving of 1.4 GB either way. My
numbers are within 0.03 s and 0.2 GB of voice's.

How, so it can be taken again: the hub's `hub/` at each commit and its parent, extracted with
`git archive` into a scratch folder (main 85899a1, 521bea6, 1e5410f), my own scripts rather
than voice's (`swarm-notes/remeasure/`), each run a fresh process under the model lock and a
4 GB cap, before and after alternating, the order reversed in the second round. `nvidia-smi`
first: the live hub held 3.4 GB of the card's 12.2 GB and was idle; it was not touched. Load
average 0.8 to 1.7.

**521bea6, the first pass on the card** (`first.py`, `run_first.sh`, results in `first.jsonl`):
`stt.Transcriber` made as the hub makes it from the author's config (`small`, `en,it,zh`, the
card's `large-v3-turbo`), `load()`, then the same recording written down three times. Five of
the author's recordings of 7 to 12 s (`recordings.txt`), two rounds: 10 runs each.

| | Load | First pass | Second and third |
|---|---|---|---|
| Before (85899a1) | median 1.48 s (1.43 to 1.60) | median 0.65 s (0.62 to 0.74) | 0.19 s (0.18 to 0.23) |
| After (521bea6) | median 2.01 s (1.92 to 2.06) | median 0.25 s (0.23 to 0.30) | 0.19 s (0.17 to 0.23) |

The warm-up moves 0.5 s into the load, which runs while the talk key is held. A hold shorter
than the load (about 2 s) then waits for it either way and loses about 0.1 s; 42 of the
author's 1,079 recordings are under 2 s (4 %), the median is 9 s. Agrees with voice's report.

**1e5410f, the memory given back** (`hublike.py`, `run_mem.sh`, `mem.jsonl`): a process like
the hub on the hub's own threads, which voice's script did not use: Kokoro on the card in one
long-lived speech thread; Whisper loaded on a fresh thread (as the talk key does), each
recording written down on a fresh thread (as `talk.py` does), let go on a `threading.Timer`
thread (as `whisper_unload_minutes` does). Three cycles of 20 spoken lines, a load, ten
recordings and a let-go; 60 lines picked from `voice.log` (seed 13, not committed: the
author's lines). Six runs each.

| Resident memory after letting go | Cycle 1 | Cycle 2 | Cycle 3 | 20 lines later |
|---|---|---|---|---|
| Before (521bea6) | 3.15 GB | 3.18 to 3.19 GB | 3.21 to 3.23 GB | same |
| After (1e5410f) | 1.71 to 1.73 GB | 1.73 to 1.76 GB | 1.78 to 1.79 GB | 1.78 to 1.80 GB |

Letting go took 0.03 to 0.04 s before and 0.04 to 0.07 s after, on the timer's thread: the
trim costs about 0.025 s, which nobody waits on. Freeing memory from the threads' own arenas
works because glibc's `malloc_trim` has walked every arena since 2.8, and the run on threads
shows it. One "before" run is left out of the ranges: its third cycle peaked at 4.36 GB and
the 4 GB cap pushed 0.4 GB to swap (its resident 2.84 GB, plus the swap, is the same 3.2 GB).
That a hub-like process can peak above 4 GB once Whisper has been loaded three times is
worth knowing; it was once in six, before the trim, and never after.

**Not checked**: the processor's numbers (voice: 1.09 to 1.15 GB before, 0.66 to 0.72 after),
since the author's hub runs on the card; the first pass on the processor (voice built no
warm-up there). The scratch copies of `hub/` are deleted; nothing left in `/tmp`.
