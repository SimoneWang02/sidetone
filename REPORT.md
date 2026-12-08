State: done

# silent-end: a turn that ends without its line; questions said, not signalled

## 1. Built

- **A turn with no spoken line says so** (`hub/hub.py` `_end_unspoken`, the `Stop` branch):
  a new "done" sound (`sounds.TONES["done"]`, one note left to ring, the only one-note sound),
  then "<title> is done" in the session's voice, or "<title> is waiting on background work"
  when `Stop`'s `background_tasks` lists something running or Claude Code's session file says
  `shell`. Setting `unspoken_end`, "Turn Ends Without a Line": Sound and Title (default),
  Sound Only, Off. The name is `base.name_to_say(s)`: the session's title, else its folder name
  as said ("api server"), for other branches to use. Not while its turn is being stopped
  ("Stopped" says it); no sound with the voice off or the session muted (the line is shown).
- **"Waiting on background work" is a state of its own**, `background`, not `done`, whether or
  not the line was spoken. Back to `done` when its file says `idle` (its work ended without
  waking it); a turn that wakes makes it `working` as before. Kept across a hub restart. A late
  streamed batch with the line already said by `Stop` is not said again in this state either.
  Tests: `tests/test_silent_end.py` (`NameToSay`, `TurnWithoutALine`).

- **The end key's question is said, not a sound** (`hub/talk.py` `_end_held`): "<title> is
  still running something. Press again to end it." and "<title> asks in its terminal before it
  ends.", in the session's voice, whatever `talk_feedback` is (before: the "queued" sound and no
  words with the default). Tests: `tests/test_session_keys.py` (the end key with background work).
- **The usage limit says when work can go on** (`hub/hub.py`, `StopFailure`): "Usage limit
  reached. Back at 4:20 AM.", the time from the event's `last_assistant_message`
  (`usage.clock`); "Usage limit reached." when it has none. No reason given ("unknown"): "My
  turn failed. The terminal says why." Other errors as before ("I hit an error: server error").
  Tests: `tests/test_silent_end.py` (`UsageLimitSaysWhen`), `tests/test_hub.py` (`AtTheUsageLimit`).

- **The overlay's light for `background`** (`overlay/Overlay.cs`, `Orb`): the blue of work,
  filled as "done" is, with three still white dots where "done" has its check; it does not
  move. A picture view `background-closed` / `background-open` in `tests/overlay_check.py`
  ("notes" waiting on background work beside the other states).

