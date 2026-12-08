State: done

# Report: cancel-key (branch `work/cancel-key`), 2026-12-07 evening

Two decisions of the author: the cancel key means **stop everything in that session**
(its agents too, and a session that is asking). Nothing here has been tried by the author.

## 1. Built

Each with a test that failed first; all 678 tests pass (`discover -s tests`, 125 s).

| Commit | What | Tests |
|---|---|---|
| 293200e, 92ef06f | **Several agents.** While the hub keeps `$CS_RUN/stop/<session>+all`, `hooks/stop.sh` refuses every step under the session's id: its own, the other calls of the same batch, each agent's. Only the hub takes it away, once the turn and every agent have ended. The session's own refused step still takes `stop/<session>` (how the hub sees its turn end); an agent's leaves `stop/<session>+<agent>.ended` (how the hub sees the agent end: no event says so) | `test_hooks.ASessionAskedToStop.test_every_step_under_its_id_is_refused_until_the_hub_ends_the_stop`, `test_hub.PushToTalk.test_a_stop_stays_until_every_agent_of_the_session_has_ended`, `..._a_turn_that_ends_by_itself_leaves_the_stop_for_its_agents`, `ThroughTheHooks.test_stop_hook_ends_the_turn_of_the_session_that_was_asked_to_stop` |
| 118448c, 2cadfb5 | **"Stopping" until "Stopped".** "Stopping" (or "Stopping at its next step") stays on the overlay, and in the session's row, until the stop is over; "Stopped" then, shown 2.5 s. Both are answered as `talk_feedback` says: the key's sound and a new one-note "stopped" sound, or the words "Stopping." / "Stopped." in the session's voice. "Stopped" comes in every way a stop ends: own step refused, only an agent at work, turn ended by itself, interrupted at once. A stop that is called off takes "Stopping" down | `test_stopping_stays_up_through_a_long_step_and_stopped_follows`, `..._are_said_where_answers_are_words`, `test_a_stop_that_is_called_off_takes_stopping_down`, `test_a_turn_that_ends_by_itself_after_the_key_says_stopped_too`, `test_with_only_an_agent_at_work_stopped_comes_when_the_agent_ends` |
| af71929, 90e5826 | **The turn the agents' end starts.** A stopped agent's notice wakes the session within 20 ms, and that turn knows nothing of the key. The stop covers it: its line is not said, a step of it is refused, "Stopped" comes once, after it. An agent stopped later still has its notice's turn covered. With no such turn the stop is let go 20 s after "Stopped" | `test_stopped_waits_for_a_turn_the_agents_notice_has_already_started`, `test_no_stop_is_kept_once_the_turn_of_the_agents_notice_has_been_refused`, `test_the_stop_is_kept_for_the_notice_of_an_agent_that_stopped_later`, `test_a_session_that_only_answers_its_agents_notice_is_not_said_to_have_stopped_twice`, `test_a_stop_kept_for_a_notice_that_never_comes_is_let_go` |
| 5888955 | **The cancel key while a session asks.** Every open request of the session in focus (its agents' too) is answered "deny" with `interrupt`, and the stop is set as for a busy session. The key is claimed while the session in focus asks. The deny key is as it was (no `interrupt`) | `Permissions.test_the_cancel_key_refuses_every_request_of_the_session_in_focus_and_no_other`, `ThroughTheHooks.test_the_cancel_key_on_a_session_that_asks_refuses_and_ends_its_turn`, `ClaudeCodesOwnRecords.test_a_session_stopped_while_it_asks_has_stopped_once_it_is_at_its_prompt` |
| a1b5de1 | **Setting** `cancel_at_prompt`, "Cancel Key Refuses Requests", on by default, in the settings window under "Cancel Key Interrupts Claude". Off: the key leaves a session that asks alone, as before | `Permissions.test_the_cancel_key_leaves_a_session_that_asks_alone_where_that_is_turned_off` |

Files outside the brief's list, each needed: `hub/base.py` (the `Stopping` record, `Request.interrupt`,
the words Claude is told, the setting), `hub/server.py:215` (`interrupt` goes into the hook's
decision), `hub/sounds.py:37` (the "stopped" sound), `hub/settings.py:139` (the switch).
`hooks/permission.sh` and `hooks/listen.sh` are unchanged.

## 2. Pictures and numbers

No pictures: nothing new is drawn (the notice is the overlay's existing one that stays until
replaced). Numbers from a lab session: Claude Code 2.1.339, haiku, tmux, a silent hub of its
own with `talk_feedback: voice`, `sidetone talk cancel`, every hook event logged with its time.
`count.sh N` sleeps N seconds.

Final code (90e5826):

