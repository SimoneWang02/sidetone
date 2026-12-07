# Night report: research (2026-12-07)

Branch `night/research`. No code changed: this session reads, runs and reports. Bugs found in
other sessions' files are also in their inboxes.

Status: in progress (started 00:15).

## 1. Found

Ranked by how much it would hurt a user.

1. **A turn that ends without a speak line is silent.** `hub/hub.py:390`: on `Stop` with no
   line the hub only flashes "done" on the overlay. Measured over the author's last 14 days of
   transcripts (script: `night-notes/compliance.py`, read-only): of 818 real replies to a
   prompt that got the reminder, 808 carry the line (98.8%) and 10 do not. Of turns woken
   without a prompt (another session's message, a background task ending, a skill), which get
   no reminder at all, 70 of 84 carry it (83%): one in six ends in silence. The misses look
   alike: "The commit is in, and the push is running the full test suite. I'll wait for it to
   finish." Claude does not count a reply that waits on background work as its final message.
   For an eyes-free user this is the worst failure: the session stopped and nothing tells you.
   Not a code bug; see "For the author to decide" 1.
2. **README promises a spoken name that no longer exists.** `README.md` "Several sessions take
   turns": "without an overlay the project's name is spoken first when more than one session
   is active." That was `label: auto`, dropped on 2026-11-20 (commit b46c975); `label` is now
   `always` or `never`, `never` by default (`hub/hub.py:1256`). A Linux user (no overlay)
   with two sessions hears lines with nothing to say whose they are, except the voice.
3. **Dead code left by that change**: `SessionTable.active_count` and `ACTIVE_WINDOW`
   (`hub/state.py:35`, `:404`) are called by nothing, not even tests.

(more coming: test health, documentation against code, TODO.md, outward)

## 2. Fixed

Nothing: this branch changes no code.

## 3. Measured

- **Speak-line compliance** (above): 98.8% of reminded replies, 83% of un-reminded turns in
  sessions that have the hooks. Spoken lines in `voice.log` by source since 2026-11-16: 1812
  while streaming, 53 at `Stop` (the stream missed it), 4 from hooks with no hub.
- **Test suite**: run 1 passed, 601 tests in 114.6 s on an idle machine (load 1.1 on 24
  threads). The time by file: `test_characters` 50.6 s for 59 tests, `test_hub` 47.4 s for
  278, everything else 14 s. Five runs: in progress.

## 4. For the author to decide

1. **What to say when a turn ends with no line** (Found 1). Today: silence and a flash.
   Options: (a) say "<name> is done" or "<name> stopped" in the session's voice; (b) say the
   first sentence of the final message when it is short and plain; (c) keep silence. My
   recommendation: (a) as a setting, on by default, because a silent stop defeats the point
   of the tool, and the generic line cannot read out code or paths. The misses cluster on
   "I'll wait for it" replies, so the line could be "<name> is waiting on background work"
   when the session file says it has some.

## 5. Proposed text for TODO.md / features.md

(filling in)

## 6. Not checked

(filling in)
