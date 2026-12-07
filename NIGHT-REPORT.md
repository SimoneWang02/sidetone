# Night report: hooks (branch `night/hooks`), 2026-12-07

Owner of: `hooks/`, `bin/sidetone`, `install.sh`, `uninstall.sh`, `hub/server.py`,
`tests/test_install.py`, and the new `tests/test_hooks.py`.

**In one breath.** The hooks are fast and never hang a session, and hostile text in a payload
gets nowhere. The serious finds are at the edges a first public user would meet, not on the
author's machine: a shared computer without `XDG_RUNTIME_DIR`, a checkout in a folder with a
space, a private or linked `settings.json`. Nineteen bugs proven with a failing test and fixed,
`display.sh` made 40% faster, and all five end-to-end steps passed on a real session.

**The second half of the night (from 05:19), in one breath.** I reviewed the hub session's
six fixes with both branches merged. They hold, but **the two branches must be merged
together**: either one alone leaves spoken words undelivered or with the wrong reader
(section 7). In the lab I found that **the cancel key said "Stopped" while the session went
on and ran its next command**, whenever an agent was at work: fixed (F9). And a line spoken
without a hub could kill an unrelated program: fixed (F10). The hub session reviewed my
branch in turn and found five cases next to my fixes; all five are fixed (F11 to F15).
After 07:00 the voice session read those fixes fresh and found three more next to them, also
fixed (F16 to F18, and F19 which the first of them brought up), and one that is yours to
decide: **the mode-events secret sits in files any user of the machine can read, on every
normal install** (section 4, item 2).

**Where I stopped (07:35, told to end the night).** Nothing is half done: the worktree is
clean and every commit is on GitHub, each code commit pushed through the full tests.
Nineteen fixes (F1 to F19), each with a test that failed first. The usage was at 66%.

**What is left, in the order I would take it:**

1. **Merge `night/hooks` and `night/hub` together, never one alone** (section 7). The only
   conflict is this file, which each branch has its own of. All 631 tests passed on the two
   merged at hooks bd34c61 and hub 9d6e3f2. My last four fixes (F16 to F19) came after that:
   they touch no file the hub branch touches and merge without conflict, but the tests were
   not run again on the merged tree. After the merge the live hub needs `sidetone hub
   restart` (yours: the hooks and the hub change together).
2. **Your decisions** in section 4. The three that matter most: the secret's files (item 2),
   the cancel key and agents (item 11), a `settings.json` that may not be written (item 7).
3. **Try by hand** what only tests and my lab have seen: the cancel key with an agent at
   work (F9), `install.sh --mode-events` (F19 moves its "On" lines to the end).
4. **Not built, only written here**: the text for `TODO.md` and `features.md` (section 5).
5. **Not checked**: section 6. Nothing was run on a Mac.

Left on disk, all mine, gone at the next restart: `/tmp/st-hooks-e2e` (the lab project,
no session and no hub running) and my scratch folder with the merged copies.

Status of this file: first part complete at 01:55 (the shared usage was at 79%). Second part
from 05:19, after the reset; closed at 07:35.

## 1. Found

Ranked by how much it would hurt a user. "Fixed" names the entry in section 2.

