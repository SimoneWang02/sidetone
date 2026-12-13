# Claude Code 2.1.339 to 2.1.346, for Sidetone (scout, 2026-12-13)

Installed: `claude --version` = 2.1.346 (versions on disk: 2.1.339, 340, 345, 346).
Last measured in `docs/dev/facts.md`: 2.1.337 (2026-12-07), and `rewakeSummary` seen on 2.1.345.
Night research of 2026-12-07 covered 2.1.325 to 2.1.337 (`git show night/research:night-notes/claude-code-changes.md`).

Sources: the public CHANGELOG.md (raw.githubusercontent.com/anthropics/claude-code/main,
fetched 2026-12-13 00:34, 1.62 MB; headings 2.1.346, 345, 341, 340, 339, 337: there is no
338, 342, 343 or 344), and the docs pages code.claude.com/docs/en/hooks.md and statusline.md
(fetched the same minute). Session files read in `~/.claude/sessions/*.json` (read-only).

## What touches Sidetone, most important first

1. **2.1.345 "Added `model` and `context_window.context_window_size` to what tool, permission
   and Stop hooks receive."** `hub/usage.py:29` fixes `WINDOW = 1_000_000` ("The record does
   not say it") and the arc counts against `context_window` (400K, `hub/base.py:396`). Now the
   Stop payload says the model's real window. A session on a 200K model would compact near
   its own limit while the arc reads half full or less. Not a bug for the author (every model
   they use is 1M); a mend for anyone else. The auto-compact window itself is still not in
   the hook payload (only the status line's `used_percentage` counts against it).
2. **`Interrupt` is now documented** (hooks.md, "Requires Claude Code v2.1.335 or later"):
   `source` is `user`, `session` ("Claude in another session stops the turn") or `system`
   (a hook, plugin, permission check or service, such as a `PermissionRequest` hook that sets
   `interrupt: true`); `reason` `stop`, `permission_denied`, `rewind`, `other`; `via`
   `terminal` or `client`. Output and exit code ignored (except `terminalSequence`); default
   timeout 30 s; not run while exiting or for Ctrl+Enter's queued messages. The doc's own
   example matches what the night of 12-07 saw live.
3. **2.1.339 "Fixed Stop hooks receiving an earlier turn's reply in `last_assistant_message`
   when a turn ended with no text."** On 2.1.338 and older, the hub's new "turn ends without
   its line" path (`hub/hub.py:412-418`) could find the previous turn's speak tag in that
   field, see it differ from `s.spoken` (reset at the next turn's start) and say the old line
   again. Fixed upstream; a reason for the version check to ask for 2.1.339 or later.
4. **2.1.345 "Fixed background hooks failing silently: you now see when one fails, and Claude
   gets the message of an `async` hook that exits with code 2."** Checked: every Sidetone hook
   ends with an explicit `exit 0` except `listen.sh`'s deliberate `exit 2` (asyncRewake), and
   `report.sh` (the only plain `async` one) exits 0 on every path. No break.
5. **2.1.339 "Changed permission prompts and questions to wait while you have an unsent
   message: send, clear or stash it (Ctrl+S) to answer."** The hub answers through the
   `PermissionRequest` hook, which does not go through the dialog. Not tried: what the
   terminal shows when the hub answers while a draft is in the prompt.
6. **2.1.341 "Changed key hints in dialogs to lower case, such as `enter to confirm`."**
   Nothing in `hub/`, `vscode/` or `hooks/` reads dialog text (grep). Lab scripts that
   `capture-pane` and look for "Enter to confirm" would need the lower case.
7. **2.1.345 "Improved automatic session titles: they now name the goal of the work."** Since
   2026-12-07 the hub says the title ("<title> is done", "Say the Name When Asking"), so the
   spoken names get better by themselves.
8. **2.1.339 "Removed option previews and the 'Chat about this' row from Claude's questions."**
   The hub's question answering does not use either (grep). "Type on any option to answer in
   your own words" (2.1.339) is a terminal feature only.
9. **2.1.341 "Changed demo mode and background sessions to ask for folder trust."** A `--bg`
   session in a folder never trusted now waits on a trust question before any hook runs. Not
   tried with Sidetone.
10. Smaller: 2.1.346 built-in commands no longer run twice when a new message interrupts a
    `UserPromptSubmit` hook (`voice-reminder.sh` is one, 10 s timeout); 2.1.346 Esc on
    `/compact` or a `!` command no longer makes Claude ignore the next message; 2.1.345
    `/release-notes` is now `/changelog`; 2.1.341 plan approval: typing while "Yes" is
    selected sends the words as feedback.

## Hook events that exist now (hooks.md, 2026-12-13)

SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse,
PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch,
Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop,
StopFailure, Interrupt, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged,
DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact,
PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.

Not named anywhere in `docs/dev/` before tonight: `DirectoryAdded`, `PostToolBatch`,
`TeammateIdle`, `PreCompact`, `PostCompact`. Of these only the compaction pair could matter
(a session compacting for a minute looks "working" with no words; see the proposals).

## Session files (`~/.claude/sessions/*.json`, 26 files read 2026-12-13 00:36)

Fields now: `asksForConvertedSkills`, `cwd`, `entrypoint` (`cli`), `kind` (`interactive`),
`messagingSocketPath`, `name`, `nameSince`, `nameSource`, `peerFeatures` (e.g.
`notify_idle`, `reply_across_default_dirs`, `artifact_yield`), `peerProtocol` (1), `pid`,
`pidDomain`, `procStart`, `sessionId`, `startedAt`, `status`, `statusUpdatedAt`, `updatedAt`,
`version`; sometimes `tmux` (a pane, e.g. `"swarm-hub:@1.%1"`, or null), `formerNames` (a list
of `{name, until, sessionId}`), `sessionSince`. Statuses seen: `busy` 16, `idle` 9, `shell` 1.
New to `docs/dev/facts.md`: `formerNames`, `sessionSince`, `peerFeatures`, `peerProtocol`,
`pidDomain`, `procStart`, `entrypoint`, `asksForConvertedSkills`; the `tmux` pane id.
The hub reads none of the new ones.
