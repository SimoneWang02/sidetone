# Night report: hub (branch `night/hub`), 2026-12-07

**Read this first.** Five bugs are fixed, each with a test that fails without the fix. The worst
one: words you spoke to a session could go to its background agent instead of the session.
**Nothing is pushed**: auto mode refused `git push` ("Sensitive Information Leakage") at 00:49,
and by the night's rules I did not look for a way around it. The commits are on the local
branch `night/hub` of the shared repository. `git push -u origin night/hub` from that worktree
sends them.

## 1. Found

Ranked by how much it would hurt a user.

1. **Words spoken to a session went to its background agent instead.** Fixed on the hub's side.
   `hub/talk.py` (`_deliver`, `_in_turn`), `hub/hub.py` (`_apply`), `hub/state.py`
   (`Session.resting`). An agent in the background reports its steps under its session's id, so
   the session shows as working after its own turn has ended. Words said to it then were held
   back as for a busy session and left for "its next step" (`$CS_RUN/steer`). The next step was
   the agent's, and `hooks/stop.sh` handed the words to the agent. The session never got them,
   and `hub.log` said "read by the session after a step".
   Reproduce (done in a lab: Claude Code 2.1.337, haiku, a hub of its own): a session starts a
   background agent that runs `sleep 10` a few times; once the session has said its line,
   `sidetone follow-up -s NAME "pineapple seven"`. Old code: "queued", then the agent's record
   has the words and the session writes "You haven't sent me anything". New code: the session
   is woken 0.15 s after the words. The row looks as before ("working", the agent's step).
   Still open, in `inbox/hooks.md`: `hooks/stop.sh:27` takes the words on any step under the
   session's id, so a session in a turn of its own with an agent beside it can still lose them
   to the agent; `hooks/stop.sh:16` does the same with the cancel key's stop file.
   Still open in the hub, not built for want of usage: the same when the agent's first sign is
   a permission request or a "needs your input" notice instead of a step, or when its request
   was open as the session's turn ended. Then `Session.resting` is not set and words wait as
   before. Three places would set it: `Permissions.request_permission` (an agent's request for
   a session that is not in a turn), the `Notification` branch of `Hub._apply` (same), and the
   `asking` lines of its `Stop` branch.

2. **The overlay could be left showing an older state for good.** Fixed. `hub/hub.py`
   (`publish`, `_feed_overlay`). Every event, every line that starts or ends, and the
   once-a-second look each send the overlay the sessions "if they changed", each from its own
   thread. Two at once worked the rows out one after the other, then sent them in either
   order. When the older rows went last they stayed: the hub compared against what it had last
   worked out, not what it had last sent, so the next looks found nothing new. A session that
   was done could keep its "working" light until something else changed.
   Reproduce: `test_two_updates_at_once_cannot_leave_the_overlay_on_the_older_one` (it holds
   the first send back while a `Stop` comes in). In real use it needs two threads to cross
   within microseconds, so it is rare, and it looks like "the light got stuck once".

3. **A session left open and quiet for six hours lost its place.** Fixed. `hub/state.py`
   (`Sessions.touch`). Such a session was dropped at any other session's next event, as one
   killed without a word. Still open, it came back at its next prompt as a new session: last
   in the bar, with another name and color (in the test, the name and color of the other
   session of the same project), its title gone, its mute forgotten. Now only a session Claude
   Code keeps no file for is dropped after six hours; one with a file goes when the file goes
   (`reconcile`), as before.
   Reproduce: `tests/test_long_day.py`.

4. **A prompt that was still open showed as "working".** Fixed. `hub/hub.py` (`_apply`). Tools
   called together report each on its own, and so do a session's agents. A step of another
   tool or of an agent, or the asking call's own `PreToolUse` arriving after its prompt, set
   the session to "working" while its request was still on screen and unanswered.
   Reproduce: `test_another_step_does_not_hide_a_prompt_that_is_still_open`.

5. **A second recording could lend its words to the first one's session.** Fixed (found by the
   voice session). `hub/talk.py` (`_transcribe`). A session gets the words as the transcriber
   marked them (unsure ones with "(?)"), and those were read from the shared transcriber only
   after the recording had been logged and kept on disk. A second recording written down in
   that moment replaced them, and the first session got the second one's words. Very rare.
   Reproduce: `tests/test_talk_order.py` (it changes the words while the recording is kept).

6. **Not fixed, small: the end key's second press can be lost.** `hub/talk.py:354`
   (`end_session_key`): `next(e for e in self.editors if ... and not e.wake.is_set())` finds no
   editor when the only one has just been woken for something else (the wheel bringing its
   terminal up, the mode key), or is between two requests. Then the press does nothing: in the
   first case the question is dropped and `hub.log` has "overlay message hotkey failed:
   StopIteration"; in the second the key is not claimed for that moment. The clear and mode
   keys keep what was asked for the editor's next request (`_clear_wanted`,
   `_editor_wanted`); the end key's `/exit` has no such place. The window is milliseconds, once
   every 25 seconds, so I did not build it.

