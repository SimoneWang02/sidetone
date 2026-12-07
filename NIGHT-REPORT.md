# Night report: hub (branch `night/hub`), 2026-12-07

**Read this first.** Six bugs are fixed, each with a test that fails without the fix. The worst
one: words you spoke to a session could go to its background agent instead of the session.
**Nothing is pushed**: auto mode refused `git push` ("Sensitive Information Leakage") at 00:49,
and by the night's rules I did not look for a way around it. The commits are on the local
branch `night/hub` of the shared repository. `git push -u origin night/hub` from that worktree
sends them. One bug is proven and left for you (finding 2): a background agent's permission
prompt can sit open for minutes while its session's light says "done".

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
   The same was true, and is fixed in a second commit, when the agent's first sign after the
   turn was its request for a permission, when that request was already open as the turn
   ended, or when only Claude Code's notice of it came after the turn. Checked in the lab with
   the prompt of the agent open on screen: the session took the words 0.03 s after they were
   sent and answered them; the prompt stayed up.
   The other half was the hooks session's: `hooks/stop.sh` took the words on any step under
   the session's id. Fixed on `night/hooks` ("Words spoken to a working session were handed
   to one of its agents"), so a session in a turn of its own with an agent beside it keeps
   its words too. The cancel key's stop file is taken the same way (`hooks/stop.sh:16`): not
   changed, it is in the hooks report for you to decide.

2. **Not fixed, proven: a background agent's permission prompt is open, and the light says
   "done" or "working".** `hub/server.py:201` (not mine), `hub/hub.py` (`_apply`). For an agent
   in the background Claude Code shows its prompt only once the hub's hook has returned
   (`docs/dev/facts.md`, measured 2026-11-22), so the hub holds the request for 9 s and lets
   go. From then on the hub has nothing that says a prompt is open, except Claude Code's one
   notice 15 s after the request ("I need your input"). Any later event of the session wipes
   that: a step of its own turn sets "working", the end of its turn sets "done".
   Seen in the lab (2.1.337): the agent asked at 01:18:18. Light "needs you" with the keys for
   9 s, then "working" for 6 s, then "needs you" from the notice. I spoke to the session at
   01:18:58; it answered, its turn ended at 01:19:00, and the light said "done" until I
   answered the prompt at 01:23:48. All that time Claude Code's own file for the session said
   `waiting`, `permission prompt`.
   Not built: the fix needs a new source for "needs you", and that is a behaviour for you to
   agree (section 4, question 1).

3. **The overlay could be left showing an older state for good.** Fixed. `hub/hub.py`
   (`publish`, `_feed_overlay`). Every event, every line that starts or ends, and the
   once-a-second look each send the overlay the sessions "if they changed", each from its own
   thread. Two at once worked the rows out one after the other, then sent them in either
   order. When the older rows went last they stayed: the hub compared against what it had last
   worked out, not what it had last sent, so the next looks found nothing new. A session that
   was done could keep its "working" light until something else changed.
   Reproduce: `test_two_updates_at_once_cannot_leave_the_overlay_on_the_older_one` (it holds
   the first send back while a `Stop` comes in). In real use it needs two threads to cross
   within microseconds, so it is rare, and it looks like "the light got stuck once".

4. **A session left open and quiet for six hours lost its place.** Fixed. `hub/state.py`
   (`Sessions.touch`). Such a session was dropped at any other session's next event, as one
   killed without a word. Still open, it came back at its next prompt as a new session: last
   in the bar, with another name and color (in the test, the name and color of the other
   session of the same project), its title gone, its mute forgotten. Now only a session Claude
   Code keeps no file for is dropped after six hours; one with a file goes when the file goes
   (`reconcile`), as before.
   Reproduce: `tests/test_long_day.py`.

5. **A prompt that was still open showed as "working".** Fixed. `hub/hub.py` (`_apply`). Tools
   called together report each on its own, and so do a session's agents. A step of another
   tool or of an agent, or the asking call's own `PreToolUse` arriving after its prompt, set
   the session to "working" while its request was still on screen and unanswered.
   Reproduce: `test_another_step_does_not_hide_a_prompt_that_is_still_open`.

6. **A second recording could lend its words to the first one's session.** Fixed (found by the
   voice session). `hub/talk.py` (`_transcribe`). A session gets the words as the transcriber
   marked them (unsure ones with "(?)"), and those were read from the shared transcriber only
   after the recording had been logged and kept on disk. A second recording written down in
   that moment replaced them, and the first session got the second one's words. Very rare.
   Reproduce: `tests/test_talk_order.py` (it changes the words while the recording is kept).

