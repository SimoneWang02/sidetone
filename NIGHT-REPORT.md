# Night report: voice (2026-12-13)

Branch `swarm/voice`. Files: `hub/tts.py`, `hub/stt.py`, `hub/language.py`, `hub/sounds.py`,
`hub/packs.py`, `hub/clone.py`, `hub/gpu.py`, `hub/sndfile.py`, `hooks/kokoro-say.py`, `clone/`.

**A slip to know first:** at about 01:15 a test harness of mine let its voice fail to load, and
the queue fell back to the system voice (espeak-ng), which may have said "A one. A two. B one.
B two." a few times through your speakers. Nothing else played. The harness now refuses any real
voice (`swarm-notes/meet.py`).

**For the orchestrator, urgent (02:20):** `/tmp`, which is memory, holds 43,026 `cs-test-*`
folders from tonight's test runs, 2.9 GB of its 7.8 GB. Each full suite run adds about 680
folders and 35 MB, and twice a test downloaded the real 338 MB model into it (01:17, 01:46).
The one-line fix in `.githooks/check.sh` and the details are in `inbox/hooks.md`. Clearing what
is there now, if you agree: `find /tmp -maxdepth 1 -name 'cs-test-*' -mmin +30 -exec rm -rf {} +`
(folders over 30 minutes old belong to finished runs). I did not delete them: they are not mine.

The point: three things got faster or lighter, each measured before and after.
- Your first recording after a pause is written down about 0.4 s sooner on the graphics card.
- The first line after a long break comes sooner, about 150 ms in my test and up to 900 ms in
  your log, once the hub session adds one call (asked; see section 2).
- Letting Whisper go after 10 idle minutes now really gives back its memory: 1.4 GB on the card's
  path, 0.46 GB on the processor's.

**Morning (06:09 to the end), the orchestrator's three jobs:**
1. The warm-up is now called: the hub warms the voice when a prompt is sent (bd25114), with a
   test through a real hub. Nothing is left for the merge.
2. The talk-key test the scout flagged was already mended last night (2074042); I kept the
   queue's order, because "Sent." answers what you just did (section 5, item 3).
3. Hunt where features meet: one real bug, fixed. An Italian line quoting an English title was
   guessed English (your own line, in voice.log), and an English line quoting an Italian reply
   was guessed Italian (c14c1e0). Nothing else real; two tiny races written down, not fixed.
4. Review of the hub's Roll Call (0c5568b) against the speech queue: two faults. Pressed again
   while you hold the talk key, it was said twice, the old one first: fixed in my queue
   (ce5bb97). Answering a session it named brings it back, now false ("Docs needs you" after
   your "Yes"): the one-line fix is the hub's, sent to `inbox/hub.md` with its test.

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
   2.5 s (`hub/talk.py:62`). Fixed by the hub session on `swarm/hub` (`Talk._unload_later`).
5. **A test that fails on a busy machine** (`tests/test_clone.py:265`, found by the scout
   session): a race in the test, not the product. **Fixed.**
6. **Cross-review of the overlay's commits** (asked by the orchestrator at 02:25; details in
   `inbox/overlay.md`): no bug. The refused-hotkey tests fail on the code before (1 fail, 3
   errors) and pass after; the "placed again" picture check fails before (the bar stays where
   it was pushed) and passes after, run under the shared picture lock. The still lights cannot
   miss a change: lively and calm now draw and redraw alike under Reduce Motion, as calm already
   did. Two small notes there: a key spelled another way by hand in config.json ("Esc" for
   "Escape") is not seen as a clash; and, older, with three monitors the bar follows the
   monitors' order, not the one it was on, when one is unplugged (not tried).

