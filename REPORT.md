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

Nothing yet.

## 2. Pictures and numbers

None yet. No look changes: no pictures planned.

## 3. Choices I made

None yet (they also go to `~/personal/sidetone-work/questions/prompts-at-once.md`).

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

Not yet written.

## 5. Not checked, and notes for other sessions

Nothing yet.