7. **Not fixed, small: the end key's second press can be lost.** `hub/talk.py:354`
   (`end_session_key`): `next(e for e in self.editors if ... and not e.wake.is_set())` finds no
   editor when the only one has just been woken for something else (the wheel bringing its
   terminal up, the mode key), or is between two requests. Then the press does nothing: in the
   first case the question is dropped and `hub.log` has "overlay message hotkey failed:
   StopIteration"; in the second the key is not claimed for that moment. The clear and mode
   keys keep what was asked for the editor's next request (`_clear_wanted`,
   `_editor_wanted`); the end key's `/exit` has no such place. The window is milliseconds, once
   every 25 seconds, so I did not build it.

8. **Not fixed, to decide: the cancel key during "Clear X?" or "End X?"** does not take the
   question away. If the session in focus is working it stops that session's turn instead
   (`Talk.cancel` never looks at `_clear_armed` or `_end_armed`). See section 4, question 3.

9. **Not fixed, small: a question the number keys cannot answer loses its words.**
   `hub/hub.py` (`_apply`, `s.asking = ""`): any `PostToolUse`, also of another tool or of an
   agent, clears what the hub would say for the session's own open dialog, so "I need your
   input" is said in place of the question. Only for an `AskUserQuestion` that is not two to
   four options per question, which today's Claude Code does not send.

10. **Brief item 6, the `shell` lead: already fixed** on 2026-11-30 (commit 400ebf4,
   `claude_sessions.AT_PROMPT`), for the clear key and for the interrupted turn. I checked the
   second with a probe (a turn, the file says `shell`, `reconcile`: "idle", "interrupted"),
   and no test held that half, so there is one now:
   `test_esc_with_a_command_left_running_shows_idle_too` (it fails with the old rule).
   The note in TODO.md is out of date (section 5).

## 2. Fixed