7. **Not fixed, to decide: the cancel key during "Clear X?" or "End X?"** does not take the
   question away. If the session in focus is working it stops that session's turn instead
   (`Talk.cancel` never looks at `_clear_armed` or `_end_armed`). See section 4.

8. **Not fixed, small: a question the number keys cannot answer loses its words.**
   `hub/hub.py` (`_apply`, `s.asking = ""`): any `PostToolUse`, also of another tool or of an
   agent, clears what the hub would say for the session's own open dialog, so "I need your
   input" is said in place of the question. Only for an `AskUserQuestion` that is not two to
   four options per question, which today's Claude Code does not send.

9. **Brief item 6, the `shell` lead: already fixed** on 2026-11-30 (commit 400ebf4,
   `claude_sessions.AT_PROMPT`), for the clear key and for the interrupted turn. I checked the
   second with a probe (a turn, the file says `shell`, `reconcile`: "idle", "interrupted").
   The note in TODO.md is out of date (section 5).

## 2. Fixed

Each test was run without its fix and failed, then with it and passed. All 513 tests of
`test_hub.py`, `test_long_day.py`, `test_characters.py` and `test_session_keys.py` pass with
the first four fixes together (105 s on tonight's crowded machine); the fifth has its own
file and touches two lines.

| Commit | Finding | The test that proves it |
|---|---|---|
| 3bd95d3 "Words for a session whose agent works on after its turn go to it at once" | 1 | `test_hub.py`: `test_words_for_a_session_whose_agent_works_on_after_its_turn_go_to_it_at_once` |
| 79b65ad "A prompt that is still open keeps the session at "needs you"" | 4 | `test_hub.py`: `test_another_step_does_not_hide_a_prompt_that_is_still_open` |
| "A session left open and quiet for hours keeps its place" | 3 | `test_long_day.py` (new file, two tests) |
| "Two updates at once cannot leave the overlay on the older one" | 2 | `test_hub.py`: `test_two_updates_at_once_cannot_leave_the_overlay_on_the_older_one` |
| "A recording written down meanwhile does not lend its words to the one before" | 5 | `test_talk_order.py` (new file) |

If a commit named here is missing from `git log night/hub`, it was still waiting in the commit
hook's queue when the usage ran out: the change is then in the worktree, uncommitted.

## 3. Measured

- **Claude Code's own session file says `busy` for as long as a background agent of the
  session runs**, also after the session's turn has ended and it sits at its prompt (2.1.337,
  haiku lab, polled twice a second: `busy` from the prompt at 00:33:01 to 00:33:32; the turn
  ended at 00:33:03, the agent at 00:33:30). So `reconcile` never took such a session for
  interrupted, and its row has always said "working" with the agent's step.
- **A session at its prompt with a background agent running takes spoken words at once**:
  listener woken 00:35:11.01, `UserPromptSubmit` ("Stop hook feedback") 00:35:11.16, its reply
  two seconds later, the agent still in `sleep`.
- **Order of events for one background agent**: `PreToolUse` Agent, then `PostToolUse` Agent
  and `SubagentStart` within 60 ms (those two in either order), `Stop` a second later with the
  agent in `background_tasks`, the agent's first `PreToolUse` 0.15 to 0.6 s after that `Stop`.
  About 1 s after every `Stop`, a `SubagentStop` of Claude Code's own helper agent.
- **The hub's once-a-second upkeep** (`reconcile` and `publish`, a stand-in overlay, the real
  18 session files of tonight): 0.15 ms of processor with no session, 0.17 ms with 5, 0.22 ms
  with 20. That is 0.02 % of one core. Half of it is reading Claude Code's session files.
- **Memory**: the hub's own code with a silent engine is 39 MB. The live hub was 1.46 GB
  twenty minutes after its start and 2.2 GB at its peak, with 97 threads: that is the speech
  models, not the hub's state (the voice session's subject).
- **Counting a turn's tokens at every step** (`Hub._count_turn` calls `usage.turn` on each
  `PostToolUse`): it reads the record again from the turn's prompt, 4 ms per megabyte: 8 ms
  for this night session's own record (2.9 MB, one turn), 144 ms for 44 MB, 373 ms for the
  largest record on this machine (92 MB), if that were one turn. `usage.context` is 1 ms
  whatever the size. So a very long single turn (an unattended night) costs the hub more at
  each step, in a thread that shares the interpreter with the one answering `display.sh`.
  Not changed: no user-facing number to show for it yet. The way to do it: `usage.tally`
  already reads on from where it stopped; a turn's figure is the tally now minus the tally at
  its prompt.
