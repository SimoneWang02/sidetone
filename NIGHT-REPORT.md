# Night report: hub (branch `night/hub`), 2026-12-07

**Read this first.** Ten bugs are fixed, each with a test that fails without the fix. The
worst one: words you spoke to a session could go to its background agent instead of the
session. **Merge `night/hub` and `night/hooks` together, never one alone**: that fix is in two
halves, and the hooks session showed that each half alone still loses or delays words.
**Nothing is pushed**: auto mode refused `git push` ("Sensitive Information Leakage") at 00:49,
and the orchestrator's try at 05:28 was refused too. The commits are on the local branch
`night/hub` of the shared repository; `git push -u origin night/hub` from that worktree sends
them. One bug is proven and left for you (finding 2): a background agent's permission prompt
can sit open for minutes while its session's light says "done".

Since the usage window reset at 05:10: findings 11 to 14 below (11 would rank second), the
cross-review of the hooks session's fixes (section 7), and the lab run that was left over (a
background agent can ask no question and show no plan, section 3).

**One of the ten changes what a key does, on the orchestrator's word (07:08): try it.** With
"Clear X?" or "End X?" on screen, the cancel key now takes the question back and does
nothing else (finding 8). Before, it stopped X's work and left the question armed. It is
one commit (b82ac3f) if you want it otherwise.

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
   its words too. The cancel key's stop file was taken the same way; the hooks session measured
   and fixed that too (9c0c8eb: the agent is stopped and the file stays for the session).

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

8. **The cancel key during "Clear X?" or "End X?" stopped X's work.** Fixed at 07:15, on the
   orchestrator's word (the voice session had proven it with a test). `hub/talk.py`
   (`cancel`, `_asked`), `hub/hub.py` (the keys the overlay claims). The cancel key knew
   nothing of the question. With nothing else to cancel it did its last job, ending the turn
   of the session in focus, and the question stayed armed: the clear key once more within
   the three seconds still cleared. Now it takes the question back and does nothing else,
   and it is the hub's key while the question is up, also when there is nothing else to
   cancel. Left as it was: Claude Code's own question before it exits ("X has background
   work"), which stays open in its terminal whatever the hub takes back.
   Reproduce: `test_the_cancel_key_takes_back_the_question_of_the_clear_or_end_key_and_stops_nothing`.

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