Each test was run without its fix and failed, then with it and passed. The 515 tests of
`test_hub.py`, `test_long_day.py`, `test_characters.py` and `test_session_keys.py` pass with
all of them together (105 s on tonight's crowded machine); the commit hook ran the quick
tests on each commit.

| Commit | Finding | The test that proves it |
|---|---|---|
| 3bd95d3 "Words for a session whose agent works on after its turn go to it at once" | 1 | `test_hub.py`: `test_words_for_a_session_whose_agent_works_on_after_its_turn_go_to_it_at_once` |
| f3ecc5f "Words go at once to a session whose agent asks after its turn" | 1 | `test_hub.py`: `test_words_go_at_once_to_a_session_whose_agent_asks_after_its_turn` (three orders) |
| e6b0da0 "Two updates at once cannot leave the overlay on the older one" | 3 | `test_hub.py`: `test_two_updates_at_once_cannot_leave_the_overlay_on_the_older_one` |
| 0e03b2d "A session left open and quiet for hours keeps its place" | 4 | `test_long_day.py` (new file, two tests) |
| 79b65ad "A prompt that is still open keeps the session at "needs you"" | 5 | `test_hub.py`: `test_another_step_does_not_hide_a_prompt_that_is_still_open` |
| 7289918 "A recording written down meanwhile does not lend its words to the one before" | 6 | `test_talk_order.py` (new file) |

None of these has been tried by you by hand.

Re-checked afterwards, as someone trying to break them:

- The words fix, in the lab with the agent's prompt open on screen (section 3). A turn of the
  session's own takes the mark away again at its prompt or at its first own step, whichever
  the hub hears of first, so words for a session that really is in a turn still wait.
- The overlay fix adds a lock (`Hub._feeding`). It is taken before the hub's own lock and
  never inside it, and nothing the step calls sends the overlay anything again, so it cannot
  lock up. The terminals' tints had no such fault: they compare with what was last written.
- The open prompt fix: the asking tool's own `PostToolUse` releases its request before the
  check, so a prompt answered in the terminal does not stay "needs you".
  One gap left, not built: a prompt of yours (or the session being woken) while an agent's
  request is held sets "working" for that turn; the request stays on the overlay with its
  keys, and the end of the turn sets "needs you" again.
- The six hours fix leans on `Session.seen_file`. A Claude Code that writes no session files
  gets the old six hours, as before.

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
- **A background agent's permission prompt, second by second** (2.1.337, the lab): request at
  0 s, the hub holds it and Claude Code's file still says `busy`; the hub lets go at 9 s and
  the file says `waiting`, `permission prompt` within the same second, the prompt on screen;
  the notice (`permission_prompt`, no `agent_id`) at 15 s. Words sent to the session with the
  prompt open: `UserPromptSubmit` ("Stop hook feedback") 0.03 s later, the reply 2 s later,
  the prompt still up. After "Yes": the agent's `PostToolUse`, `SubagentStop` 0.9 s later, and
  0.02 s after that a `UserPromptSubmit` whose prompt is a `<task-notification>`.
- **Two tools called together that both ask** (2.1.337, the lab, two `touch` commands in one
  message): Claude Code asks one after the other. The second call's `PreToolUse` and
  `PermissionRequest` came 0.02 and 0.05 s after the first one's `PostToolUse`, not before.
  So a session never has two requests of its own open, and the hub does not let a second
  one go while it waits its turn. The allow key answered the first; the second was held, its
  notice came 6 s later, and answering it in the terminal released it. All as it should be.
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

1. **A background agent's prompt that stays open (finding 2).** Recommendation: take it from
   Claude Code's own file. Each second the hub reads it already; when it says `waiting`,
   `permission prompt` and the hub shows the session as anything but "needs you", show "needs
   you" with "needs your input", and say nothing again (the notice has said it). It also
   closes the 6 s of "working" between the hub letting go and the notice. To check first:
   that the file leaves `waiting` the moment the prompt is answered (it did here, within a
   second), and what it says for a question or a plan (`dialog open`).
2. **What a session shows while only its background agent works.** Today: "working" with the
   agent's step. I kept that. But the session is at its prompt then, and several things still
   treat it as busy: the clear key says "Clears when it is done", the cancel key asks it to
   stop (and the stop file is then taken by the agent's next step), a side question counts as
   "mid-turn". Recommendation: keep "working" on the light for now; later give "agents at
   work, you can talk to it" a look of its own, and let the clear and cancel keys follow
   `Talk._in_turn` as the words now do.
3. **The cancel key while "Clear X?" or "End X?" is up.** Recommendation: it takes the question
   away and does nothing else. A key called cancel that stops a turn while a question is on
   screen is a surprise, and this is the same pair of questions you once found a bug between.
4. **A hub that starts in a run folder it does not own** (from the hooks session:
   `hub/hub.py` `main`, `os.makedirs(cfg.run, exist_ok=True)`). Only without
   `XDG_RUNTIME_DIR` (always on a Mac), where the folder is `/tmp/sidetone-UID` and another
   user of the machine can make it first, then put a socket of their own there. The hooks now
   refuse such a folder. Recommendation: the hub refuses too (log and exit when
   `os.stat(cfg.run).st_uid != os.getuid()`), before the first public version. Not built: it
   is a new refusal, and yours to agree.
5. **A line in `hub.log` when the overlay is not available** (from the research session:
   `hub/hub.py` `main`, `Overlay.available()` false leaves no trace). Recommendation: yes, one
   line, and `sidetone status` naming it. Not built: not a bug, a new line.
6. **Count a turn's tokens from the running tally** (section 3). Recommendation: do it when
   the hub is next worked on; it also removes a second way of reading the same record.

## 5. Proposed text for TODO.md / features.md

- TODO.md, step 1, "Ending shows its progress": take out "Found on the way, not looked at:
  Claude Code's session file now says `shell` ...". Fixed on 2026-11-30 (400ebf4), and
  `docs/dev/facts.md` already says so.
- TODO.md, step 1, new item: "Words for a session with a background agent (2026-12-07, night
  review): they go to the session at once (`Session.resting`, `Talk._in_turn`), also when the
  agent asks for a permission. **Not tried by the author.** Its other half is on
  `night/hooks` (`hooks/stop.sh` leaves the words on an agent's step)."
- TODO.md, step 2 (decide): the six questions of section 4.
- facts.md, "What the hooks say about subagents" and "Subagents' permission prompts": the
  first four measurements of section 3 (the fourth agrees with what was measured on
  2026-11-22 and adds the file's `busy` then `waiting`, and that words are taken meanwhile).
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

- **Brief item 3, permission requests never released**: read, and two lab runs (an agent's
  prompt, two prompts at once). Not tried: a question (`AskUserQuestion`) or a plan from an
  agent in the background, and a request whose hook Claude Code kills.
- **Brief item 5, the keys together**: read through (clear, end, cancel, mute, new session,
  on a busy session, with the focus moving between two presses). Findings 7 and 8 came from
  it. Not driven through a real editor.
- **From the hooks session**: an event whose `transcript_path` holds a NUL raises `ValueError`
  in `Hub._count_turn` (`os.path.getsize`). Claude Code never sends one. Not done.
- `hub/usage.py` beyond its cost, `hub/demo.py`, `hub/stale.py`: read, nothing found.
  `tests/test_usage.py`, `test_stale.py`, `test_timing.py`: not touched.
- A hub restart in the middle of everything (dev only, by the rules).
- Everything after about 01:30: the shared usage window was at 72 % at 01:23, and nothing new
  is started from 80 %.
