# Claude Code changes 2.1.325 -> 2.1.337 (for Sidetone)

Researched 2026-12-07. Installed: `claude --version` = 2.1.337. Last measured by the project: 2.1.335 (2026-12-03).
Notes written as each source is read.

## Source 1: raw CHANGELOG.md (fetched 2026-12-07, 1.56 MB)

The changelog DOES list 2.1.337 and 2.1.336 (sections at the top, then 2.1.335 ... 2.1.326, 2.1.325).
Note: there is no 2.1.324 heading (2.1.325 is followed by 2.1.323).

### 2.1.337 (relevant lines, quoted)

- "Added `built_in` to the MCP server details that hooks receive: Claude Desktop sets it on its own servers, some of which run commands or control the computer" -- new payload field, MCP-server details only; Sidetone does not read it.
- "Fixed the \"Claude is waiting for your input\" notification firing while a background subagent waits on its own command or monitor (anthropics/claude-code#98373)" -- the idle notification (Notification hook, idle type) fires less; Sidetone listens to `permission_prompt`/`elicitation_dialog` only, so no change unless it also uses idle_prompt.
- "Fixed voice dictation staying on while the external editor (Ctrl+G) was open or Claude Code was suspended (Ctrl+Z)" and "Fixed voice dictation falling back to English when the language setting includes a region, such as \"Português (Brasil)\"" -- built-in dictation exists and is being polished (competes with Sidetone's push-to-talk, not with its hooks).
- "Fixed read-only helper processes of the IDE extensions and the desktop app showing up as sessions in `/list-agents` and `claude agents` and accepting messages that nobody read" -- likely fewer ghost entries in the session registry; worth checking whether `~/.claude/sessions/*.json` no longer holds them (claude_sessions.py).
- "Fixed missing terminal titles with `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` set: each takes a model request, and `CLAUDE_CODE_DISABLE_TERMINAL_TITLE` stops them (anthropics/claude-code#106307)" -- session titles cost a model request; only matters if Sidetone reads the title.
- "Changed most warnings, errors and notices in the conversation to start with a ∷ mark, so they are easier to tell apart from Claude's replies" -- check whether these notices ever reach MessageDisplay (display.sh); if they do, they now start with ∷.
- "Fixed background sessions being restarted with \"Session not responding\" when they were only slow to start" / "Fixed a background session running a turn again after a restart when the turn had been cancelled before Claude's reply began" -- background sessions (`--bg`) more stable; a re-run turn would have spoken twice before.
- "Changed `←` to open agent view on the first press right after you empty the prompt or move through prompt history, instead of asking for a second press" -- Agent View key.
- "Fixed missing spend limit warnings, and the missing limit in `/usage`, for people who sign in to the Claude apps gateway of an Enterprise Admin Console organization" -- /usage, not the author's setup.
- "Fixed a press, typed text or pick on a mod's button, link, field or list being lost when a hook was still running and the mod redrew" -- mods only.
- "Improved plugins installed by `claude plugin install` in another terminal or by a SessionStart hook: an open session can now load them without `/reload-plugins`" -- matters for the future plugin release step.
- "Fixed `/loop` and other session-only scheduled tasks running twice after forking a session that is still open"
- "[VSCode] Fixed voice dictation leaving the microphone on after a quick stop and restart with SoX or arecord ..."
- No new hook event, no hook-type change, no timeout or exit-code change in 2.1.337.

### 2.1.336 (relevant lines, quoted)

- "Fixed a rare case where a session stopped answering prompts without showing an error (regression in 2.1.335)" -- a 2.1.335 bug the project may have met while measuring; gone in 2.1.336.
- "Fixed the status line's `used_percentage` and `remaining_percentage` to count against the auto-compact window, like `/context`; for the full window, use `total_input_tokens / context_window_size`" -- CHANGES MEANING of a status-line field; if usage.py or anything in Sidetone reads `used_percentage` from the status-line payload, numbers now run higher (auto-compact window, not full window).
- "Fixed a finished tool call running again when its permission answer was repeated in a session whose transcript is over 5 MB" -- permission answers (PermissionRequest path); a repeated answer could have re-run a tool in long sessions before.
- "Fixed a permission prompt from an in-process teammate staying open after the teammate was stopped"
- "Remote Control: Fixed `SessionStart` hook titles not showing on claude.ai and mobile for new `claude remote-control` sessions" -- SessionStart hooks can set a session title (feature predates this range; see the docs check below).
- "Fixed a background session repeating work after a restart: a turn you stopped with Esc, a prompt you took back with Esc, or a turn that ended on purpose, such as a `/goal` at its Stop-hook limit" -- background sessions no longer replay a turn (would have meant a second spoken summary).
- "Fixed Stop not ending a turn while Claude was still loading some built-in skills" -- user Stop/Esc, relevant to Sidetone's stop (it types Escape via VS Code / stop.sh path).
- "Fixed a plugin's hooks sometimes being dropped after `/reload-plugins`" -- matters once Sidetone ships as a plugin.
- "Remote Control: Fixed `/btw` side questions from a connected app getting no answer until a turn had finished, such as after `--resume` or `/clear`"
- "Fixed errors, `/voice`, the notice by the prompt and `claude agents` wrongly suggesting `/login` in organizations managed in Anthropic's Enterprise Admin Console" -- `/voice` exists (built-in dictation).
- "Fixed managed settings' OpenTelemetry metric temporality being ignored when Anthropic's Enterprise Admin Console sets the telemetry collector" and "Fixed managed `OTEL_RESOURCE_INCLUDE_HOST=0` being ignored in some sessions started by the Claude desktop app" -- OTel, managed settings only; not Sidetone's mode-events port.
- "Fixed `claude -p --resume` and `--continue` failing when the session's saved name in its file isn't text" -- session name field in the session file can be non-text; a reader of names should be defensive.
- "Added hooks and a status line to the settings that Claude Code applies from an organization managed in Anthropic's Enterprise Admin Console" -- enterprise only.
- "[VSCode] Changed voice dictation to be unavailable while `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` is set"
- "[VSCode] Improved screen reader support: \"Ready for your input.\" no longer cuts off Claude's last reply in VoiceOver ..."
- No new hook event, no hook-type change, no timeout or exit-code change in 2.1.336.

### 2.1.326 - 2.1.335: hook lines (grep of the changelog, quoted with version)

Most important for Sidetone:
- 2.1.335: "Added an `Interrupt` hook event that fires when a turn is interrupted and says whether a person, another session or the system stopped it" -- NEW EVENT. Sidetone today learns of an interrupted turn only indirectly (no Stop on Esc). Could end the "speaking"/"working" state and drop queued speech of a stopped session; also tells whether Sidetone's own stop ("another session"? or "a person") caused it.
- 2.1.333: "Fixed an `asyncRewake` hook that keeps exiting quickly with code 2 waking Claude in an endless loop; wakes now stop after 8 in a row (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it)" -- DIRECTLY touches listen.sh (asyncRewake, exit 2). Normal use (one wake per spoken follow-up) is far from 8 in a row, but 8+ quick follow-ups in a row without a user turn between would now be capped. Check whether the counter resets on a normal turn.
- 2.1.331: "Fixed Stop hooks that read the transcript missing the last reply in Claude Desktop; SubagentStop hooks now wait for it too" -- speak.sh reads the last reply at Stop; Desktop only, but SubagentStop now waits too.
- 2.1.329: "Changed Stop and SubagentStop hooks to list a Monitor's script as `monitor`, not `shell`, in `background_tasks`" -- Stop/SubagentStop payloads carry a `background_tasks` list (could tell Sidetone "turn ended but work still running").
- 2.1.329: "Fixed `/rename` and `UserPromptSubmit` hook titles in `claude remote-control` sessions not showing on claude.ai and mobile" and 2.1.336 "Remote Control: Fixed `SessionStart` hook titles ..." -- SessionStart and UserPromptSubmit hooks can set a session title (output field; see docs).
- 2.1.334: "Fixed teammates and TaskCompleted hooks getting a task's old subject or description when the same update changes it" -- TaskCompleted payload now current.
- 2.1.334: "Fixed a plugin's SessionStart hook being skipped in terminal and background sessions when the plugin finished loading after the session started; a mod on that event can now hear it twice" -- matters for the plugin release (report.sh --start starts the hub).
- 2.1.332: "Added a `PreSkillShellCommand` hook event that can refuse a skill or command's inline shell commands as it loads; on 2.1.331 and older, a settings file naming it opens a dialog at start" -- not needed by Sidetone; note the warning: naming a NEW event in settings breaks older versions with a dialog (same would apply to `Interrupt` on < 2.1.335).
- 2.1.331: "Fixed PermissionRequest hooks not saving `Skill(name:*)` allow rules outside local settings"; "Changed what a `PermissionDenied` hook's `retry: true` tells Claude: make the refused call again only if you asked for that call" -- a `PermissionDenied` event exists (not used by Sidetone).
- 2.1.328: "Changed managed `PostToolUse` hooks to no longer fire for calls refused before they ran: no log entry, rewrite, block or stop there; `PostToolBatch` gets most, not marked as refused" -- managed hooks only; `PostToolBatch` event exists.
- 2.1.328: "Added `\"onFailure\": \"block\"` for `mcp_tool` hooks, as for command and HTTP hooks: a hook whose call fails blocks the action" -- hook types now include command, HTTP, `mcp_tool` (and prompt/agent); `onFailure` option exists. Sidetone's hooks fail open by default, which is what it wants.
- 2.1.328: "Fixed agent hooks running past their timeout while compacting after a request was refused as too large"; 2.1.330: "Changed prompt hooks to accept model aliases such as `haiku` or `sonnet` in their `model` field" -- prompt/agent hooks still exist; irrelevant to Sidetone.
- 2.1.327: "Fixed failing hooks showing nothing: SubagentStop in background agents, SessionEnd at `/clear` and `/resume`, and CwdChanged and FileChanged in fullscreen" and "Fixed a Stop hook that failed to run being shown as having reported a problem" -- a failing Sidetone hook is now more visible to the user.
- 2.1.326: "Improved hook failures, blocks and timeouts in the transcript: failures are now red instead of grey, a hook that stops Claude is yellow, and the reason is shown under them" -- stop.sh ending a turn will show in yellow with its reason.
- 2.1.326: "Changed a hook's `\"decision\": \"block\"` to hold in more cases, so a hook that always prints one may start blocking calls" -- check stop.sh / permission.sh never print `decision: block` except when meant.
- 2.1.326: "Changed HTTP hooks to ignore `Content-Length` and `Transfer-Encoding` in their `headers` setting; the request's length comes from its body"; "Changed how `allowedHttpHookUrls` and `httpHookAllowedEnvVars` apply to hooks from managed settings" -- HTTP hooks exist and are maintained, but they POST over TCP URLs; Sidetone's hub listens on a Unix socket only, so they don't fit without a port.
- 2.1.326: "Improved how a PreToolUse hook's `updatedInput` is kept when more than one hook answers a tool call"; "Improved the error when a PreToolUse hook exits 127, saying its check may not have run"
- 2.1.335: "Changed Read's PDF page images: hooks and scripts should read them while the call and the `PostToolUse` hooks it waits for run, not later" -- irrelevant.
- Nothing found in 2.1.325-2.1.337 about `MessageDisplay`, `displayContent`, `last_assistant_message`, `permission_mode`, `transcript_path`, `StopFailure`, `TaskCreated`, `SubagentStart`, or hook timeouts in general (beyond the agent-hook fix).

### 2.1.325 - 2.1.335: voice, status line, telemetry, background sessions, /btw, /usage (quoted)

Built-in voice dictation (competes with Sidetone push-to-talk; no built-in TTS found):
- 2.1.334: "Fixed hold-to-talk voice dictation losing the last words when Space was pressed or held again while \"Transcribing…\" was showing"
- 2.1.332: "Changed tap-mode voice dictation to keep the microphone on until 60 seconds without new words or 10 minutes, up from 15 seconds and 2 minutes, then keep the text unsent; the next tap adds to it"
- 2.1.332: "Changed tap-mode voice dictation to stop when you send the prompt, and to stop and say why when you edit it, a panel covers it, or the connection or a separate recorder program is lost"
- 2.1.333: "Fixed tap-mode and auto-submit dictation in `!` mode running your words as a shell command as soon as they were transcribed"
- 2.1.325: "Fixed `/voice` saying voice mode changed when managed settings, `--settings`, or the project's `.claude/settings.json` ... kept it as it was; it now says what holds it"
  -> built-in dictation now has hold-to-talk (Space), tap mode and auto-submit; still speech-to-text only, cloud-based (unavailable with nonessential traffic off in VS Code, per 2.1.336). Nothing in this range adds spoken output (TTS).

Status line / context:
- 2.1.336 (above): `used_percentage`/`remaining_percentage` now against the auto-compact window.
- 2.1.334: "Changed auto-compact's per-model auto setting to near 400K on most current 1M models, `-p` and SDK runs too (rolling out; on now with third-party providers or telemetry off); see `/autocompact`" -- context "fullness" for Sidetone's usage.py: on 1M models auto-compact now near 400K, so a percent of the full 1M window understates how close compaction is.
- 2.1.326: "Fixed a custom status line keeping its old width, folder and session name after a terminal resize, `/cd` or `/rename` (anthropics/claude-code#107291)" -- status-line payload carries the session name.
- 2.1.329: "Fixed a status line script that prints without end freezing the prompt and using gigabytes of memory"

Telemetry (Sidetone's opt-in mode-events port reads OTel for permission modes):
- 2.1.332: "Added an OpenTelemetry `assistant_response` event for text Claude sends through SendUserMessage or Cowork's message tool, when response logging is on"
- 2.1.332: "Changed the default OpenTelemetry `service.name` of desktop Code tab sessions to `claude-code-desktop`; update filters keyed on `claude-code`, or set `OTEL_SERVICE_NAME` to keep the old name" -- if the mode-events receiver filters on `service.name == claude-code`, Desktop Code-tab sessions now differ (terminal sessions unaffected).
- 2.1.325: "Fixed a missing OpenTelemetry `user_prompt` event for a message sent while tool calls run. The event has `delivery.mode: \"mid_turn\"` and the running turn's `prompt.id`"
- 2.1.333: "Added the ability for any mod to send its own records to your OpenTelemetry collector, as `claude_code.plugin_event`"
- No OTel change found about permission-mode events in this range.

Sessions / background / agent view:
- 2.1.334: "Fixed a background session's status being undone by a `/clear` or `/cd` saved at the same moment" -- session status records (likely what `~/.claude/sessions/*.json` holds) were sometimes overwritten.
- 2.1.334: "Fixed an agents view row going back to \"needs input\" when a suggested reply was saved while its question was being answered"
- 2.1.333: "Fixed idle background sessions woken by a finished task never being retired, which left their processes running for days"
- 2.1.335: "Fixed `/background` leaving its own command in the conversation that the background session continues"
- 2.1.326: "Fixed Program Status Protocol (OSC 7501) terminals showing a finished turn after idle compaction, or no status for background sessions opened with `claude agents`, `claude attach` or `--resume`" -- Claude Code reports turn status to terminals via OSC 7501; a possible signal for Sidetone's terminal tinting (not checked further).
- 2.1.326: "Changed agent view so that quitting with Ctrl+C twice, Ctrl+D twice or `/exit` after pressing `←` in an empty conversation ends that session, instead of leaving it running for 5 minutes"
- 2.1.327: "Changed prompt history to leave out most launch prompts of sessions that another Claude Code session started, such as `claude --bg` run by Claude"

Mods (a JS plugin API that is growing fast; an alternative to bash hooks for some of Sidetone's needs):
- 2.1.333: "Added a `session.state` event for mods (busy, waiting, idle), with `state` on `$.session.info()`; existing `*` and `session.*` hooks start hearing it"
- 2.1.333: "Added read-only `$.state` values for mods under `plugin: \"engine\"`: the permission mode and rules, MCP servers and terminal focus" -- permission mode readable from a mod (Sidetone gets it from OTel today).
- 2.1.336: "Added for mods: `$.process.open` to hold a long-lived child process ..."

/btw and /usage:
- 2.1.326: "Fixed `/btw` showing only a lead-in such as \"Let me check that file.\" with no notice when the model tried to use a tool (anthropics/claude-code#90314)"
- 2.1.333: "Fixed background requests such as prompt suggestions, `/btw` and `/recap` sometimes consulting the advisor on Opus 4.8, Sonnet 5.5 and later models"
- 2.1.326: "Changed `/usage` in fullscreen mode to show plan limit bars before session cost for subscribers; `/cost` still starts with cost" -- if Sidetone's usage reader parses `/usage` screen text, the order changed in fullscreen.
- 2.1.335: "Improved `/usage` for screen readers: each limit's percentage is now read once, not twice"

Titles / transcripts (quoted):
- 2.1.333: "Changed the terminal progress bar, now following the tab's busy status, `/radio`, spinner tips and the tab title's busy mark into built-in plugins you can turn off in `/plugin`" -- the tab title's busy mark and progress bar are now plugins a user can turn off; relevant if Sidetone's terminal tinting or VS Code focus ever reads the tab title.
- 2.1.334: "Fixed `claude -p --resume` failing with no message for a session title that contains a colon"
- 2.1.326: "Improved dialogs, panels and the transcript: errors, warnings and confirmations in many dialogs start with ✘, ⚠ or ✔ ..." (with 2.1.337's ∷ mark: notices are being visually marked; check none of it reaches MessageDisplay).
- Nothing found about the format of `~/.claude/sessions/*.json` itself (no field added/removed is named in the changelog).

## Source 2: hooks reference, https://code.claude.com/docs/en/hooks.md (fetched 2026-12-07, 300 KB)

- The event table lists: SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse, PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch, Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop, StopFailure, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact, PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.
- The `Interrupt` event that the 2.1.335 changelog announces is NOT in the hooks reference (no section, no input schema): grep for `Interrupt` finds nothing. Its payload is undocumented as of today.
- All events Sidetone uses are still listed; none is marked removed or deprecated.

- Common input fields now documented: `session_id`, `prompt_id` (UUID of the prompt being processed; "Matches the `prompt.id` attribute on OpenTelemetry events ... Absent until the first user input"), `transcript_path`, `cwd`, `scratchpad_dir` ("Requires Claude Code v2.1.257 or later"), `permission_mode` ("The mode labeled **Manual** arrives as `\"default\"`, never as `\"manual\"`"; "Not all events receive this field"), `effort` (`{level}`; on PreToolUse, PostToolUse, Stop, SubagentStop and other tool-context events), `hook_event_name`, plus `agent_id`/`agent_type` in subagents. -- `prompt_id` would let Sidetone's mode-events (OTel) receiver join telemetry with hook calls per prompt; version it appeared is not in the 2.1.325+ changelog (older).
- Docs: "Hooks that need the final assistant text of the current turn should use `last_assistant_message` on Stop and SubagentStop instead of reading the transcript" (transcript "written asynchronously and may lag").
- MessageDisplay is unchanged in shape: input `turn_id`, `message_id` (not the API msg id), `index`, `final`, `delta` (whole lines except the final batch; final delta may be empty), output `hookSpecificOutput.displayContent`. "The default timeout for this event is 10 seconds"; on failure/timeout the original text shows. "MessageDisplay doesn't support matchers". In `-p`/SDK runs it runs once per message with the full text. No change found in 2.1.325-2.1.337.
- Docs example shows command hooks with an `"args": []` field next to `"command"` (exec form); not something Sidetone needs.

- Command hook fields: `command`, `args` (exec form, no shell), `async`, `asyncRewake` ("runs in the background and wakes Claude on exit code 2. The hook's stderr, or stdout if stderr is empty, is shown to Claude as a system reminder"), `shell`, `onFailure` (v2.1.295+). HTTP hook fields: `url`, `headers`, `allowedEnvVars`, `onFailure`; POST with `Content-Type: application/json`. No Unix-socket option for HTTP hooks (grep for unix/socket finds nothing) -- Sidetone's socket-only hub cannot be an HTTP-hook target without a TCP port, which the project rejected on purpose.
- Timeouts: "Once an async hook is running in the background, Claude Code doesn't enforce `timeout` on it. Claude Code still enforces `timeout` on a hook you run with `asyncRewake`." -- Sidetone's `hooks/settings-snippet.json` already gives listen.sh `"timeout": 86400` on SessionStart, UserPromptSubmit and Stop, so fine; but a listener older than 24 h is cut off.
- "Async hooks can't block ... `async` ... This field is only available on `type: \"command\"` hooks." Async hook results are delivered next turn; "Exception: an `asyncRewake` hook that exits with code 2 wakes Claude immediately even when the session is idle."
- Failure rules: "Exit code other than 0 or 2: counts for a command hook even if it printed JSON that allows the action ... To return a JSON decision, exit 0". `onFailure` "has no effect" on Stop/SubagentStop/TaskCompleted/TeammateIdle and on async/asyncRewake hooks.
- Background processes from a hook: "If you don't redirect them, a hook that isn't async takes up to 10 seconds to finish after its own process exits." and "If your script prints an allow, then starts a background process without redirecting that process's stdout and stderr, Claude Code blocks the tool call. The hook error includes `stdio went quiet` and `refusing to honor the suspect capture`." -- relevant if any SYNC Sidetone hook (display.sh, permission.sh, stop.sh) can start the hub; the hub must be started with stdout/stderr redirected (report.sh --start is async, so it is the safe place).
- Stop input: `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons` ("let hooks distinguish \"session is done\" from \"session is paused waiting for background work to wake it back up\""). Stop "Does not run if the stoppage occurred due to a user interrupt."
- The cap: "Claude Code applies an 8-consecutive-continuation cap: after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of consecutive continuations resets each time Claude calls a tool. To raise the cap, set `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`." Combined with 2.1.333's asyncRewake line ("wakes now stop after 8 in a row"), RISK FOR SIDETONE: eight spoken follow-ups in a row that Claude answers without calling any tool (a voice conversation of questions) may hit the cap and the 9th wake be dropped. Whether a wake that delivers a follow-up counts, and whether a typed prompt resets it, is not documented: needs a test with a real session (asyncRewake exit 2 nine times, no tool calls).

- Notification types now documented (versions mostly older than this range): `permission_prompt`, `idle_prompt`, `auth_success`, `auth_storage_failure`, `elicitation_dialog`, `elicitation_url_dialog`, `elicitation_complete`, `elicitation_response`, `agent_needs_input` ("A background session starts waiting on your input while agent view is open in a terminal"), `agent_completed` ("A background session finishes or fails. Fires only while agent view is open"), `quota_auto_resume_fired` / `_stale` / `_disabled` (usage-limit pause and resume, v2.1.234+), `plugin_notification`. Input: `message`, optional `title`, `notification_type`. -- `quota_auto_resume_*` could be spoken by Sidetone ("limit reset, carrying on"); `agent_*` only with agent view open.
- In SDK-hosted sessions (VS Code extension, Desktop) `permission_prompt` "fires about six seconds after Claude asks for permission" and "If you or a PermissionRequest hook answer sooner, Claude Code doesn't run `permission_prompt`."
- Titles: SessionStart and UserPromptSubmit receive `session_title` ("present when one is set, for example with `--name`, `/rename`, a hook's `sessionTitle` output"; a generated title "doesn't appear in `session_title`"); both can return `sessionTitle` to set it. -- Sidetone could read the user's own session name as the spoken label, or set one; not new in this range (only Remote Control display fixes in 2.1.329/2.1.336).
- `terminalSequence` JSON output: "Restricted to OSC `0`/`1`/`2`/`9`/`99`/`777` and BEL" -- a hook may set the window title or raise a desktop notification through Claude Code, but not colors (no OSC 4/10/11), so Sidetone's terminal tinting cannot go through it.

## Source 3: local `~/.claude/sessions/*.json` on 2.1.337 (read-only look, no changelog backing)

A live 2.1.337 file holds: `pid`, `sessionId`, `cwd`, `startedAt`, `procStart`, `version`, `peerProtocol` (1), `peerFeatures` (e.g. `notify_idle`, `reply_across_default_dirs`, `artifact_yield`), `kind` (`interactive`), `entrypoint` (`cli`), `pidDomain`, `asksForConvertedSkills`, `messagingSocketPath`, `name`, `nameSource` (seen: `auto`, `user`, `derived`), `nameSince`, `status` (seen now: `idle`, `busy`), `updatedAt`, `statusUpdatedAt`.
`docs/dev/facts.md` records `status`/`waitingFor`, `kind`, `messagingSocketPath`, but not `name`/`nameSource`/`nameSince`/`statusUpdatedAt`/`peerFeatures`. The changelog does not say when these appeared, so they are not claimed as 2.1.336/2.1.337 changes. `name` + `nameSource` could give Sidetone the user's own session name as its spoken label (`user` = set by /rename or --name, `auto`/`derived` = generated).

Other stop/steer lines (quoted):
- 2.1.333: "Fixed a queued message being sent without the interrupted tool's result when pressing Esc while a tool was running" -- Sidetone's stop (Escape via VS Code) followed by a spoken follow-up hit this case.
- 2.1.336: "Fixed a command continuing to run in the background after being reported as stopped when Stop or Esc came right after Send now"
- Whole changelog searched for built-in speech output (read aloud, text-to-speech, TTS, spoken): nothing; Claude Code still has dictation (speech in) only.

## Final summary (hand-back)

Sources: raw CHANGELOG.md (lists 2.1.337 and 2.1.336 in full; no 2.1.324 heading), https://code.claude.com/docs/en/hooks.md, https://code.claude.com/docs/en/claude-directory.md, and a read-only look at a local 2.1.337 session file. 3 web fetches used.

Matters to Sidetone, most important first:
1. 2.1.333: "Fixed an `asyncRewake` hook that keeps exiting quickly with code 2 waking Claude in an endless loop; wakes now stop after 8 in a row (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it)". Docs: the cap counter "resets each time Claude calls a tool". Risk: 8+ spoken follow-ups answered without tool calls may stop waking the session. Untested; worth one test.
2. 2.1.335: "Added an `Interrupt` hook event that fires when a turn is interrupted and says whether a person, another session or the system stopped it". Stop does not fire on an interrupt, so this is the missing "turn stopped" signal. Not in the hooks reference yet (payload undocumented). Warning from 2.1.332: naming a new event in settings "on 2.1.331 and older ... opens a dialog at start", so adding it would need a version floor.
3. 2.1.336: "Fixed the status line's `used_percentage` and `remaining_percentage` to count against the auto-compact window, like `/context`; for the full window, use `total_input_tokens / context_window_size`" plus 2.1.334: "Changed auto-compact's per-model auto setting to near 400K on most current 1M models". Matters if usage.py's context figure uses either.
4. 2.1.336: "Fixed a rare case where a session stopped answering prompts without showing an error (regression in 2.1.335)". The last version the project measured had this bug.
5. 2.1.337: "Fixed the \"Claude is waiting for your input\" notification firing while a background subagent waits on its own command or monitor (anthropics/claude-code#98373)". Only `idle_prompt`; Sidetone does not match it.
6. 2.1.337: "Changed most warnings, errors and notices in the conversation to start with a ∷ mark". Only matters if such notices reach MessageDisplay (docs say it gets "assistant message text only").
7. 2.1.336: "Fixed a finished tool call running again when its permission answer was repeated in a session whose transcript is over 5 MB". This is the permission-answer path.
8. 2.1.336 ("Fixed a background session repeating work after a restart: a turn you stopped with Esc ...") and 2.1.337 ("Fixed a background session running a turn again after a restart when the turn had been cancelled before Claude's reply began"): a replayed turn would have been spoken twice.
9. 2.1.337: "Fixed read-only helper processes of the IDE extensions and the desktop app showing up as sessions in `/list-agents` and `claude agents` ..." Possibly fewer ghost sessions.
10. 2.1.332: "Changed the default OpenTelemetry `service.name` of desktop Code tab sessions to `claude-code-desktop`". Matters only if the mode-events receiver filters on service.name.
11. 2.1.326: "Changed a hook's `\"decision\": \"block\"` to hold in more cases". Check that stop.sh and permission.sh only print it when they mean it.

Not changed: MessageDisplay (same fields, `displayContent`, 10 s default timeout), `last_assistant_message`, `permission_mode`, `transcript_path`, StopFailure, TaskCreated, SubagentStart, async. HTTP hooks exist (url/headers/allowedEnvVars/onFailure) but only POST to a URL, with no Unix-socket option. asyncRewake hooks still have their `timeout` enforced (listen.sh has 86400).
Could not find: the `Interrupt` payload; any changelog note on `~/.claude/sessions/*.json` fields (local file shows `name`/`nameSource`/`statusUpdatedAt`, which facts.md does not record, date of introduction unknown); any built-in TTS.
