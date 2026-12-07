# Night report: hooks (branch `night/hooks`), 2026-12-07

Owner of: `hooks/`, `bin/sidetone`, `install.sh`, `uninstall.sh`, `hub/server.py`,
`tests/test_install.py`, and the new `tests/test_hooks.py`.

**In one breath.** The hooks are fast and never hang a session. The serious finds are at the
edges a first public user would meet, not on the author's machine: a shared computer without
`XDG_RUNTIME_DIR`, a checkout in a folder with a space, a private or linked `settings.json`.

Status of this file: being filled in as the night goes; the newest state is always pushed.

## 1. Found

Ranked by how much it would hurt a user.

| # | What goes wrong | Where | Fixed |
|---|---|---|---|
| 1 | On a machine with no `XDG_RUNTIME_DIR` the run folder is `/tmp/sidetone-UID`, a name any other user of the machine can create first. The hooks then believe whatever is in it: a stranger's socket can approve permission prompts and send "the user said by voice" text; a stranger's `steer` file is handed to Claude as context. | `hooks/lib.sh:5` | in progress |
| 2 | A checkout in a folder with a space (or `&`, `;`, `(`) in its path: every registered hook command is written unquoted, so the shell cannot run any of them (`/home/me/My: not found`, exit 127). | `install.sh:134` | not yet |
| 3 | `install.sh`, `uninstall.sh` and `sidetone mode-events on/off` write `settings.json` anew: a private file (0600, it may hold keys in `env`) becomes readable by everyone (0644), and a link into a dotfiles folder is replaced by a plain file, so the dotfiles copy silently stops being the one in use. | `install.sh:142-144`, `uninstall.sh:33-35`, `bin/sidetone:334-341, 349-355` | not yet |
| 4 | Two backups made in the same second have the same name, and the second overwrites the first. `install.sh --mode-events` makes two within about 50 ms: the backup of the user's original settings is then lost, replaced by one that already has the hooks. | `install.sh:132`, `bin/sidetone:335` | not yet |

How each was reproduced is under "Measured" and in the tests named under "Fixed".

## 2. Fixed

(none yet)

## 3. Measured

Taken with `python3 timeit.py N payload hook` (wall time of the whole process, median of 100 to
200 runs, load average about 4 from the other night sessions), against a silent hub of my own.

| Hook | Hub up | No hub |
|---|---|---|
| `display.sh`, batch without a tag | 3.7 ms | 3.6 ms |
| `display.sh`, batch with a tag | 9.5 ms | 21 ms (it speaks by itself) |
| `stop.sh` (before and after each tool) | 2.7 ms | 2.1 ms |
| `report.sh` | 8.6 ms (async) | 4.1 ms |
| `voice-reminder.sh` | 3.8 ms | the same |
| `speak.sh` (Stop) | 8.5 ms | 5.7 ms |
| `notify.sh` | 9.0 ms | 9.9 ms |
| `permission.sh` | holds, by design | 3.8 ms |

For scale: `bash -c :` alone is 0.7 ms, one `jq` 1.2 ms, one `curl` to the hub 3.5 ms.

A hub that is there but misbehaves (stand-in hub on the socket):

| Hub | `display.sh` with a tag | `speak.sh`, `notify.sh`, `report.sh` | `permission.sh` | `listen.sh` |
|---|---|---|---|---|
| accepts and never answers | 1.03 s, then speaks by itself | 1.01 s each | holds (Claude Code's own dialog still answers) | holds |
| answers 500 | 28 ms, speaks by itself | 10 to 16 ms | 12 ms, no output | asks again every 5 s |
| answers garbage | 30 ms, speaks by itself | 11 to 17 ms | 13 ms, no output | asks again every 5 s |
| socket file left by a dead hub | 27 ms, speaks by itself | 10 to 16 ms | 11 ms, no output | asks again every 5 s |

No hook waits more than one second on a broken hub; a batch without a tag never touches the hub.

## 4. For the author to decide

(to come)

## 5. Proposed text for TODO.md / features.md

(to come)

## 6. Not checked

(to come)