| # | What goes wrong | Where (before the fix) | Fixed |
|---|---|---|---|
| 1 | **Another user of the machine can answer permission prompts.** With no `XDG_RUNTIME_DIR` the run folder is `/tmp/sidetone-UID`, a name anybody can create first. The hooks believed whatever was in it: a stranger's socket was sent every prompt and tool call, could answer "allow" to a permission prompt and send "the user said by voice" text; a stranger's `steer` file was handed to Claude as context. Who: macOS always, Linux without a login session, and only where a second, hostile user exists. | `hooks/lib.sh:5` | F1 |
| 2 | **A checkout in a folder with a space breaks every hook.** The path was written into each command unquoted; the shell that runs a hook read it as two words (`/home/me/My: not found`, exit 127). Likely under `/mnt/c/Users/First Last/`. The research session found it too. | `install.sh:134` | F2 |
| 3 | **A private `settings.json` became readable by everyone, and a linked one stopped being a link.** `install.sh`, `uninstall.sh` and `sidetone mode-events on/off` wrote the file anew and moved it into place: a file kept at 0600 (it may hold keys in `env`) came out 0644, and a link into a dotfiles folder was replaced by a plain file, so the dotfiles copy silently went stale. | `install.sh:142-144`, `uninstall.sh:33-35`, `bin/sidetone:334-355` | F3 |
| 4 | **The backup of the original settings could be lost.** Backups were named by the second. `install.sh --mode-events` makes two within about 50 ms; in the same second the later one (already with the hooks) overwrote the earlier. | `install.sh:132`, `bin/sidetone:335` | F4 |
| 5 | With no hub, a session id with `../` in it made `display.sh` write a file outside the state folder and `speak.sh` delete any file named `*.spoken` it pointed at. Claude Code's ids are UUIDs, so nobody can reach this today; `stop.sh` already had the guard. | `hooks/display.sh:44-46`, `hooks/speak.sh:22,44-48` | F5 |
| 6 | `sidetone overlay monitor two` (not a number) changed the overlay's view and said nothing: `jq` failed, and the empty request that went out instead is what plain `sidetone overlay` sends. | `bin/sidetone:249` | F6 |
| 7 | A `config.json` that cannot be read (empty, cut short by a crash) made the reminder tell Claude to answer in any language, while the hub, on its defaults, speaks English only. | `hooks/voice-reminder.sh:16-19` | F7 |
| 11 | **The cancel key said "Stopped" and the session went on.** An agent's hooks carry the session's id; the agent's next step took the stop file, so only the agent was stopped. The session's own turn ran on and made its next call, and the hub, seeing the file gone, showed and said "Stopped". With only the agent at work, the session woke on the agent's end and carried on with its plan. Measured in a lab session (section 3). In that lab Claude Code 2.1.337 ran each of the five agents in the background, also the one asked for in the foreground, so an agent at work beside its session may be the usual case. | `hooks/stop.sh:16` | F9 |
| 10 | **Words spoken to a working session went to one of its agents instead.** An agent's hooks carry the session's id; its next step took the words left for the session's own next step, and the session never got them. Found and measured by the hub session (`inbox/hooks.md`, 00:50). | `hooks/stop.sh:27` | F8 |
| 12 | **A line spoken without a hub could kill another program.** The fallback voice keeps its speaker's process number in a file and stops that process when the next line comes. The file stayed after the speaker was done, and over a restart of the machine. By the next line spoken without a hub, hours or days later, the number could belong to another program: it was killed, with its whole process group. Needs the hub to be down twice and the number to come round, or a restart in between. | `hooks/tts-lib.sh:9-13` | F10 |
| 14 | A run folder reached through a link passed for ours (next to F1). The check asks who owns the folder, and that follows a link. Someone else's link at `/tmp/sidetone-UID` to a folder of ours that others may write in passed; every Mac home has one (`~/Public/Drop Box`). Linux does not follow another user's link in `/tmp`, macOS does. Found by the hub session. | `hooks/lib.sh:10` | F11 |
| 15 | `sidetone mode-events on` with no `settings.json` or `config.json` yet made both readable by everyone (0644), then wrote the secret into them. Found by the hub session. | `bin/sidetone:327` | F12 |
| 16 | Since F3 a read-only `settings.json` stops `install.sh`, and left a `settings.json.tmp` behind. Found by the hub session. | `hooks/settings-lib.sh:15` | F13 |
| 17 | `sidetone overlay monitor 1.5`, `-1`, `nan` still went to the hub (next to F6); `nan` ended in `config.json` as `null`. Found by the hub session. | `bin/sidetone:250` | F14 |
| 18 | An empty value written by hand into `config.json` (`"titles": ""`) moved the reminder's three settings along: `"reply_language": "it"` was read as the titles, and Claude was asked for English. Found by the hub session. | `hooks/voice-reminder.sh:16` | F15 |
| 19 | `sidetone mode-events on` said "On" after a write that failed. With a `config.json` that may not be written the secret was kept nowhere, but `settings.json` still got the header with it: the hub then refuses every post, and nothing says so. The same for "Off". Found by the voice session. | `bin/sidetone:338` | F16 |
| 20 | A value of only spaces (`"titles": " "`), or one with a space in it, still moved the reminder's three settings along (next to F15). Found by the voice session. | `hooks/voice-reminder.sh:18` | F17 |
| 21 | `sidetone overlay monitor 99999999999999999999` still went to the hub and into `config.json` (next to F14). Harmless: the overlay stays on the main monitor. Found by the voice session. | `bin/sidetone:250` | F18 |
| 22 | `install.sh --mode-events` turned it on in the middle of the install. When that was refused (your telemetry already goes somewhere else; since F16 also a `config.json` that may not be written) the script ended there: hooks registered, `sidetone` not on the PATH, the VS Code step not reached. | `install.sh:148` | F19 |
| 13 | After Esc in a session's own turn, with a background agent still running, words spoken to it wait until the agent has ended (47 s in the lab; as long as the agent runs). Nothing tells the hub of the Esc. Not my file. | `hub/hub.py:336,593`, `hub/talk.py:932` | no: in `inbox/hub.md` |
| 8 | The hub itself starts in a run folder owned by someone else (same case as 1). Not my file. | `hub/hub.py:1289` | no: in `inbox/hub.md` |
| 9 | An event whose `transcript_path` holds a NUL character raises in the hub (`ValueError` is not caught) and the hook gets no answer. Claude Code never sends one. Not my file. | `hub/hub.py:211` | no: in `inbox/hub.md` |

## 2. Fixed

Each has a test that failed before the change and passes after it. Commits are on
`night/hooks`, one per fix, in this order.

