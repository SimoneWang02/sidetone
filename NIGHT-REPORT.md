# Night report: scout (2026-12-13)

Branch `swarm/scout`. No code changed: this session reads, measures and proposes. Notes as
they were written are in `swarm-notes/`.

Status: started 00:34. Working on it.

**The point, first.** (filled in at the end)

## 1. Found

1. **On Claude Code 2.1.338 or older, a turn that ends with no text can say the previous
   turn's line again.** Claude Code before 2.1.339 put "an earlier turn's reply in
   `last_assistant_message` when a turn ended with no text" (its changelog). The hub's Stop
   branch (`hub/hub.py:412-418`) takes the speak tag from that field and says it when it
   differs from `s.spoken`, which is reset at each prompt (`hub/hub.py:353`). Read, not run;
   the author is on 2.1.346, where it cannot happen. A reason for the version check
   (`TODO.md` step 5) to ask for 2.1.339 or later. Not fixed (no code here).

## 2. Built

Nothing: this branch changes no code.

## 3. Measured

## 4. Proposed

## 5. For the author to decide

## 6. Proposed text for TODO.md / features.md / facts.md

## 7. Not checked
