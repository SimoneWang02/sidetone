# Night report: voice (2026-12-13)

Branch `swarm/voice`. Files: `hub/tts.py`, `hub/stt.py`, `hub/language.py`, `hub/sounds.py`,
`hub/packs.py`, `hub/clone.py`, `hub/gpu.py`, `hub/sndfile.py`, `hooks/kokoro-say.py`, `clone/`.

**A slip to know first:** at about 01:15 a test harness of mine let its voice fail to load, and
the queue fell back to the system voice (espeak-ng), which may have said "A one. A two. B one.
B two." a few times through your speakers. Nothing else played. The harness now refuses any real
voice (`swarm-notes/meet.py`).

The point: three things got faster or lighter, each measured before and after.
- Your first recording after a pause is written down about 0.4 s sooner on the graphics card.
- The first line after a long break comes sooner, about 150 ms in my test and up to 900 ms in
  your log, once the hub session adds one call (asked; see section 2).
- Letting Whisper go after 10 idle minutes now really gives back its memory: 1.4 GB on the card's
  path, 0.46 GB on the processor's.

## 1. Found

Ranked by how much it would hurt a user.

1. **The first line after a long break is often late.** In `voice.log` since Nov 29 (on the
   card): after a pause of 30 minutes or more, 10 of 37 first lines took 150 ms or more longer
   than usual for their length (221 to 982 ms where about 70 to 100 is usual); after less than 5
   minutes, 10 of 621. The three before tonight's were 420 to 545 ms for short lines that
   usually take 60 ms.
   Cause, reproduced: while you are away, WSL takes back memory, and with it the cached pages of
   the libraries the voice runs on (the live hub's file pages went from 310 to 293 MB in 34
   idle minutes tonight, read from `/proc/4257/status`). The next line reads them from disk
   again. With the libraries copied to a folder of mine and only my process's file pages taken
   back (`memory.reclaim`, file pages only), the next line took 191 to 247 ms in place of about
   60, with about 100 reads from disk; the line after was quick again.
   Not the only cause: on Dec 12 evening every line was slow, also one minute apart, with a game
   running on the same card. **Fixed in `tts.py`** (49408c1), live once the hub calls it.
2. **The first recording after a pause is slow to write down.** `hub/stt.py:222` (`load`).
   Whisper is let go after 10 minutes unused (`whisper_unload_minutes`) and loaded again when
   the talk key goes down. On the graphics card its first pass after a load took 0.63 to 0.70
   s, every later pass 0.16 to 0.24 s, on the same recordings. Your `hub.log` shows it: the
   first recording after a pause "transcribed in 0.8s" to "1.5s", the rest 0.2 s. **Fixed**
   (521bea6).
3. **Letting Whisper go kept most of its memory.** `hub/stt.py:245` (`unload`). The model was
   freed, but the process kept the memory for itself. A process like the hub (Kokoro on the
   card, Whisper used on ten of your recordings and let go, three times) stayed at 3.0 to 3.2
   GB. **Fixed** (1e5410f): 1.74 GB. The live hub holds 5.4 GB tonight (peak 6.9 GB).
4. **Small, in the hub's file, sent to it:** a hold of the talk key that spans the moment the
   10-minute timer fires lets Whisper go mid-hold; the words then wait for a new load, about
   2.5 s (`hub/talk.py:62`, read in the code, not reproduced).

## 2. Built

| Commit | What | Proof |
|---|---|---|
| 521bea6 | On the card, Whisper makes one pass on a second of silence as it loads (while the key is held) | `tests/test_voice_edges.py` `TheFirstPassAfterALoad` fails without it (`[] != [(16000, False)]`). First pass after a load, same 5 recordings, fresh process each: median 0.68 s before (0.63 to 0.70), 0.25 s after (0.23 to 0.28) |
| 1e5410f | Letting Whisper go hands the freed memory back (`malloc_trim`) | Hub-like process after letting go, three times: 3.03 to 3.17 GB before, 1.74 GB after (card); 1.09 to 1.15 GB before, 0.66 to 0.72 GB after (processor). The trim takes 0.03 to 0.07 s, in the timer's thread |
| 49408c1 | `SpeechQueue.warm()`: one short sentence made and thrown away, unless a line is being said or waits | `WarmingTheVoice` (3 tests, fail without it). After a reclaim, the next line: 191 to 247 ms without, 47 to 111 ms with `warm()` 1.5 s before (two runs of five lines each, the real engine) |

**49408c1 needs one line in the hub's file**: `self.speech.warm()` where a prompt is sent
(`hub/hub.py:350`). Asked of the hub session in its inbox at 01:35. Without that line the method
is unused; I take it out if the hub session declines.

## 3. Measured

**Whisper's first pass after a load** (RTX 5070, `large-v3-turbo`, `en,it,zh`; five of your
kept recordings of 7 to 12 s, one fresh process each, under the 4 GB cap and the model lock;
`swarm-notes/wfirst.py`):