- **Every place a state is read as "done"**, gone through (the orchestrator's list, 21:40):
  `hub/talk.py`: words for it go at once (`_in_turn`: not busy), the clear key clears at once
  (`_cannot_clear` reads the file, where `shell` is at its prompt), the cancel key leaves it as
  it left "done" (`_stoppable`: only "working"), the end key reads the file and now says its
  question. `hub/hub.py`: a turn's token count takes it as ended, as "done"; a late batch is
  not said twice. `hub/overlay.py` sends the state as it is; `Ui.Tint` gives it the blue of work
  (not idle grey), `Orb.OnRender` its own light, the row its note ("waiting on background work"
  or its line). The characters (`Moment`, off by default) had no case for it and would have
  stood idle: it now takes the "done" pose it had before (the last commit). `hub/characters.py`
  and `hub/sketch.py` only know poses, given by `Moment`; `hub/usage.py` and `hub/demo.py` read
  no state. `tests/overlay_check.py` has a view of it.
- **With done-seen's "seen" flag**: `background` takes none. Its work is not finished, so there
  is nothing to settle; it keeps its full light until its state changes. The `done` that follows
  (a woken turn's `Stop`, or `reconcile` reading `idle`, which is silent) is a new done and
  starts unseen, with the full check.

## 2. Pictures and numbers

- `~/personal/sidetone-work/pictures/silent-end/before/background-{closed,open}.png`: the code
  before this branch fed the same state: an idle light (grey dot), as a state it does not know.
- `~/personal/sidetone-work/pictures/silent-end/after/background-{closed,open}.png`: the new
  light, bottom of the bar, beside done (green check), working (blue arc), needs you (amber),
  failed (red cross). Opaque only; not taken with `--glass` or over a white window.
  Dots: 1.7 px radius, 5 px apart, centred in the 13 px light.

- A real hub, silent (`SIDETONE_TTS=null`, its own `CS_RUN`, no overlay), fed hook events over
  its socket at 22:45; its `voice.log`, in order:
  "First reply, spoken." · "Silent turn endings is done" (a reply with no line) · "Silent turn
  endings is waiting on background work" (`background_tasks` with a running shell) · "sidetone 2
  is done" (a session with no title: its name) · "Usage limit reached. Back at 4:20 AM." ·
  "My turn failed. The terminal says why." (a `StopFailure` with no error).
- Cost: a `Stop` without running `background_tasks` now reads Claude Code's session files once:
  0.21 ms a read with the author's 52 files (200 reads timed in Python). Not measured before
  and after as a hook's time; `Stop` is not the streaming path (`display.sh`).

## 3. Choices I made

In `~/personal/sidetone-work/questions/silent-end.md`: the sound's shape, the setting's name,
the light's look, English-only words, and the "asks in its terminal" line said as well.

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

**`TODO.md`**, step 2: the two items "A turn that ends without its spoken line is silent" and
"The end key's question is only a sound" become, each: `- [x] ... **Built 2026-12-07 (branch
work/silent-end), not yet tried by the author.**` The open item under the first ("every spoken
name says the folder and a number ... Say the title there too?") stays open; the helper for it
exists now (`base.name_to_say`).

**`docs/dev/features.md`**, under "How a line is spoken", new:

> **A turn with no line** (2026-12-07). 99.2% of turns after a reminded prompt end with their
> line; the rest are mostly replies that wait on background work ("I'll wait for it to
> finish"), and every turn of a session that never had a typed prompt. Such a turn used to only
> flash "done". Now `Hub._end_unspoken` plays the "done" sound (`sounds.TONES["done"]`, one
> note left to ring: the only one-note sound) and says "<title> is done" in the session's
> voice, or "<title> is waiting on background work" when `Stop`'s `background_tasks` lists one
> running, or Claude Code's session file says `shell`. Setting `unspoken_end`, "Turn Ends
> Without a Line": `title` (Sound and Title, default), `sound` (Sound Only, shown at its light),
> `off` (only shown, as before). No sound with the voice off or the session muted (the line is
> shown), nothing while its turn is being stopped ("Stopped" says it). The author, deciding it:
> "sidetone 6" is not recognizable by ear, so the name said is the title: `base.name_to_say`,
> the session's title without its end punctuation, else its folder name as said.
>
> **Waiting on background work** is a state, `background`, set by any `Stop` with work running,
> spoken line or not: the turn is over and the session is at its prompt (words for it go at
> once; the cancel key leaves it, as it left "done"). The overlay draws it in the blue of work,
> still, filled as "done" is, with three white dots where "done" has its check. An agent's own
> steps make the row "working" again within a second (as before); a command left running keeps
> `background` until its end wakes the session, or until `reconcile` reads `idle` in its file
> (the work ended without waking it), which makes it `done`, silently. Kept across a hub restart.
>
> **Questions are said, not signalled** (2026-12-07, design's F13). The end key's question when
> Claude Code asks before exiting a session with background work was the "queued" sound, which
> elsewhere means your words wait. Now said in the session's voice whatever `talk_feedback` is:
> "<title> is still running something. Press again to end it." (`end_background: ask`) and
> "<title> asks in its terminal before it ends." (left in the terminal).
>
> **The usage limit says when** (2026-12-07, design's F12): "Usage limit reached. Back at 4:20
> AM.", the time read with `usage.clock` from the `StopFailure` event's
> `last_assistant_message` ("... your 5-hour limit resets 4:20am (America/New_York)"); without
> a time, "Usage limit reached." A `StopFailure` with no reason: "My turn failed. The terminal
> says why." Other errors still "I hit an error: server error".

## 5. Not checked

- Not heard: the "done" sound on real speakers (made in code, checked only by the shape test:
  under 0.3 s, no click, its own shape). The real hub run was silent.
- Not run with a real Claude Code session: `background_tasks` in `Stop` is taken from
  `docs/dev/facts.md` (measured on 2.1.337), not seen again here; nor whether a command left
  running wakes the session when it ends (the `reconcile` fallback covers it if not).
- The light only in the opaque pictures: not with `--glass`, not over a white window.
- The words are English only, as the old lines were; the summary's language is not followed.
- With `label: always` the project name is said before "<title> is done": both names in one line.
- `tests/overlay_check.py` gains a view; done-seen also adds views there: a small merge conflict
  is possible at the same place (after "mode-key-refused").
- For other sessions (in their inboxes): `base.name_to_say` for prompts-at-once; the new state
  for done-seen and cancel-key.