| | Commit message starts with | Test |
|---|---|---|
| F1 | "The hooks believed a run folder that was not theirs", then "The run folder check left a moment in which the name could still be taken" | `tests/test_hooks.py` `SomeoneElsesRunFolder` (2 tests), `ARunFolderNotYetThere` |
| F2 | "A checkout in a folder with a space got hooks no shell could run" | `tests/test_install.py` `test_a_checkout_in_a_folder_with_a_space_gets_hooks_the_shell_can_run` |
| F3 | "Writing settings.json made a private file public and a link a plain file" | `test_a_private_settings_file_linked_from_elsewhere_stays_private_and_linked` |
| F4 | "Two backups in one second: the later took the earlier's place" | `test_two_backups_in_the_same_second_are_both_kept` |
| F5 | "With no hub, a session id with a path in it named files outside the state folder" | `tests/test_hooks.py` `WithoutAHub` |
| F6 | "sidetone overlay monitor with no number changed the overlay's view" | `tests/test_hooks.py` `TheCommand` |
| F7 | "A config file that cannot be read made the reminder ask for any language" | `tests/test_hooks.py` `TheReminder` |
| F8 | "Words spoken to a working session were handed to one of its agents" | `tests/test_hooks.py` `WordsLeftForASessionsNextStep` |
| F9 | "The cancel key stopped an agent's step and not the session that was asked to stop" (9c0c8eb) | `tests/test_hooks.py` `ASessionAskedToStop` |
| F11 | "A run folder reached through a link passed for ours" (f104e27) | `tests/test_hooks.py` `ARunFolderThroughALink` |
| F12 | "Files made to hold the mode-events secret were readable by everyone" (b9f1c8c) | `tests/test_install.py` `test_files_made_to_hold_the_secret_are_the_owners_alone` |
| F13 | "A settings.json that may not be written left a .tmp file beside it" (34d6d38) | `test_a_settings_file_that_may_not_be_written_is_left_as_it_is_with_nothing_beside_it` |
| F14 | "sidetone overlay monitor took 1.5, -1 and nan for a monitor" (378e38d) | `tests/test_hooks.py` `TheCommand` (five kinds of not-a-monitor) |
| F15 | "An empty value in config.json moved the reminder's settings along" (0fa7d80) | `tests/test_hooks.py` `TheReminder`: `test_an_empty_value_is_the_default_as_it_is_for_the_hub` |
| F16 | "sidetone mode-events said "On" after a write that failed" (a39b2be) | `tests/test_install.py` `test_mode_events_does_not_say_on_when_the_secret_could_not_be_kept`, `test_nor_on_or_off_when_settings_json_could_not_be_written` |
| F17 | "A value of only spaces still moved the reminder's settings along" (0e6242d) | `tests/test_hooks.py` `TheReminder`: `test_nor_does_a_value_with_a_space_in_it` |
| F18 | "sidetone overlay monitor took a number of twenty digits" (c276828) | `tests/test_hooks.py` `TheCommand` (a sixth kind of not-a-monitor) |
| F19 | "An install that could not turn mode-events on stopped half way" (f12d259) | `tests/test_install.py` `test_an_install_that_cannot_turn_mode_events_on_is_whole_all_the_same` |
| F10 | "A line spoken without a hub could kill another program" (0c1d87a) | `tests/test_hooks.py` `WithoutAHub`: `test_a_program_that_was_given_the_old_speakers_number_is_left_alone`; and two that hold what the file is for, a line still being said is stopped for the next one, by `say` and through a pipe (Kokoro, Piper) |

Also changed, a speed change with numbers (section 3): commit "display.sh: 3.4 ms to 2.0 ms a
batch, by reading its input without cat".

How each fix works, in a line:

- **F1** `hooks/lib.sh`: a run folder that is not owned by us is replaced by a path that cannot
  exist, so every hook goes on as with no hub and none is started there. One line; every hook
  and `bin/sidetone` read it. The test uses a root-owned shared folder (`/dev/shm`) as the
  stand-in for "a folder another user made".
  Re-checking it as an adversary found a gap: looked at once and used a moment later, the name
  could be taken in between by someone making and removing the folder over and over (perhaps
  one hook run in a hundred). Second commit, "The run folder check left a moment in which the
  name could still be taken": a folder not there yet is made by the hook itself, and in `/tmp`
  only its owner can remove it. Test: `ARunFolderNotYetThere`. `stop.sh` is still 2.5 ms.
- **F2** `install.sh`: a path with anything but letters, digits and `_@%+:,./-` is written
  quoted (`'/home/me/My Projects/sidetone'/hooks/report.sh --start`); a plain path is written
  exactly as before, so the author's `settings.json` does not change. `install.sh` and
  `uninstall.sh` both know the quoted form as ours.
- **F3, F4** new `hooks/settings-lib.sh` (16 lines), used at all four places:
  `settings_write` copies the old file's permissions onto the new one, writes through a link,
  and still replaces the file in one move; `settings_backup` gives a second backup in the same
  second a name of its own (a `+` at the end). `config.json` goes the same way.
- **F5** the guard `stop.sh` has, in `display.sh` and `speak.sh`: such an id is `unknown`.
- **F6** the number is checked before anything is sent; not a number: the usage text, exit 2.
- **F7** the three settings are only read from `jq`'s answer when there is one.
- A guard, not a fix: `HooksThatWaitForHours` in `tests/test_hooks.py` checks that `listen.sh`
  and `permission.sh` are still one function called on the last line (the rule in CLAUDE.md
  that nothing checked).
- **F8** `stop.sh` reads `agent_id` with the two fields it already read; a step that has one
  leaves the words for the session's own next step.
- **F9** one line in `stop.sh`: an agent's step that finds the stop file is stopped as before,
  but leaves the file, and the session's own next step takes it. So the agent still stops
  (nothing taken away from today), and the session now stops too. **What you will notice:**
  "Stopped" comes when the session itself has stopped, not when its agent has. Tried in the
  lab both ways (section 3). What it leaves open is in section 4, item 11.
- **F10** `tts-lib.sh`: the file now holds the speaker's number and when that process
  started (from `/proc`, or `ps -o lstart=` where there is no `/proc`, as on macOS). Only a
  process with that number *and* that start is stopped. A file from before the change has
  no start in it: nothing is stopped for it, once.
- **F11** `lib.sh`: a run folder that is a link is refused like one that is not ours (one more
  test of the name, no cost: `stop.sh` 2.4 ms before and after). A run folder below a link,
  such as `/tmp` on a Mac, is not touched by this.