| | Load | First pass | Second, third |
|---|---|---|---|
| Before | 1.4 to 2.1 s | 0.63 to 0.70 s | 0.16 to 0.24 s |
| Warm-up on silence, built | 2.0 to 2.1 s (0.5 s of it the warm-up) | 0.23 to 0.28 s | 0.17 to 0.23 s |
| Warm-up on a real recording (upper bound) | | 0.19 to 0.21 s | |
| Processor, `small`, before | 0.8 s | 0.93 to 0.99 s | 0.80 to 0.98 s |
| Processor, warm-up on silence (not built) | 0.8 s + 0.7 s | 0.88 to 0.96 s | |

So from releasing the talk key to the words being sent, for the first recording after a
pause: about 0.4 s (`talk_tail`) + 0.68 s before, + 0.25 s now. A hold shorter than about 2
s gains nothing (the release then waits for the load either way) and loses at most 0.1 s.

**How long the voice takes to make the first part of a line** (`voice.log` since Nov 29, card,
Kokoro voices, 732 lines; `swarm-notes/fa.py`): a label or 1 to 2 words 59 ms (p90 76); 3 to 8
words 71 (98); 9 to 16 words 96 (173); 17 to 30 words 131 (208); more 182 (253). So a long
first sentence costs about 70 ms more than a short one on the card; on the processor about ten
times that.

**The first line after a break** (same lines, by the pause before them):

| Pause before the line | Lines | Late by 150 ms or more for its length |
|---|---|---|
| under 5 minutes | 621 | 10 (2 %) |
| 5 to 30 minutes | 73 | 0 |
| 30 minutes to 2 hours | 20 | 6 (30 %) |
| over 2 hours | 17 | 4 (24 %) |

Reclaim test (`swarm-notes/reclaim.py`, `warmtest.py`; the voice's libraries and model copied
to `~/sw-voice-lab` so their cached pages belong to the test alone, emptied from the cache
before each run): line after a reclaim 188 to 247 ms, about 100 major page faults; next line
47 to 62 ms. With `warm()` first: 47 to 111 ms.

**Memory each model holds** (resident memory of one process, through the hub's own classes;
`swarm-notes/mem.py`; the card's figure is the whole card's, so other programs move it):

| | After load | After 60 of your lines / 10 recordings | After one 81-word part | Card |
|---|---|---|---|---|
| Kokoro, card | 741 MB | 1,267 MB | 1,328 MB | +0.7 GB at load, +1.2 GB after 60 lines, +2.2 GB after the long part (kept) |
| Kokoro, processor | 440 MB | 659 MB | 930 MB | |
| Kokoro + its Chinese model, card | | | 2,006 MB | +2.8 GB |
| Whisper `large-v3-turbo`, card | 431 MB (peak 1,943 while loading) | 1,063 MB; 1,017 after letting go (CUDA's own) | | +2.1 GB; freed on letting go |
| Whisper `small`, processor | 571 MB | 735 MB; 452 after letting go, 124 trimmed | | |

The card's memory for Kokoro grows to fit the longest sentence it has said and stays there.
Letting it grow by what is asked (`arena_extend_strategy`) saved only 0.35 to 0.45 GB after an
81-word part, nothing after ordinary lines, same speed: not changed.

**The voice's first load** (card): model 1.2 s, first sentence ("Ready.") 1.05 s. With cuDNN's
quicker algorithm choice (`cudnn_conv_algo_search: HEURISTIC`) the first sentence took 0.55 s
and every later line the same as before (60 of your first sentences: p50 91 ms both ways). One
run each, and the load happens at session start, long before the first line: not changed.

**Languages**: the 251 distinct lines in `voice.log` since Dec 7 are all guessed English, with
and without `en,it,zh`, and all were said in English voices: no wrong guess. Your 144
recordings since Dec 7 were all heard as English. Of all 1,079 kept recordings, five short
Italian ones ("Prototipo.", "e anche pagamento") have too few Italian words for the line guess;
that only matters for lines, which come from Claude, not from you.

**Where the features of Dec 10 meet** (`swarm-notes/meet.py`: the real `KokoroEngine` and
`SpeechQueue`, a stand-in voice and a stand-in player that plays in real time, two sessions'
lines queued): a tap of the talk key after A's last word does not bring A back; a tap during
A's last part does, then B; the next line's first part made ahead is used, or made again when
another line goes first; the mute key just after A's last word counts A as heard. All as
designed.

## 4. Proposed

(in progress)

## 5. For the author to decide

(in progress)

## 6. Proposed text for TODO.md / features.md

- features.md, push-to-talk: "On the graphics card the model makes one pass on a second of
  silence as it loads, while the key is still held: its first pass after a load took 0.65 s,
  every later one 0.2 s (2026-12-13, night swarm). Not on the processor, where it saved 0.05 s
  for 0.7 s. Letting the model go after `whisper_unload_minutes` also hands the freed memory
  back to the system (`malloc_trim`): a hub-like process kept 1.4 GB of it before."
- features.md, `hub/tts.py`: "When a prompt is sent and nothing is being said, the voice makes
  one short sentence and throws it away (`SpeechQueue.warm`, 2026-12-13): after a break WSL
  takes back the cached pages of the voice's libraries, and the first line read them from disk
  (191 to 247 ms in a test in place of about 60; in voice.log 30 % of first lines after 30
  minutes away were 150 ms or more late)."
- TODO.md, step "try what is built": "After 30 minutes away, is the first spoken line as quick
  as the rest? (needs the hub's call to `speech.warm()`)."

## 7. Not checked

(in progress)