- **What grows without bound**: `hub.log` (1.37 MB in 21 days, 65 KB a day) and `voice.log`
  (0.67 MB in 21 days) are never trimmed: about 35 MB a year together. `recordings/` with
  Keep My Recordings on: 373 MB so far. In the hub itself: `Session.agents` for a session's
  life (noted in the code as a shortcut), nothing else found (`history` is 100 lines,
  `_ended` is cleared after an hour, the per-terminal tables are as many as there are
  terminals). The run folder had 8 `listen.*` files for 17 listeners: none left behind.
- **The commit hook took minutes, not four seconds**: all sessions share one test lock
  (`.githooks/check.sh`) and every push runs all the tests under it (48 s alone, 105 s
  tonight). My first commit waited five minutes, the second longer.

## 4. For the author to decide

1. **What a session shows while only its background agent works.** Today: "working" with the
   agent's step. I kept that. But the session is at its prompt then, and several things still
   treat it as busy: the clear key says "Clears when it is done", the cancel key asks it to
   stop (and the stop file is then taken by the agent's next step), a side question counts as
   "mid-turn". Recommendation: keep "working" on the light for now; later give "agents at
   work, you can talk to it" a look of its own, and let the clear and cancel keys follow
   `Talk._in_turn` as the words now do.
2. **The cancel key while "Clear X?" or "End X?" is up.** Recommendation: it takes the question
   away and does nothing else. A key called cancel that stops a turn while a question is on
   screen is a surprise, and this is the same pair of questions you once found a bug between.
3. **A hub that starts in a run folder it does not own** (from the hooks session:
   `hub/hub.py` `main`, `os.makedirs(cfg.run, exist_ok=True)`). Only without
   `XDG_RUNTIME_DIR` (always on a Mac), where the folder is `/tmp/sidetone-UID` and another
   user of the machine can make it first, then put a socket of their own there. The hooks now
   refuse such a folder. Recommendation: the hub refuses too (log and exit when
   `os.stat(cfg.run).st_uid != os.getuid()`), before the first public version. Not built: it
   is a new refusal, and yours to agree.
4. **A line in `hub.log` when the overlay is not available** (from the research session:
   `hub/hub.py` `main`, `Overlay.available()` false leaves no trace). Recommendation: yes, one
   line, and `sidetone status` naming it. Not built: not a bug, a new line.
5. **Count a turn's tokens from the running tally** (section 3). Recommendation: do it when
   the hub is next worked on; it also removes a second way of reading the same record.

## 5. Proposed text for TODO.md / features.md

- TODO.md, step 1, "Ending shows its progress": take out "Found on the way, not looked at:
  Claude Code's session file now says `shell` ...". Fixed on 2026-11-30 (400ebf4), and
  `docs/dev/facts.md` already says so.
- TODO.md, step 1, new item: "Words for a session with a background agent (2026-12-07, night
  review): they go to the session at once (`Session.resting`, `Talk._in_turn`). **Not tried
  by the author.** Open beside it: `hooks/stop.sh` still hands words to an agent's step when
  the session is in a turn of its own; an agent that first shows by asking is not covered."
- TODO.md, step 2 (decide): the five questions of section 4.
- facts.md, "What the hooks say about subagents": the first three measurements of section 3.
- features.md, where spoken follow-ups are described: "Words for a session that only shows
  an agent's step after its own turn has ended go to it at once (`Session.resting`,
  `Talk._in_turn`, 2026-12-07). Before, they were left for the next step and the agent got
  them (seen in a lab session)."
- features.md, where the overlay's feed is described: "`publish` works the rows out and sends
  them as one step (`Hub._feeding`): two threads at once could send them in the wrong order,
  and the older rows stayed."
- features.md, sessions: "A session Claude Code still has a file for is never dropped for
  being quiet (`Sessions.touch`); `FORGET_AFTER` is only for one with no file."

## 6. Not checked

- **Brief item 3, permission requests never released**: read, not probed further. One doubt,
  not proven: two permission requests of one session open at once. Claude Code's notice says
  only that the session waits, the hub marks the oldest as confirmed, and the other is let go
  after `permission_grace` as "answered in the terminal" although it is only waiting its
  turn there. It would need a lab session with two calls that both ask.
- **Brief item 5, the keys together**: read through (clear, end, cancel, mute, new session,
  on a busy session, with the focus moving between two presses). Findings 6 and 7 came from
  it. Not driven through a real editor.
- **From the hooks session**: an event whose `transcript_path` holds a NUL raises `ValueError`
  in `Hub._count_turn` (`os.path.getsize`). Claude Code never sends one. Not done.
- `hub/usage.py` beyond its cost, `hub/demo.py`, `hub/stale.py`: read, nothing found.
  `tests/test_usage.py`, `test_stale.py`, `test_timing.py`: not touched.
- A hub restart in the middle of everything (dev only, by the rules).
- Everything after about 01:00: the shared usage window was at 62 % at 00:53.
