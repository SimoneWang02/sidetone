# Night report: hooks (branch `night/hooks`), 2026-12-07

Owner of: `hooks/`, `bin/sidetone`, `install.sh`, `uninstall.sh`, `hub/server.py`,
`tests/test_install.py`, and the new `tests/test_hooks.py`.

**In one breath.** The hooks are fast and never hang a session, and hostile text in a payload
gets nowhere. The serious finds are at the edges a first public user would meet, not on the
author's machine: a shared computer without `XDG_RUNTIME_DIR`, a checkout in a folder with a
space, a private or linked `settings.json`. Eight bugs proven with a failing test and fixed, `display.sh` made 40% faster, and all five end-to-end steps passed on a real session.

Status of this file: filled in as the night goes; the newest state is always pushed.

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
| 10 | **Words spoken to a working session went to one of its agents instead.** An agent's hooks carry the session's id; its next step took the words left for the session's own next step, and the session never got them. Found and measured by the hub session (`inbox/hooks.md`, 00:50). | `hooks/stop.sh:27` | F8 |
| 11 | The same for the stop file: after the cancel key, an agent's next step removes it and is told to stop, while the session's own turn runs on and the hub shows "Stopped". Read from the script by the hub session, not measured. | `hooks/stop.sh:16` | no: section 4 |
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
   merged (macOS has no `XDG_RUNTIME_DIR`, so every Mac user is on the `/tmp` name). Left
   open on purpose: a run folder that is a *link* to a folder of ours is still accepted (a
   stranger could so choose which of our own folders the run files land in, nothing more).
   The cleaner end of it, for the author: with no `XDG_RUNTIME_DIR`, keep the run folder under
   the user's own state folder instead of `/tmp`. The hooks, `hub/base.py` and the VS Code
   extension must change together for that, so it is not tonight's.
2. **The mode-events secret is readable by other users of the machine.** `config.json` and
   `settings.json` are 0644 here, in folders that are 0755. With the secret another user can
   only set the mode shown for a session whose id they know, so it is small. Recommendation:
   `sidetone mode-events on` makes `config.json` 0600 (one `chmod`); leave `settings.json`
   to the user. Not done: it changes a file's permissions the author may have chosen.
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
   a read-only store such as home-manager's): install now stops with `cp`'s own error and
   changes nothing. Before F3 it "worked" by replacing the link with a file of its own, which
   the tool that owns the link then trips over. I think stopping is right; a sentence saying
   why would be kinder (a new message, so not built).
8. **`uninstall.sh` is not byte-for-byte.** It leaves the user's own hooks and every other
   key as they were, but `jq` rewrites the file (2-space indent), and an event the user had
   with an empty list (`"PreToolUse": []`) is dropped. The backup has the exact old file. I
   recommend leaving it.
9. **The research session's note for `bin/sidetone:81`**: `sidetone status` never says when
   there is no overlay. One more line of output, so reported, not built; I would add
   "overlay: not available here" when the hub has none.
11. **The cancel key while an agent works** (found 11). Today an agent's next step takes the
    stop file: the agent is told to stop, the session is not. Two ways to mend it, and they
    differ in what you would see: (a) an agent's step leaves the file alone, so the session
    stops at its own next step and the agent runs to its end; (b) an agent's step is told to
    stop but leaves the file, so the agent stops now and the session at its next step. I
    recommend (b): the key means "stop", and work you cannot see going on after it is the
    worse surprise. Not built: neither is measured on a real session yet, and it is a
    behaviour.
10. **The live hub restarted at 00:27:22** ("hub stopped", then started 2 s later, in the
   author's `hub.log`). I went through my own commands of that minute and found none that
   could reach it (every one ran under my own `CS_RUN`); a prompt was typed to "night-design"
   a minute earlier. Told here in case it was not meant.

## 5. Proposed text for TODO.md / features.md

**TODO.md, step 5 (what the first public version needs)**, new items:

- The hub refuses a run folder it does not own (the hooks already do, `hooks/lib.sh`); needed
  before the Mac branch is merged, where the run folder is always `/tmp/sidetone-UID`.
- `install.sh` checks for `column` (used by `sidetone status`), or status prints without it.
- `sidetone mode-events on` keeps its secret to the owner (`config.json` 0600).
- `sidetone status` says when there is no overlay (from the research session).

**TODO.md, done**: install from a folder with a space in its path; a private or linked
`settings.json` kept as it is; backups never overwritten; hooks refuse a stranger's run
folder; `display.sh` at 2.0 ms a batch.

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

> A run folder that exists and is not owned by the user is not believed (`hooks/lib.sh`): the
> hooks go on as with no hub. It matters only without `XDG_RUNTIME_DIR`, where the folder is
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

## 6. Not checked

- **`hub/server.py` against a hostile local client.** A body that is JSON but not an object,
  or a `Content-Length` that is not a number, ends that one request with a traceback in
  `hub.log`; the hub goes on. Only the owner can reach the socket, and the hooks always send
  objects, so I left it.
- **A stale `.tts.pid`** (`hooks/tts-lib.sh:9-13`): with no hub, `tts_stop` kills the process
  group whose number is in the file. If the machine reused that number for something else,
  that something is killed. Read, not reproduced (it needs a process id to come round again).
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
  running tests. I did not touch that test: told to the hub session, and the push tried again.
  If the last commit on the branch is the report and not the guard test, the second try
  failed too and the guard test is only in this worktree (commit `e0180bd`).
- **How long the night's commits took**: every commit and push waits on one test lock shared
  by the five sessions (7 minutes or more each). The fixes were written and tested within the
  first 40 minutes and then committed one by one from a queue; if a commit named in section 2
  is missing from the branch, the queue was cut off and the work is in this worktree.
