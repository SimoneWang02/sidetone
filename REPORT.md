State: working

# prompts-at-once: report

Branch `work/prompts-at-once`. Two decisions of `TODO.md` step 2: a background agent's prompt
shows "needs you" for as long as it is open, and a prompt is spoken at once unless you are
looking at its terminal.

Where I am (kept current, the PC crashes often): the plan below was made before the crash at
20:26 on 2026-12-07; nothing had been written then.

## Plan, in the order of the commits

1. "Needs you" from Claude Code's session file: while the file says `waiting`, `permission
   prompt`, the session shows "needs you", whatever else it reports; it ends when the file no
   longer says so. `hub/hub.py` (`reconcile`, `_apply`), `hub/permissions.py` (`_resolve`).
2. The editor says when its window loses the keyboard: `vscode/extension.js` 0.10.0, the hub's
   `/terminal` and `/editor`.
3. A prompt is said at once unless you are at its terminal: a setting with three choices.
4. "Say the Name When Asking": lines that need an answer start with the session's title.
5. A lab run with a haiku session, the adversary's pass, the proposed text.

## 1. Built

1. **"Needs you" for as long as Claude Code's file says a permission prompt is open.**
   `claude_sessions.asks` reads it (`waiting`, `permission prompt`). `Hub.reconcile` (once a
   second) notes such a session in `Hub._prompt_open` and shows "needs you"; `Hub._apply` keeps
   it so after every later event (`_prompt_stays`), which is what wiped it before; it ends in
   `reconcile` when the file no longer says so ("working", then the events take over).
   `Permissions.let_go` is what `server.py` calls at `permission_grace` in place of `abandon`:
   an agent's request stays "needs you" through the release (the file says `waiting` only a
   moment after the hook has returned), the session's own goes to "working" as before, unless
   the file says its prompt is still open. For `base.PROMPT_LAG` (2 s) after the hub answered a
   prompt or let one go, the file is not asked: it lags.
   Proof: `tests/test_prompts_at_once.py`, `AnAgentsPromptThatStaysOpen` (the lab's timeline of
   2026-12-07; on the old code the same steps gave "working" at the release, "working" when
   spoken to and "done" at the end of the turn, replayed by hand before the fix) and
   `TheSessionsOwnPrompt` (answered with the key it does not come back; a picker is not a
   prompt; a hub started with a prompt open shows it).

## 2. Pictures and numbers

None yet. No look changes: no pictures planned.

## 3. Choices I made

None yet (they also go to `~/personal/sidetone-work/questions/prompts-at-once.md`).

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

Not yet written.

## 5. Not checked, and notes for other sessions

Nothing yet.