| Case | After the key |
|---|---|
| **Its own prompt open** (`touch asked.txt && date`) | Request refused at once; the terminal shows "Interrupted · What should Claude do instead?", as with Esc; the file was not made. "Stopping." at once, "Stopped." 2.4 s (the hub reads it from Claude Code's own session record, no event comes) |
| **Two agents beside a long own step** (`./count.sh 25` and `date` in one batch, agents on `./count.sh 4` eight times) | Agents refused at their next step, about 3 s and 4 s (4 runs each of 8). Own step refused 8.6 s, when it finished; `date` refused 12 ms later and did not run. The notices started a turn 31 ms later; its line ("Both background counting agents finished…") was not said. "Stopped." 11.3 s, once; no file left |
| **Only an agent at work** | Its step refused 3.0 s (when the running command finished); its notice started a turn 19 ms later, whose `date` was refused 0.8 s after that. "Stopped." 3.9 s, once; no file left |

Before the rework, same lab: with two agents the `date` of the same batch still ran, and the
woken turn said "Both background agents finished their eight runs" after "Stopped"; with only
an agent the hub never saw the agent end, and its files stayed.

Measured about Claude Code 2.1.339 (proposed for `docs/dev/facts.md`):

- An agent whose step a hook refuses (`continue: false`) ends at once and sends **no
  SubagentStop**; its `<task-notification>` prompt reaches the session 17 to 35 ms later.
- `continue: false` from PostToolUse does not hold back the other tool calls of the same
  batch: their PreToolUse comes 12 to 14 ms later and they run unless refused too.
- A turn ended by a hook's `continue: false` sends no Stop event.
- A PermissionRequest answered `{"behavior": "deny", "interrupt": true}` ends the turn as Esc
  does ("Interrupted · What should Claude do instead?").
- An agent's permission prompt sends no Notification, so the hub lets its held request go after
  `permission_grace` while the prompt is still open.

## 3. Choices I made

Each is a line in `~/personal/sidetone-work/questions/cancel-key.md`.

- "Stopping" and "Stopped" follow `talk_feedback` (sound or words), like "Chat cleared".
- The "stopped" sound is one low note (C4, 0.2 s), the only sound that does not move.
- "Stopped" is also given when the turn ends by itself after the key.
- "Stopped" waits for the turn the agents' notices start (2.7 s later in the lab), so nothing is said after it.
- The stop is kept at most 20 s after "Stopped" where no such turn comes.
- Escape is typed through the editor as well as the refusal, where an editor is there.
- "Taken back: stopping it" now also stays until the stop is over.
- New words or a typed prompt still call the whole stop off, agents not yet refused included.
- With "Permission needed…" being spoken, the first press only cuts the line, as the key does everywhere.
- The words-at-a-prompt flow ("details") now ends with the "stopped" sound before the words go in.

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

`TODO.md`, step 1 (try what is built), **built, not yet tried by the author**:

> - The cancel key stops everything in the session. With agents at work: "Stopping" stays up
>   until the session's own step and every agent have ended, "Stopped" then (lab: 3.9 s with
>   only an agent, 11.3 s beside a 25 s step). While the session asks: the request is refused
>   and the turn ends, as Esc does ("Cancel Key Refuses Requests", on). Try: two agents and a
>   long command; only an agent; a permission prompt; listen for the two sounds.

`docs/dev/features.md`, under the cancel key:

> **Stopping everything (2026-12-07).** The author: the cancel key means stop everything in
> that session. `Talk._stop_turn` leaves two files in `$CS_RUN/stop`: `<session>` and
> `<session>+all`. While `+all` is there `hooks/stop.sh` refuses every step under the
> session's id, its agents' too. A refused step of the session's own takes `<session>` away
> (`Talk._own_step_refused` puts it back, to see the next turn end); a refused agent leaves
> `<session>+<agent>.ended`, because Claude Code sends no SubagentStop for it. `Hub.reconcile`
> ends the stop (`_unstop`) when the turn and every agent have ended, and has said "Stopped"
> (`Talk._stopped`: the notice 2.5 s, and the "stopped" sound or the word, by `talk_feedback`).
> Until then "Stopping" stays on the overlay and in the row (`_stop_words`), and nothing the
> session says is spoken. The notice of a stopped agent's end starts a turn of its own: the stop
> covers that turn (`Stopping.noticed`, compared with each agent's time), and is let go 20 s
> after "Stopped" if none comes. A typed prompt or new words call the stop off.
>
> **While a session asks.** `Permissions._refuse_all` answers every open request of the session
> "deny" with `interrupt` (`Request.interrupt`, `server.py`), which ends the turn as Esc does;
> the stop is set too, for its agents. `cancel_at_prompt` ("Cancel Key Refuses Requests", on):
> off, the key leaves a session that asks alone. The deny key refuses without `interrupt`.

## 5. Not checked, and for other sessions

Looked at again by reading the code and the tests, not in the lab: the clear key (says busy
while a stop is on, as before), the end key (a session that ends takes its stop with it), mute
(no sound, the notice still shows), the talk keys (holding one replaces "Stopping"; the row
keeps it; "Stopped" is not shown over a recording), the voice off, Reduce Motion (no new drawing).

Known and left:

- **Two sessions stopping at once**: the overlay has one notice, so the later "Stopping" replaces
  the earlier, and one's "Stopped" takes the other's "Stopping" down. Their rows still say it.
- **An agent's prompt the hub has let go** (after `permission_grace`, no Notification comes) has
  nothing to refuse: without an editor to type Escape it stays open, "Stopping" stays up, and
  the agent is refused at its first step after you answer (lab: 37 s). Noted in
  `inbox/prompts-at-once.md`.
- **A hub that dies during a stop** leaves `+all`: the session's steps are refused until a hub
  starts again (the hooks start one at the next event, and it drops old stops). Before, the
  first refusal took the file. No code for it.
- **Merge with `work/silent-end`**: its new state `background` is not in `BUSY`, so
  `Talk._stoppable` will not take a session in it; whoever merges should let the cancel key
  act there when agents are at work.
- **Merge with `work/prompts-at-once`**: `_refuse_all` calls `_resolve(req, "deny", ...)`, which
  its note says needs nothing new.
- Not tried with a real voice, a real overlay, or the VS Code extension (the lab has none, so
  Escape was never typed there).
- The lab's `/tmp/st-ck-lab`, its tmux session and its hub are gone.