- **F12** `bin/sidetone`: a `settings.json` or `config.json` it has to make is made for the
  owner alone. One that was there keeps what it had (section 4, item 2 stays yours).
- **F13** `settings-lib.sh`: a write that fails takes its unfinished copy away again.
- **F14** only a whole number from 0 is sent as a monitor.
- **F15** an empty value is the default, as the hub takes it, and none of the three words the
  reminder reads can be empty (5.6 ms before and after).
- **F16** `bin/sidetone`: `mode-events` stops at the write that failed, before the next file
  is touched. No new sentence: the shell has already said which file and "Permission
  denied". `install.sh --mode-events` stops there too. Left as it is: when it is
  `settings.json` that may not be written, the port and the secret stay in `config.json`
  (nothing sends to them; the next `mode-events on` uses them).
- **F17** the reminder's three settings are read apart at tabs (as `stop.sh` reads its
  three), so a space in one no longer matters; 5.5 ms before and after. The voice session
  also asked for `"whisper_model": ""` to mean `small.en`. Not changed: the running hub
  reads it as a model with no name and goes by `whisper_language` (`base.languages_on` gives
  `['it']`), exactly as the reminder does. Only `sidetone languages` takes it for `small.en`.
- **F18** a monitor's number has at most three digits.
- **F19** `install.sh`: turning mode-events on is now the last step, so a refusal ends an
  install that is otherwise whole, with the refusal as its last line, no "Done." and a
  failing status. **You will see one difference**: in an install with `--mode-events` the
  "On: 127.0.0.1:…" lines now come after the notes about the command and VS Code, not before.
  I built it although it moves a line, because F16 had made the half-done install more
  likely (a read-only `config.json` used to install whole, with the false "On").
- **Not mine, from the same review:** `vscode/extension.js:43-50` finds the run folder with
  no check of who owns it or whether it is a link (the hole F1 and F11 closed in the hooks).
  On a Mac another user's link there could answer the extension as the hub, and the hub's
  answers have it type Enter, Escape or `/clear` into your terminals. Not on this Linux. It
  is the overlay session's file and the voice session has told it.
- A mend of my own tests, not of the product: "Two copies of the hook tests at once made each
  other fail" (609a73a). The two `SomeoneElsesRunFolder` tests must use the one name the
  hooks look for (`/dev/shm/hub.sock`); two copies of the suite at once collided (found by
  the research session). Four copies at once, ten rounds: 13 of 40 runs errored before, none
  after.

## 3. Measured

Wall time of the whole hook process, median of 100 to 300 runs, against a silent hub of my own
(load average about 4 from the other sessions; in a quiet moment the numbers are about 5% lower).

| Hook | Hub up | No hub |
|---|---|---|
| `display.sh`, batch without a tag | 3.7 ms as it was; 2.0 ms after the speed change below | 3.6 ms; 2.0 ms after |
| `display.sh`, batch with a tag | 9.5 ms | 21 ms (it speaks by itself) |
| `stop.sh` (before and after each tool) | 2.7 ms | 2.1 ms |
| `report.sh` | 8.6 ms (async) | 4.1 ms |
| `voice-reminder.sh` | 3.8 ms | the same |
| `speak.sh` (Stop) | 8.5 ms | 5.7 ms |
| `notify.sh` | 9.0 ms | 9.9 ms |
| `permission.sh` | holds, by design | 3.8 ms |

Both `display.sh` numbers were inside the budget (5 ms and 10 ms) before the change too. For scale: `bash -c :` alone
is 0.7 ms, one `jq` 1.2 ms, one `curl` to the hub 3.5 ms. F1 added two tests of a file to
`lib.sh`; `stop.sh` measured 2.5 ms and `display.sh` with a tag 9.3 ms after it (no change).

A hub that is there but misbehaves (a stand-in on the socket):

| Hub | `display.sh` with a tag | `speak.sh`, `notify.sh`, `report.sh` | `permission.sh` | `listen.sh` |
|---|---|---|---|---|
| accepts and never answers | 1.03 s, then speaks by itself | 1.01 s each | holds; Claude Code's own dialog still answers | holds |
| answers 500 | 28 ms, speaks by itself | 10 to 16 ms | 12 ms, no output | asks again every 5 s |
| answers garbage | 30 ms, speaks by itself | 11 to 17 ms | 13 ms, no output | asks again every 5 s |
| socket file left by a dead hub | 27 ms, speaks by itself | 10 to 16 ms | 11 ms, no output | asks again every 5 s |

No hook waits more than one second on a broken hub, and a batch without a tag never touches
the hub at all.

Hostile payloads: eight kinds of text (quotes and backslashes, `$(...)` and backticks,
newlines, unicode with a NUL and a right-to-left mark, 1 MB of words, dashes, glob signs, a
tag inside a tag) and eleven session ids (`../../../escape`, a space, a newline, `-rf`, `*`,
300 letters) through every hook, hub up and no hub: every hook exited 0, every output was
valid JSON, nothing was executed (a canary file was never made). The only finds were 5 and 9
above.