7. **Roll Call against the queue** (the hub's new key, swarm/hub 0c5568b, reviewed at the
   orchestrator's asking). (a) Pressed again during a talk-key hold, it was said twice after
   the hold, the old one first: `SpeechQueue.drop_src` (`hub/tts.py`) forgot a source's queued
   and current lines but not the one the talk key cut. The same held for Say It Again and voice
   previews. **Fixed** (ce5bb97). (b) Press it, then hold the talk key to answer the session it
   named: after the hold it is said again in full, now false ("Docs needs you. Api is
   working.", then "Allowed."). A cut line comes back unless it is the answered session's, and
   the roll call belongs to none. **Sent to the hub** with a failing test and a one-line fix
   (`drop_src("roll_call")` after the pause in `talk_start`; it needs ce5bb97), tried in a
   scratch copy of 0c5568b. Twice fast, voice off for all, a copied default voice: no fault.
8. **The language guess was swayed by quoted words.** `hub/language.py` `guess`. Your line
   'Fatto: il sottotitolo ora è "What does an A on the door really tell you?" su due righe, e ho
   ribilanciato i margini dentro la lente.' was guessed English: the five English words of the
   quoted title outweighed the Italian ones. It was said in Italian only because the session
   had marked it. The other way round, an English line quoting an Italian reply ('The Italian
   reply now says "Ho aggiunto il test e funziona".') was guessed Italian, so the Italian voice
   would read English. **Fixed** (c14c1e0).
9. **Small, not fixed: a voice list rebuilt in place.** `hub/tts.py` `reload_piper` (and
   `zh_voices` after `reload_zh`) empty the list and fill it again. A line that starts in those
   few milliseconds in a Piper or Chinese voice is said in the fallback voice. It happens only
   right after a language pack is installed in the settings window or `sidetone languages`
   changed something, and only if a line starts in the same millisecond or so. Not worth a
   change.
10. **Small, the hub's file, not sent:** `hub/permissions.py:312` (`reload_languages`) replaces
   the Whisper object without letting the old one go through `unload()`, so its freed memory is
   not handed back (`malloc_trim`). Only after `sidetone languages` changes the model, and the
   new model mostly reuses that memory. Not worth a change.

## 2. Built

| Commit | What | Proof |
|---|---|---|
| 521bea6 | On the card, Whisper makes one pass on a second of silence as it loads (while the key is held) | `tests/test_voice_edges.py` `TheFirstPassAfterALoad` fails without it (`[] != [(16000, False)]`). First pass after a load, same 5 recordings, fresh process each: median 0.68 s before (0.63 to 0.70), 0.25 s after (0.23 to 0.28) |
| 1e5410f | Letting Whisper go hands the freed memory back (`malloc_trim`) | Hub-like process after letting go, three times: 3.03 to 3.17 GB before, 1.74 GB after (card); 1.09 to 1.15 GB before, 0.66 to 0.72 GB after (processor). The trim takes 0.03 to 0.07 s, in the timer's thread |
| 49408c1 | `SpeechQueue.warm()`: one short sentence made and thrown away, unless a line is being said or waits | `WarmingTheVoice` (3 tests, fail without it). After a reclaim, the next line: 191 to 247 ms without, 47 to 111 ms with `warm()` 1.5 s before (two runs of five lines each, the real engine) |
| 8cb8289 | `warm()` does nothing within 5 minutes of a sentence made (asked by the orchestrator and the hub session: the hub calls it at every prompt, and on a processor-only machine each throwaway sentence is real work) | `WarmingTheVoice.test_not_within_five_minutes_of_a_sentence_made` fails without it. The threshold from `voice.log`: under 5 minutes 2 % of first lines were late, after 30+ minutes 27 % |
| 3e9376e | `warm()`: only Kokoro's own lines count as recent (not a copied voice, Piper, Chinese or a recording played in the settings window), and the five minutes are read under its lock (two prompts at once made it twice). From the overlay session's review | Two new tests in `WarmingTheVoice` fail without it (`[] != ['Ready.']`; two sentences for one). A third covers the queue's other half, no warm-up while a line waits: it fails with that check taken out |
| 1ba13e4 | A recording with nothing in it keeps the last language (`stt.py` `_transcribe`): the voice filter left nothing, no language was found, but the last recording's certainty stood, so the language last heard became none and the next short unsure recording was no longer leaned to it. Older than tonight; found by the overlay session's review | `test_languages.py` `test_a_recording_with_nothing_in_it_keeps_the_last_language` fails without it (`('', '') != ('', 'it')`). The overlay session saw it on the real model: `last = "it"`, two seconds of silence, then `last == ""` |
| 2074042, 01deb92 | `tests/test_voice_edges.py`: three talk-key tests no longer race the speech worker (two waited a fixed 50 ms for a line to start; one expected an order that holds only if the worker took the line at once). Flagged by the scout session | The scout's `late_start.py` (worker started late): before, 1 failure at 20 ms and 3 at 300 ms; after, none at 20 ms, 300 ms or 1 s; three normal runs OK. My other test files pass it at 300 ms. My first version waited for the queue to take the line, not for the engine to begin it; the full suite refused that push (the cut line said once), and 01deb92 waits for the engine. Then four copies at once, three times: all OK |
| bd25114 | The hub calls `speech.warm()` when a prompt is sent (the one line in `hub/hub.py`, `_apply`, after `s.turn_started` is set; asked by the orchestrator, agreed by the hub session) | `test_voice_edges.py` `APromptWarmsTheVoice`: three prompts through a real hub; the first warms, the second (within five minutes) does not, the third (after them) does. Fails without the line (`[]`). Full suite passed on push |
| c14c1e0 | Language guess: quoted text is left out of the vote, unless nothing else is left | `test_languages.py`: `test_an_italian_line_quoting_english_is_italian` (your line, and one more) and a new English line in `ENGLISH` both fail without it. On all 2,277 distinct lines in `voice.log`, old guess against new, with and without `en,it,zh`: only your line changes, to Italian |
| ce5bb97 | `SpeechQueue.drop_src` also forgets the line the talk key cut, as `drop_session` already did | `test_voice_edges.py` `DroppedByItsSource` fails without it (`['Api is working.', 'Api is working.', 'Two are working.']`). Through the hub's real Roll Call (scratch copy of swarm/hub 0c5568b): said twice before, once after |
| 76b500a | `tests/test_clone.py`: the clone test waits for the redraw back to Voices, not any redraw (a race in the test, found by the scout session) | The scout's `repro_clone.py` (on `swarm/scout`) fails every time before, passes 3 of 3 after; all of `test_clone.py` passes |

**`warm()` is called by the hub** since bd25114 (it was asked of the hub session at night, but
could not be built on its branch, where the method does not exist). The hub session's note "for
the merge" about that line is now done here; at the merge, keep one copy of the line.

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

**The warm-up does not change the language heard**: 4 of your Italian and 4 English recordings
through the changed code, the first one right after the warm-up: all 8 heard as kept.

**Where the features of Dec 10 meet** (`swarm-notes/meet.py`: the real `KokoroEngine` and
`SpeechQueue`, a stand-in voice and a stand-in player that plays in real time, two sessions'
lines queued): a tap of the talk key after A's last word does not bring A back; a tap during
A's last part does, then B; the next line's first part made ahead is used, or made again when
another line goes first; the mute key just after A's last word counts A as heard. All as
designed.

## 4. Proposed

Sound samples, made by the real voice in a silent lab process and written to files (nothing
played): `~/personal/sidetone-swarm/pictures/voice/`.

1. **Start a long first sentence at its first comma.** Who it helps: everyone without an NVIDIA
   card, a lot; you, barely. The first part of a line is what you wait for; a long first
   sentence takes longer to make. Of your 2,052 distinct first sentences, 1,069 have 12 words
   or more and a comma after the fourth word. On 30 of them: the processor made the whole
   sentence in 1.6 s (p50, the machine busy with five other sessions' tests), the part up to
   the comma in 1.0 s; the card 108 ms against 77. The cost: the sentence is said in two
   pieces, so its tune may break at the comma. Listen: `split-1-today.ogg` against
   `split-1-at-comma-50ms.ogg` and `-150ms.ogg` (the pause put at the comma), and `split-2-*`.
   Setting: "Start Long Sentences Sooner", Off (today), On the Processor Only, Always. Size:
   about 15 lines in `tts.sentences` or `KokoroEngine.speak`, and a test.
2. **A shorter pause after a session's spoken name.** Who it helps: anyone with several sessions
   (the name is said before each line). Today about 350 ms of silence after "sidetone." and
   240 ms after "lights out." (Kokoro ends a short word with 170 to 220 ms of its own silence,
   then the 150 ms between parts); joined, 100 ms. Listen: `name-sidetone-today.ogg` against
   `name-sidetone-joined.ogg`, and `name-lights-out-*`. Setting: "Pause After the Name",
   Today's or Short. Size: about 10 lines in `KokoroEngine.speak`.
3. **Let the Chinese voice go when unused.** Who it helps: someone who installed Chinese and
   rarely hears it (your last Chinese line was Dec 6). It is loaded at every hub start and holds
   0.7 GB of memory and about 0.6 GB on the card; on a card shared with a game that is room the
   game lacks. Setting: "Free the Chinese Voice After", minutes, 0 = keep it (today). The cost:
   the first Chinese line after it was let go waits for a load (5.3 s measured before). Size:
   a timer like Whisper's, about 15 lines.

Measured and not proposed: Kokoro's smaller model files are slower here (fp16 on the card 167
ms p50 against 89; int8 on the processor 3.7 s against 0.83). cuDNN's quicker algorithm choice
only shortens the first load (section 3). The 39 ms of silence Kokoro starts each part with is
below what you said is heard (50 ms, Dec 7).

## 5. For the author to decide

1. **Release Delay (`talk_tail`) 0.4 s → 0.2 s.** I recommend it. It is now the largest part
   of the time from releasing the talk key to your words being sent (0.4 s of about 0.65 s on
   the card). In your 1,079 kept recordings, speech had ended at least 0.47 s before the
   recording's end in 95 %, and 0.8 s in the median: you let go about 0.4 s after your last
   word. With 0.2 s, 2 recordings (0.2 %) would have lost up to 40 ms of their last sound; 19
   others have noise all through the end (their words end cleanly). The loud blip 50 to 150 ms
   after you let go, in most recordings, is the key's own click. It is a setting already: try
   it in the window (Release Delay) and listen for a clipped last word.
   (`swarm-notes/tail.py`, silero's voice filter on each recording.)
2. **A cut line whose session said something newer meanwhile.** Talking to B cuts A's line; if
   A says something new while you talk, both are said afterwards: the old one first, or after
   the new one when the new one is a "needs you". Two rules meet here (a line cut by the talk
   key comes back; a session's newer line replaces its waiting one) and nothing says which
   wins. I recommend the second: drop the cut line when its session has a newer line that is
   not a hub answer. Rare (A must start a new turn during your hold). Reproduce: put A's line,
   `pause()`, put A's newer line, `resume(answering="b")`: said A old, A old, A new.

3. **Which goes first, "A is done." or "Sent."?** (The scout's latent test, the orchestrator's
   morning job 2.) You hold the talk key for session A, A's turn ends meanwhile with "A is
   done.", you let go, your words are sent to A and "Sent." confirms them (only with Talk
   Feedback set to words; the default plays a sound at once). Today: "A is done." first almost
   always, because the voice comes back the moment you let go and writing your words down
   takes 0.2 s or more; "Sent." first only when both are still waiting, because the hub's own
   short answers jump ahead of a session's summary. I kept it as it is: "Sent." answers what
   you just did, and a summary that has already started is not cut for it. The test accepts
   both orders (2074042, last night); with the speech worker 20 ms and 300 ms late it passes
   (the scout's `late_start.py`, this morning).

## 6. Proposed text for TODO.md / features.md

- features.md, push-to-talk: "On the graphics card the model makes one pass on a second of
  silence as it loads, while the key is still held: its first pass after a load took 0.65 s,
  every later one 0.2 s (2026-12-13, night swarm). Not on the processor, where it saved 0.05 s
  for 0.7 s. Letting the model go after `whisper_unload_minutes` also hands the freed memory
  back to the system (`malloc_trim`): a hub-like process kept 1.4 GB of it before."
- features.md, `hub/tts.py`: "When a prompt is sent, nothing is being said and no sentence was
  made in the last 5 minutes, the voice makes one short sentence and throws it away
  (`SpeechQueue.warm`, `KokoroEngine.QUIET`, 2026-12-13): after a break WSL
  takes back the cached pages of the voice's libraries, and the first line read them from disk
  (191 to 247 ms in a test in place of about 60; in voice.log 30 % of first lines after 30
  minutes away were 150 ms or more late)."
- features.md, the language of a spoken line: "Words in quotation marks ("…" or “…”) are left
  out of the guess unless nothing else is left: an Italian line quoting an English title was
  guessed English, and an English line quoting an Italian reply Italian (2026-12-13, night
  swarm; on all of voice.log only that one Italian line changed)."
- TODO.md, step "try what is built": "After 30 minutes away, is the first spoken line as quick
  as the rest? (the hub warms the voice at each prompt since 2026-12-13)."

## 7. Not checked

- Left on disk on purpose: `~/sw-voice-lab` (5.0 GB: copies of the voice's libraries and
  models, which `swarm-notes/reclaim.py`, `warmtest.py` and `evict.py` measure with). Delete it
  once nobody needs to measure again: `rm -rf ~/sw-voice-lab`.
- Nothing was heard tonight: the samples are for your ears. Whether the reclaim explains every
  slow first line after a break is not proven; a game on the card explains Dec 12 evening.
- The real time from a speak tag to sound at your speakers: `heard` in `voice.log` comes from a
  recorder of the speakers' output that delivers in bursts of about 170 ms, so it includes up to
  that much of its own delay. The speakers' link is put to sleep after 5 s of silence
  (`module-suspend-on-idle` on WSL's sound server) and woken by each line; I could not time
  that waking without sound.
- The warm-up's real effect after a real break: my test forces the reclaim; tomorrow's
  `voice.log` after the hub's call is added will say.
- Whether Whisper's load at key-down is slower after a break (its 1.6 GB file read from disk
  again): two cold loads took 4.3 s and 2.0 s, two warm ones 2.8 s and 3.1 s, on a busy
  machine. Inconclusive.
- Processor timings tonight ran with a load average of 18 to 27 (other sessions' tests): the
  ratios hold, the absolute numbers are high.