11. **Escape in a session's turn, while its background agent works on: your words waited
   until the agent was done.** Fixed (found by the hooks session, which measured 54 s).
   `hub/hub.py` (`reconcile`, `_interrupted_beside_an_agent`), `hub/usage.py` (`interrupted`).
   No hook reports Escape, and Claude Code's own file for the session says "busy" for as long
   as the agent runs. So the hub took the session for still in its turn, and left your words
   for a step it would never make. The session's own record does tell: it ends with
   "[Request interrupted by user]", written 60 ms after the key. The hub's once-a-second look
   now reads that, only for a session in a turn that has a running agent.
   In the lab (2.1.337, both branches' code): Escape at 05:59:19.0, the row said
   "interrupted" by 05:59:19.9, words sent at 05:59:21.6 were with the session at once and
   answered at 05:59:22.6, two agents still running.
   Reproduce: `test_esc_while_an_agent_of_the_session_works_on_is_read_from_its_record`.

12. **A session id with a path in it put the hub's files outside their folder.** Fixed. Small:
   only a program of your own user can send such an id, the socket is yours alone.
   `hub/talk.py` (`_leave_for_step`), `hub/hub.py` (`_spoken_without_hub`). The words left for
   a session's next step are a file named after the session; an id such as `../outside`
   wrote it beside the folder, and `display.sh`'s marker of that name was read and deleted.
   The stop file and the words to show were already kept from such an id (`SAFE_ID`); these
   two now ask the same check. The hooks session had fixed the same in the hooks.
   Reproduce: `test_a_session_id_with_a_path_in_it_names_no_file_outside_its_folder`.

13. **A test failed once in 612 runs on a busy machine.** Fixed, in the test only.
   `tests/test_hub.py` (`a_session_that_runs`). The stand-in for a session said "started" as
   soon as its command was a process. Linux shows a new process's command line as empty
   until the program is loaded, and in these two tests the hub looks once, where the real
   hub looks every second (so the product only sees such a command a second later).
   Reproduce: run the test 300 times on one processor core shared with three busy loops:
   39 failed before, 0 of 1000 now.

14. **A prompt you answered by voice began to be read out, then was cut.** Fixed (found by
   the voice session). `hub/talk.py` (`talk_end`, `_resume_once_answered`). Claude Code's
   notice of a prompt comes six seconds after the prompt. If you hold the talk key over that
   moment to answer it, "Permission needed: ..." waits in the queue. The voice came back the
   moment the key was up, before your words were understood, so the line began and was cut
   0.14 to 0.8 s later by your own yes, no or details. Now the voice is held until the words
   are dealt with, only when such a line waits for the session you spoke to: the words drop
   it if they answer it, and it is said if they do not (nothing heard, cancelled). Three
   seconds at most (`base.ANSWER_WAIT`), so a speech model that loads first keeps nobody
   silent. Other sessions' lines wait that moment too.
   Reproduce: `test_a_prompts_line_that_waited_while_you_answered_it_is_not_said`.

## 2. Fixed

Each test was run without its fix and failed, then with it and passed. All 617 tests of the
repository pass on this branch with every fix in (114 s on tonight's crowded machine, at
07:15); the commit hook ran the quick tests on each commit. The push hook has not run:
nothing could be pushed. The voice session's three tests for findings 8 and 14
(`night-voice/night-notes/where-features-meet.py`) pass against this branch too; four of its
other tests need its own fixes, which are not on this branch.

| Commit | Finding | The test that proves it |
|---|---|---|
| 3bd95d3 "Words for a session whose agent works on after its turn go to it at once" | 1 | `test_hub.py`: `test_words_for_a_session_whose_agent_works_on_after_its_turn_go_to_it_at_once` |
| f3ecc5f "Words go at once to a session whose agent asks after its turn" | 1 | `test_hub.py`: `test_words_go_at_once_to_a_session_whose_agent_asks_after_its_turn` (three orders) |
| e6b0da0 "Two updates at once cannot leave the overlay on the older one" | 3 | `test_hub.py`: `test_two_updates_at_once_cannot_leave_the_overlay_on_the_older_one` |
| 0e03b2d "A session left open and quiet for hours keeps its place" | 4 | `test_long_day.py` (new file, two tests) |
| 79b65ad "A prompt that is still open keeps the session at "needs you"" | 5 | `test_hub.py`: `test_another_step_does_not_hide_a_prompt_that_is_still_open` |
| 7289918 "A recording written down meanwhile does not lend its words to the one before" | 6 | `test_talk_order.py` (new file) |
| cb91fdd "Esc in a turn while an agent of the session works on is read from its record", 9df8eb1 | 11 | `test_hub.py`: `test_esc_while_an_agent_of_the_session_works_on_is_read_from_its_record` |
| f5bf0c3, bf5f4d3 "A session id with a path in it named the hub's files outside their folder" | 12 | `test_hub.py`: `test_a_session_id_with_a_path_in_it_names_no_file_outside_its_folder` |
| 1e1e7c1 "A test looked for a command's line before Linux showed it" | 13 | the two tests themselves, 1000 runs each under load |
| d5a32eb "A test that an agent's notice does not call off a stop" | none: it holds what `night/hooks` 9c0c8eb relies on | `test_hub.py`: `test_a_stop_holds_through_an_agents_notice_and_a_prompt_of_yours_calls_it_off` |
| 46f7d36 "A prompt's line that came while you answered it by voice was begun, then cut" | 14 | `test_hub.py`: `test_a_prompts_line_that_waited_while_you_answered_it_is_not_said`, `test_a_prompts_line_is_said_when_your_words_were_no_answer_or_take_too_long` |
| b82ac3f "The cancel key with "Clear X?" or "End X?" on screen stopped X's work" | 8 | `test_session_keys.py`: `test_the_cancel_key_takes_back_the_question_of_the_clear_or_end_key_and_stops_nothing` |

bf5f4d3 replaces the way f5bf0c3 did it with the check the hub already had; read them as one.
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
- The Escape fix (finding 11), re-checked the same way. It took a stop asked with the cancel
  key away within a second, before the agent's next step could meet it (the editor types the
  Escape, the record says interrupted): the agent would have run on. 9df8eb1 leaves a session
  that was asked to stop to the stop's own handling; the test holds it. Where the record
  cannot tell (Escape within a moment of the prompt, a Claude Code that writes agents' lines
  into the session's record) nothing is settled and it is as before the fix.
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

- **A background agent can ask no question and show no plan** (2.1.337, the lab, 05:54): told
  to use `AskUserQuestion`, the agent searched its tools and found none; the same for
  `ExitPlanMode`, also when started with the plan mode. No event of either kind reached the
  hub. So of an agent in the background only a permission prompt can be open (finding 2).
- **Escape in a turn with a background agent running** (2.1.337, the lab): the record's last
  line is `user`, "[Request interrupted by user]", stamped 60 ms after the key; nothing is
  written after it while the agent works; the file says `busy` throughout. One look at a
  record (find it among 98 project folders, read its last 64 KB): 0.34 ms, whatever its size.
- **A new process's command line** (`/proc/PID/cmdline`) read right after it was started:
  empty in 401 of 2000 starts on this machine, never anything else wrong.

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
   treat it as busy: the clear key says "Clears when it is done", a side question counts as
   "mid-turn". Recommendation: keep "working" on the light for now; later give "agents at
   work, you can talk to it" a look of its own, and let the clear key follow `Talk._in_turn`
   as the words now do.
   The cancel key there is settled by the hooks session (`night/hooks` 9c0c8eb, measured):
   the agent is stopped, and the session too, at its first step after the agent's notice
   wakes it. One thing is left: when the woken session makes no step and only answers,
   nothing says "Stopped". Recommendation: say it when the agent ends (`SubagentStop` of a
   session that was asked to stop and is not in a turn of its own). Not built: a spoken line.
3. **The cancel key while "Clear X?" or "End X?" is up.** Built at 07:15 as recommended
   (finding 8): it takes the question away and does nothing else. Yours to try and to say no
   to. Two things I did not add, each a choice of yours: a word or sound for it (the other
   things the key cancels say "Cancelled"; here the question just goes), and the same for
   "X has background work", where a no would also have to answer Claude Code's dialog in the
   terminal.
4. **A hub that starts in a run folder it does not own** (from the hooks session:
   `hub/hub.py` `main`, `os.makedirs(cfg.run, exist_ok=True)`). Only without
   `XDG_RUNTIME_DIR` (always on a Mac), where the folder is `/tmp/sidetone-UID` and another
   user of the machine can make it first, then put a socket of their own there. The hooks now
   refuse such a folder. Recommendation: the hub refuses too (log and exit when
   `os.stat(cfg.run).st_uid != os.getuid()`), before the first public version. Not built: it
   is a new refusal, and yours to agree. Both should also refuse a link there
   (`os.path.islink`): on a Mac a stranger's link to your own `~/Public/Drop Box`, which
   others may write to, passes a check of the owner alone (section 7).
5. **A line in `hub.log` when the overlay is not available** (from the research session:
   `hub/hub.py` `main`, `Overlay.available()` false leaves no trace). Recommendation: yes, one
   line, and `sidetone status` naming it. Not built: not a bug, a new line.
6. **Count a turn's tokens from the running tally** (section 3). Recommendation: do it when
   the hub is next worked on; it also removes a second way of reading the same record.

7. **The cancel key while a session asks.** The cancel key stops the turn of the session in
   focus "while it works" (`Talk._stoppable`). Since the fix for finding 5 a session with a
   prompt open keeps "needs you" when another step of it comes in, so for those seconds the
   key no longer stops it; before, the wrong "working" let it (noticed by the hooks
   session). That is the rule as written, and the deny key is there for the prompt.
   Recommendation: leave it, unless you want the cancel key to also end a turn that is
   asking; then say so and it is one condition in `_stoppable`.

8. **Words for a session you stopped with the cancel key while its agent runs** (from the
   overlay session's review of 9df8eb1). After a plain Escape the words now go at once
   (finding 11). After the cancel key they wait for the agent's next step, because the stop
   file is kept for that step to stop the agent; with an agent in a long command that is
   minutes. Sending them at once would start a turn that the same stop file then ends.
   Recommendation: leave it; the way out, if it bothers you, is to stop the agent some other
   way than by its next step.

## 5. Proposed text for TODO.md / features.md

- TODO.md, step 1, "Ending shows its progress": take out "Found on the way, not looked at:
  Claude Code's session file now says `shell` ...". Fixed on 2026-11-30 (400ebf4), and
  `docs/dev/facts.md` already says so.
- TODO.md, step 1, new item: "Words for a session with a background agent (2026-12-07, night
  review): they go to the session at once (`Session.resting`, `Talk._in_turn`), also when the
  agent asks for a permission. **Not tried by the author.** Its other half is on
  `night/hooks` (`hooks/stop.sh` leaves the words on an agent's step)."
- TODO.md, step 2 (decide): the eight questions of section 4.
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
- features.md, where an interrupted turn is described (`reconcile`): "Esc in a turn while an
  agent of the session runs in the background: Claude Code's file says `busy` until the agent
  ends, so the hub reads the end of the session's record instead (`usage.interrupted`,
  `Hub._interrupted_beside_an_agent`, 2026-12-07). Before, words for the session waited
  until the agent was done."
- features.md, the cancel key: "With "Clear X?" or "End X?" on screen the cancel key takes
  the question back and does nothing else (`Talk._asked`, 2026-12-07); it is claimed while
  the question is up. Before, it stopped X's turn and the question stayed armed. **Not tried
  by the author.**"
- features.md, push-to-talk and prompts: "A "needs you" line of the session you spoke to
  that came while the key was held is not started until the words are dealt with
  (`Talk._resume_once_answered`, at most `base.ANSWER_WAIT`): it began and was cut by the
  answer."
- facts.md, "What the hooks say about subagents": the two new measurements of section 3 (no
  question and no plan from a background agent; what the record says after Esc).
- TODO.md, step 1, the item on words for a session with a background agent: add "also after
  Esc in its turn (cb91fdd). **Not tried by the author.**"

## 6. Not checked

- **Brief item 3, permission requests never released**: read, and three lab runs (an agent's
  prompt, two prompts at once, a question and a plan from a background agent: it can make
  neither). Not tried: a request whose hook Claude Code kills.
- **Brief item 5, the keys together**: read through (clear, end, cancel, mute, new session,
  on a busy session, with the focus moving between two presses). Findings 7 and 8 came from
  it. Not driven through a real editor.
- **From the hooks session**: an event whose `transcript_path` holds a NUL raises `ValueError`
  in `Hub._count_turn` (`os.path.getsize`). Claude Code never sends one. Not done.
- `hub/usage.py` beyond its cost, `hub/demo.py`, `hub/stale.py`: read, nothing found.
  `tests/test_usage.py`, `test_stale.py`, `test_timing.py`: not touched.
- A hub restart in the middle of everything (dev only, by the rules).
- **Escape in a turn while an agent's permission prompt is held**: the hub keeps "needs you"
  (the prompt is open) and does not settle the turn, so words wait as before finding 11.
  Rare; not tried in the lab.
- **From the voice session**: `hub/talk.py` (`_transcribe`) takes the words and their marks
  right after the transcriber returns (finding 6), but the two notes for the log line
  (`leaned`, `parts`) a few lines later. A second recording in those microseconds could
  change the log line, nothing else. Not done.
- **From the voice session**: `stt.Transcriber.unload` now waits for a recording being
  written down; its caller in `hub/settings.py:1470` is not my file.
- 01:30 to 05:10: the shared usage window was full; nothing was done then.

## 7. Cross-review of hooks (`night/hooks` through 9c0c8eb)

I tried to break each of its code fixes; the details and how to reproduce are in
`inbox/hooks.md` ("From hub, 05:55"). None is broken.

- **Held**: `display.sh` reading its input without `cat` (the same bytes for odd characters
  and for 1.2 MB with emoji, in both locales; faster up to 50 KB, equal at 500 KB). The
  install from a folder with a space and a quote in its name (21 commands a shell finds, no
  doubles on a second run, the old unquoted entries removed). Backups in the same second.
  The words fix and the stop fix together with this branch's hub: an agent's steps leave the
  words, the session's own step gets them, and with no step of its own the listener gets
  them when the turn ends.
- **Nearby cases I handed over** (none urgent): a run folder that is yours but that others
  can write, reached through a link, is believed (real on a Mac, through `~/Public/Drop
  Box`); `sidetone mode-events on` makes a new `config.json` readable by everyone and then
  puts its secret there; a `settings.json` made read-only now stops the install with a bare
  "Permission denied"; an empty `titles` or `reply_language` in a hand-edited config moves
  the reminder's three values along (it then asks for English); `sidetone overlay monitor
  1.5` still reaches the hub (harmless).
- **Found on my own side through it**: finding 12.
- **From its review of this branch**: finding 11 (fixed), question 7, and the note in
  question 2. It read the six-hours fix and the overlay lock and found them sound.

## 8. Where I stopped, and what is left (07:25, the end of the night)

Nothing was in hand when the night ended: the last item (findings 8 and 14) is committed, and
every test passed after it. The branch is clean, and all its commits are local
(`git log --oneline main..` lists them).

What is left, in the order I would do it:

1. **Push.** `git push -u origin night/hub` from this worktree. The push hook then runs all
   the tests for the first time on this branch.
2. **Merge with `night/hooks`, the two together** (section "Read this first"). The hooks
   session merged them in a scratch clone at 05:45: clean, only the two reports collide.
   Then put the text of section 5 into `TODO.md`, `docs/dev/features.md` and
   `docs/dev/facts.md`; I changed none of the three.
3. **Restart the hub once it is merged** (`sidetone hub restart`, yours to do): until then
   the live hub runs the old code and none of this is in effect.
4. **Try by hand**: nothing here has been tried by you. First the cancel key with "Clear X?"
   on screen (b82ac3f, the one change to what a key does), then words to a session whose
   background agent is working, before and after Escape (findings 1 and 11).
5. **Decide**: the eight questions of section 4. The one that hurts most is question 1
   (finding 2): a background agent's prompt can stay open while the light says "done".
6. **Not fixed, small**: findings 7 and 9. **Not checked**: section 6.

Left on disk, all mine, none of it running: the lab in `/tmp/st-hub-lab` (its hub and its
Claude session are stopped) and copies of the repository in this session's scratch folder
under `/tmp/claude-1000`. Both are small and go with the next restart of the machine.