The telemetry port (`sidetone mode-events on`), probed on my own hub: it listens on 127.0.0.1
only (the machine's other address refuses the connection); no secret, a wrong one, the secret
in the query, another path: 403 each; a browser's preflight (`OPTIONS`): 501, so a web page
cannot send the header; 2 MB: 403 unread; not JSON, or a JSON list: 200 and nothing happens;
the right secret changes the mode. The secret itself is in two files anyone on the machine can
read (see section 4).

`listen.sh` and `permission.sh`: both are one function called on the last line (read; and
now checked by a test).

**The speed change in `display.sh`.** Starting `cat` to read the batch was 1.4 ms of its
3.4 ms. bash 5 can read a pipe in blocks itself (`read -N`); an older bash keeps `cat`.
Measured in turn (before, after, before, after...), 300 runs each, quiet machine, no tag:

| Batch | Before | After |
|---|---|---|
| 583 bytes (the median batch of the real session below) | 3.41 ms | 1.97 ms |
| 1.2 KB (the largest batch seen there) | 3.41 ms | 1.95 ms |
| 12 KB | 3.48 ms | 2.09 ms |
| 100 KB | 4.23 ms | 3.17 ms |

Tried first and dropped: `read -d ''`, which bash does byte by byte on a pipe: 2.0 ms on a
small batch but 13 ms on 100 KB.

**End to end**, on a real `claude --model haiku` (Claude Code 2.1.337) in a detached tmux, in
a scratch folder with this worktree's hooks (all the fixes in) and a silent hub of its own:

| Step | Result |
|---|---|
| A turn with a spoken line | shown as "🔊 Hello! ..."; the hub's log: `src=stream spoken` |
| A permission prompt (`date > made.txt`), answered with `sidetone allow` | hub showed `needs_you`; the session: "Allowed by PermissionRequest hook"; the file was made |
| `sidetone follow-up -s proj "What is two plus two?"` to the idle session | the listener woke it: "🔊 Two plus two is four." |
| Stop: `sidetone talk cancel` while `sleep 12` ran | "PostToolUse:Bash hook stopped Claude"; the second command was never run; hub: "its turn was ended 3.8 s after the key" |
| `/clear`, then another follow-up | new session id, a new listener in place of the old (one listener process, not two), the follow-up answered |
| `/exit` | hub: no sessions; no listener left behind |

A batch's payload there: 19 batches, median 591 bytes, largest 1191 bytes.

**The cancel key and agents, in a lab session** (05:29 to 05:38; Claude Code 2.1.337, haiku,
both branches merged in a scratch clone, a silent hub of its own; the key pressed with
`sidetone talk cancel`). The agent runs `sleep` six or eight times. "With F9" was run with
F9's one line put into that scratch clone by hand, before it was committed here.

| What was running | Before F9 | With F9 |
|---|---|---|
| The session in a 20 to 25 s step of its own, an agent beside it | The agent's step took the stop after 3.8 s and the agent ended (1 call of 8). The hub: "its turn was ended 3.8 s after the key", the row idle. **The session ran on and ran `date` 20 s later**, then said "finished". | The agent ended at its next step. The session's own step ended 17 s later and was refused: "PostToolUse:Bash hook stopped Claude". `date` was not run. The session: "I did not run date because the cancel stopped this turn." The hub's "ended" came then, 17.6 s after the key. |
| Only the agent (the session's own turn had ended) | The agent ended after 6.5 s (3 calls of 6); "Stopped". **The session, woken by the agent's end, went on with its plan** and ran `date`. It was not told why the agent ended: its notice says "completed". | The agent ended at its next step. The session woke, tried `date`, and was refused with the reason. The hub's "ended": 4.3 s after the key. |

What that run also showed:

- `continue: false` from an agent's hook ends **that agent**, not its session. The reason is
  written in the agent's own record only; the session's notice says "completed".
- An agent asked for in the foreground ran in the background all the same (seen once).
- A session's own `sleep 25` was refused by Claude Code itself ("blocked"); an agent's was not.
- **Esc and words** (found 13): Esc at 05:29:50 while the session wrote a story, its agent
  running. Claude Code's file still said `busy` at 05:29:57. Words sent then: "queued". The
  session had them at 05:30:44, after the agent had finished. The agent's record did not
  have them (F8 holds).

**A last end-to-end run on this branch alone** (06:18, this branch's hooks and the hub as on
main, every fix in but nothing of the hub session's): a spoken line; the cancel key with the
session in a 20 s step of its own and an agent beside it (the agent ended at its next step,
the session's step was refused 17.4 s after the key, `date` was not run, "I did not run date,
since you cancelled the turn"); words sent to the idle session answered 2 s later; a clean
exit with no session and no listener left.

**F10, the fallback voice's path** (no hub, a silent stand-in for the voice, before and after
in turn, 120 runs each, three rounds): `display.sh` with a tag 33.9, 34.0, 34.7 ms before and
32.4, 32.7, 33.5 ms after; `notify.sh` 24.2 before, 23.1 after. It is 1.3 ms faster because
the file is now read without starting `cat`. (The 21 ms in the table above was taken on a
quieter machine at midnight.)

Two things the recipe in CLAUDE.md does not say, both met on the way:
with `--setting-sources project` the session does not see the user's theme and opens on the
theme picker (I did not press a key there: it may write to the user's settings); `"theme":
"dark"` in the scratch project's settings avoids it. And the author's `~/.claude/voice-off`
(on tonight) silences the scratch session too, since its hooks read the same home: I gave the
scratch hooks a stand-in home by writing `HOME=/tmp/... ` before each command in the scratch
`settings.json`. The stand-in home must not reach tmux or `claude` itself, or Claude Code
starts as a new install.

## 4. For the author to decide

1. **F1 changes nothing on this machine, but look at the hub's half.** The hooks now refuse a
   run folder that is not theirs; the hub does not check yet (`inbox/hub.md`, item 1). I
   recommend the hub's check before the first public version, and before the Mac branch is
   merged (macOS has no `XDG_RUNTIME_DIR`, so every Mac user is on the `/tmp` name). I had
   left a run folder that is a *link* to a folder of ours accepted, thinking a stranger could
   only choose which of our folders the run files land in. The hub session showed more (a
   folder of ours that others may write in), so a link is now refused too (F11).
   The cleaner end of it, for the author: with no `XDG_RUNTIME_DIR`, keep the run folder under
   the user's own state folder instead of `/tmp`. The hooks, `hub/base.py` and the VS Code
   extension must change together for that, so it is not tonight's.
2. **The mode-events secret is readable by other users of the machine, on every normal
   install.** F12 only covers a file the command makes itself. Normally both files are
   already there: `settings.json` 0644 in `~/.claude` 0755 (Claude Code makes them so),
   `config.json` 0644 in `~/.config/sidetone` 0755 (the hub does). The secret is written
   into both and they stay 0644; each `mode-events on` or `off` also leaves a
   `settings.json.bak-sidetone-*` copy with it, 0644 too (the voice session, 06:50).
   What the secret is worth: another user who has it and knows a session's id can set the
   mode the hub believes for it. That is the mode shown, and with `followup_confirm` set
   to `auto` (in `config.json` only; the window has it as a switch) it decides whether your
   spoken words wait for a second tap (`hub/talk.py:1500`): telling the hub a session is in
   a mode that asks sends them without one. It cannot speak, approve or type. Small, but
   not nothing.
   Recommendation: `mode-events on` makes the files that get the secret 0600, whatever they
   were, and the backups it makes of them (three `chmod`s). Not done: `settings.json` is
   Claude Code's file and its permissions may be your choice, and on your own machine
   nobody else gets into your home folder (0750). Yours to say before it is public.
   The same holds for the logs: `voice.log` (every spoken line) and `hub.log` are 0644 in a
   state folder that is 0755. Here the home folder is 0750, so nobody else gets that far; on
   a system whose homes are 0755 they would. Recommendation: the state folder 0700, where
   the hub and `hub_start` make it (`hooks/lib.sh:29`, `hub/hub.py:1290`). Not done: half of
   it is the hub's file.
3. **`display.sh` when the hub is slow, not dead.** After one second without an answer it
   speaks the line itself with the system voice. If the hub was only slow it may say the line
   too: twice, in two voices. I could not make the real hub that slow, so it is not proven.
   Recommendation: leave it; a hub that takes a second for `/display` has a bigger problem.
4. **`sidetone status` needs `column`**, which install.sh does not check for (`jq curl
   paplay` only). On a small Debian without `bsdextrautils` the session list comes out empty
   with "column: command not found". Recommendation: add `column` to the check in
   `install.sh`, or print the table without it. Not done: it is a new line of output either way.
5. **`sidetone hub start` in a folder that is not ours says only "mkdir: Not a directory"**
   (the F1 case). A plain sentence would be kinder. A new message, so not built.
6. **The speed change keeps `cat` on bash 4 and 3.2.** If the Mac branch means the hooks to
   run on macOS's own bash 3.2, they stay at 3.4 ms there; nothing breaks.
7. **A `settings.json` that cannot be written where it really is** (read-only, or a link into
   a read-only store such as home-manager's): install now stops with the shell's own
   "Permission denied" and changes nothing (since F13 it also leaves nothing behind). Before
   F3 it "worked": a read-only file was replaced and came out writable, a link was replaced
   by a file of its own, which the tool that owns the link then trips over. So F3 turned
   "install changes a file you had locked" into "install stops". I think stopping is right;
   a sentence saying why would be kinder (a new message, so not built). If you would rather
   have it go through as before, say so: it is a few lines in `settings_write`.
8. **`uninstall.sh` is not byte-for-byte.** It leaves the user's own hooks and every other
   key as they were, but `jq` rewrites the file (2-space indent), and an event the user had
   with an empty list (`"PreToolUse": []`) is dropped. The backup has the exact old file. I
   recommend leaving it.
9. **The research session's note for `bin/sidetone:81`**: `sidetone status` never says when
   there is no overlay. One more line of output, so reported, not built; I would add
   "overlay: not available here" when the hub has none.
11. **The cancel key while an agent works** (found 11, now F9). I had left this for you,
    then measured it: the tool said "Stopped" and the session ran its next command. That is
    a bug, so I fixed my half with the way that takes nothing away: the agent is stopped as
    it is today, and the session is stopped too. Yours to decide, with the hub:
    - Should the cancel key stop a session's agents at all? Today and after F9 it does.
    - "Stopped" now comes when the session's own step is refused. If its own step is long,
      that is late (17.6 s in the lab). The hub could say "Stopping" until then; it does
      for 3 s.
    - With only the agent at work, a session that wakes and makes no call of its own ends
      its turn quietly: nothing says "Stopped". The hub can say it when the agent ends.
    - With several agents, one whose next step comes after the session has stopped runs on.
    All four are in `inbox/hub.md` with the lines they touch.
12. **Words for a session whose agent runs in front of it now wait for the agent.** Since
    F8 an agent's step no longer takes them. With an agent the session is waiting for, the
    session's own next step is the agent's return, so the words reach it then. Right reader,
    later. I think that is right; the other way hands your words to a reader that does not
    know you.
10. **The live hub restarted at 00:27:22** ("hub stopped", then started 2 s later, in the
   author's `hub.log`). I went through my own commands of that minute and found none that
   could reach it (every one ran under my own `CS_RUN`); a prompt was typed to "night-design"
   a minute earlier. Told here in case it was not meant.

## 5. Proposed text for TODO.md / features.md

**TODO.md, step 5 (what the first public version needs)**, new items:

- The hub refuses a run folder it does not own (the hooks already do, `hooks/lib.sh`); needed
  before the Mac branch is merged, where the run folder is always `/tmp/sidetone-UID`.
- `install.sh` checks for `column` (used by `sidetone status`), or status prints without it.
- `sidetone mode-events on` keeps its secret to the owner also in a `settings.json` and a
  `config.json` that were already there, and in the backups it makes (a file it makes
  itself is 0600 since 2026-12-07). The normal case: both are there, readable by all.
- The VS Code extension checks the run folder as the hooks do (not another user's, not a
  link) before it takes what is in it for the hub (`vscode/extension.js`, `socket()`).
- `sidetone status` says when there is no overlay (from the research session).

**TODO.md, done**: install from a folder with a space in its path; a private or linked
`settings.json` kept as it is; backups never overwritten; hooks refuse a stranger's run
folder and one that is a link; `display.sh` at 2.0 ms a batch; the cancel key stops a session
that has an agent at work, and the agent (**not tried by the author**); the fallback voice
stops only its own speaker.

**docs/dev/features.md**, under the install section:

> `install.sh`, `uninstall.sh` and `sidetone mode-events` write `settings.json` through
> `hooks/settings-lib.sh`: `settings_backup` copies it beside itself first
> (`settings.json.bak-sidetone-DATE-TIME`, with a `+` at the end when that name is taken, as
> when `--mode-events` makes two in one second), and `settings_write` puts the new text in
> its place in one move, with the old file's permissions, onto the file a link points at.
> A checkout path with a space or a shell sign in it is written quoted in each hook command
> (`'/home/me/My Projects/sidetone'/hooks/report.sh --start`); `uninstall.sh` knows that form.
> Found and fixed in the night review of 2026-12-07.

**docs/dev/features.md**, under the hooks / fallback section:

> A run folder that is not owned by the user, or that is a link, is not believed
> (`hooks/lib.sh`): the hooks go on as with no hub. One not there yet is made by the hook
> itself (0700). It matters only without `XDG_RUNTIME_DIR`, where the folder is
> `/tmp/sidetone-UID`, a name another user of the machine can take first.
> `display.sh` reads its batch with bash's own `read -N` on bash 5 (2.0 ms a batch; `cat`
> made it 3.4 ms) and with `cat` on an older bash.

**docs/dev/facts.md**, measured tonight:

> A MessageDisplay payload of a real session (Claude Code 2.1.337, haiku): median 591 bytes,
> largest 1191, over 19 batches including a 400-word answer. Its keys: `cwd`, `delta`,
> `final`, `hook_event_name`, `index`, `message_id`, `prompt_id`, `scratchpad_dir`,
> `session_id`, `transcript_path`, `turn_id`.
> bash's `read -d ''` reads a pipe one byte at a time (13 ms for 100 KB); `read -N` on bash
> 5.3 reads in blocks (3.2 ms for 100 KB).
> With `--setting-sources project` Claude Code does not see the user's `theme` and shows the
> theme picker at start; `"theme"` in the project's settings avoids it.

**CLAUDE.md, "A real session without the author"**, two sentences to add: the scratch
project's `settings.json` needs `"theme": "dark"`, and while `~/.claude/voice-off` exists the
scratch hooks need a stand-in home (`HOME=/tmp/... ` before each hook command), which must
not reach `claude` itself.

**docs/dev/facts.md**, "What the hooks say about subagents", measured 2026-12-07 (2.1.337):

> `continue: false` from a hook of an agent's step ends that agent and nothing else. The
> reason is kept in the agent's record (`hook_stopped_continuation`); the session is told
> the agent "completed", with its count of tool calls. The session is then woken as after
> any agent's end, by a `UserPromptSubmit` whose prompt is a `<task-notification>`.
> An agent asked for with `run_in_background: false` ran in the background all the same (seen once, haiku).
> A bare `sleep 25` by the session itself is refused by the shell tool; an agent's is not.
> After Esc in a turn, Claude Code's session file goes on saying `busy` while a background
> agent of the session runs; no hook reports the Esc.

**docs/dev/features.md**, where stopping a turn is described:

> An agent's step under the session's id is stopped by the stop file too, but leaves the
> file: the session's own next step takes it (`hooks/stop.sh`, 2026-12-07). Before, the
> agent's step took it, the hub said "Stopped", and the session ran on (seen in a lab
> session: it ran its next command 20 s after the key).

**docs/dev/features.md**, the fallback voice:

> `$CS_STATE/.tts.pid` holds the speaker's process number and, on a second line, when that
> process started. `tts_stop` stops only a process with both: the file outlives the speaker
> and a restart, and the number alone was once another program's (2026-12-07).

**TODO.md, step 2 (decide)**: the four questions of section 4, item 11, and found 13 (words
after Esc while an agent runs).

## 6. Not checked

- **A slip of mine at 07:15.** To see what `install.sh --mode-events` does after a refusal I
  ran the real `install.sh --no-models` six times in stand-in homes, without the stand-in
  `uv` the tests use. Each run made a real 500 MB Python environment in `/tmp`, which is
  memory on this machine (7.8 GB): for about a minute and a half it was 99% full. Nothing of
  yours was touched (stand-in `HOME`, `KOKORO_DIR`, run folder); the six folders are removed
  and the room is back. A test or push of another session in that minute may have failed for
  lack of room; I told all five in their inboxes. My own push in that minute passed.

- **`hub/server.py` against a hostile local client.** A body that is JSON but not an object,
  or a `Content-Length` that is not a number, ends that one request with a traceback in
  `hub.log`; the hub goes on. Only the owner can reach the socket, and the hooks always send
  objects, so I left it.
- **F10 on macOS**: the `ps -o lstart=` way was tried by hand on Linux only (same answer
  twice for a live process, nothing for a dead one). The tests take the `/proc` way.
- **F9 and F10 re-checked as an adversary** (06:05): both tests fail on the code before the
  fix; the hub's own stop and cancel tests pass with F9 on this branch (48) and on the merged
  tree (75). One thing F9 makes longer: while a stop file lies there every tool step of every
  session takes the slower way through `stop.sh` (one `jq`, about 1.5 ms), now until the
  session's own step and not only until its agent's.
- **F9 with several agents at once**, and with an agent the session waits for in the
  foreground: Claude Code 2.1.337 put every agent in the background, so I could not make the
  second; the first is reasoned, not run (section 4, item 11).
- **macOS and bash 3.2**: nothing was run there. `readlink -f` in `settings-lib.sh` is the
  same call `install.sh` already made.
- **The real hub under load**: every timing is against a silent hub of my own, never the
  author's. The 1-second limit of the hooks was tested with a stand-in that never answers.
- **`permission.sh` with the terminal answering first**, and **Esc while it waits**: covered
  by the existing tests in `tests/test_hub.py`, not run again by hand.
- **`install.sh` beyond `--hooks-only`** (the downloads, `uv`, the GPU part): only what the
  existing tests cover with stand-ins.
- **The VS Code extension** and anything it types.
- **A session idle for more than a day**: `listen.sh` and its hook both end at 86400 seconds,
  so such a session has no listener until its next prompt. Read, not waited for.
- **A test of the hub's failed once in the push hook, not one of mine.** The first push of the
  guard test (a commit that changes only `tests/test_hooks.py`) was refused at 01:51:
  `test_hub.ClaudeCodesOwnRecords.test_another_command_of_the_session_does_not_answer_the_question`
  (`tests/test_hub.py:2994`, 1 of 612). It starts real processes and reads the process list;
  the same code had passed the whole run one push earlier, and four other sessions were
  running tests. I did not touch that test: told to the hub session. The second push, of the
  same commit, passed every test at 01:53, so the guard test is on the branch (`e0180bd`).
- **How long the night's commits took**: every commit and push waits on one test lock shared
  by the five sessions (7 minutes or more each). The fixes were written and tested within the
  first 40 minutes and then committed one by one from a queue, the last at 01:53. Every commit
  named in section 2 is on the branch and pushed.

## 7. Cross-review of hub

Asked by the orchestrator at 05:25: try to break the six fixes on `night/hub`, above all
where they meet `stop.sh` and `listen.sh`. I read each one, merged both branches in a
scratch clone (only the two reports collide), and ran the real hooks against the merged hub.

**Merge both, or neither.** All 620 tests pass on the merged tree. The fix for spoken words
is in two halves, and each alone leaves a hole:

| Words for a session ... | hub branch alone | hooks branch alone | both |
|---|---|---|---|
| in its own turn, an agent beside it | the agent takes them | right | right |
| after its turn, the agent working on | right | wait until the agent has ended | right |
| left in its turn; the turn ends; the agent steps first | the agent takes them | wait | right |
| after its turn, no listener for a moment | the agent takes them | wait | right |

The probes are in `night-notes/cross-review-probes.md`, ready to become tests after the merge.

What I found, all written to `inbox/hub.md` with lines and how to reproduce:

1. **Words after Esc while an agent runs wait for the agent's end** (found 13). Neither half
   mends it. Measured in the lab; a test that fails on `night/hub` is in the inbox.
2. **The cancel key and agents** (F9, section 3): my half is fixed; four small things are
   left on the hub's side (section 4, item 11).
3. **The "open prompt" fix changes the cancel key a little.** A session making steps of its
   own while a request of its agent is held now stays "needs you", and the cancel key stops
   only a "working" session (`hub/talk.py:1296`). For those seconds the key no longer stops
   it. Small; perhaps meant.
4. **The recording fix narrows its gap, it does not close it**: each recording has a thread
   of its own and the words are still read from the shared transcriber, now microseconds
   after it returns. Closing it is in the voice session's file.

Read and found sound: the six-hours fix (a killed session's file does not count; a cleared
session's stand-in is still dropped), and the overlay lock (nothing it calls can call back
into it; the speech queue calls the hub outside its own lock).

**Since then (06:00 to 06:20)** the hub session has answered on its branch: it reads the Esc
from the session's own record (finding 1 fixed there, cb91fdd, 9df8eb1) and holds with a
test that an agent's notice does not call a stop off (d5a32eb), which F9 leans on. I merged
the two branches again at their newest commits (hooks bd34c61, hub 9d6e3f2): **all 631
tests pass**, and the four probes of the table pass. The hub session reviewed my branch the
same way; its five cases are F11 to F15.
