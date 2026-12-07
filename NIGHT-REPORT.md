# Night report: voice (speech out and in)

Branch `night/voice`. Files: `hub/tts.py`, `hub/stt.py`, `hub/sounds.py`, `hub/sndfile.py`,
`hub/packs.py`, `hub/language.py`, `hub/clone.py`, `hub/gpu.py`, `clone/`.

The point first: six bugs fixed, each with a test that fails without the fix. The worst for a
user: a long push-to-talk recording could take gigabytes of memory, and English lines could
be spoken in another language's voice or replaced by a notice. The speech queue itself held
up. From speak tag to sound takes about 380 ms here, and two thirds of that is the audio
player, not the voice or the hub.

## 1. Found

Ranked by how much it would hurt a user.

1. **A long push-to-talk recording could run the machine out of memory.** `hub/stt.py:301-318`
   (`_runs`). When Whisper is unsure of a long recording's language (4 s or more, under 0.9
   sure, more than one language named), the hub looks at each stretch of speech between
   pauses. It put all of them through the model in one batch, each padded to 30 s of sound.
   On the processor's `small` model a 59 s take with 20 stretches peaked at 3,335 MB, 2.7 GB
   more than the model itself. A 285 s take (three long recordings joined, in tonight's
   Whisper timing) reached 10 GB and the kernel killed it, and this session with it. So
   **yes, a bug in hub code, not only in the test**: in real use the hub would be killed, or
   on the graphics card run out of its memory and answer "Didn't catch that". It needs a
   long take (the author's longest kept is 129 s; 7 of 940 are over a minute) on a machine
   where Whisper is unsure of the language. **Fixed**: one stretch at a time, 790 MB peak.
2. **English lines spoken in another language's voice, or replaced by a notice.**
   `hub/language.py:31-43` (the word lists), `:55-59` (the scripts). A line with no `lang`
   mark is guessed from its words. Words English shares with Italian, French and the others
   counted as votes: "CI passed: non-zero exit fixed, two per run." was guessed Italian (ci,
   non, per), "AI review done: two bugs, plus a slow test." French (ai, plus). For an
   English-only user the hub then said "Answered in French, which is not installed." in place
   of the line. An English line quoting a Chinese word (已发送, seen in `voice.log` on
   2026-11-20) was guessed Chinese. **Fixed.** Checked for Italian and Chinese (the
   orchestrator's review): see section 3.
3. **Push-to-talk: two recordings close together could mix up their language.**
   `hub/stt.py:250` (`transcribe`). A second hold can end while the first is still being
   written down (`talk_start` does not wait for `_transcribing`). The language heard lives on
   the `Transcriber` and on `Named`; the second call reset it while the first was in the
   model, so an Italian recording came back heard as English: "Sent." in the wrong language, a
   side question answered in English, the "last language" lean set wrong. **Fixed.**
   Left for the hub session (inbox `hub.md`): `talk.py` reads `transcriber.marked` a few lines
   after `transcribe` returns, so a second recording finishing inside that gap would hand its
   words to the first session. Very unlikely now, but reading the results into locals at once
   closes it.
4. **Clone a Voice: an uploaded stereo recording could not be used.** `hub/sndfile.py:52` (before the fix)
   refused any file with two channels ("... is not mono"). Upload offers .wav, .flac and .ogg,
   and most recordings made on a phone or another program are stereo: the file showed 0 s of
   speech, its ▶ was silent, Hear It failed with "is not mono". **Fixed** (channels averaged).
5. **A line heard to the end can be said again.** `hub/tts.py:461-464` and `:682`. After the
   last word, `KokoroEngine.speak` still writes 0.3 s of silence (TAIL) and waits for the
   player, so the line stays "current" for about 0.4 s after it is heard. A press of the talk
   key in that moment (a tap to move to the next session, or a hold for another session) cuts
   it, and on release `resume` says the whole line again. Not fixed: when a line counts as
   heard changes what is heard (section 4).
6. **The mixed-language check is slow on the processor.** `hub/stt.py:315`. Each stretch costs
   a full 30 s pass through Whisper's encoder: 0.63 s each on the processor's `small`, so an
   unsure 59 s take spends 12.7 s on the check alone; one 17 s Italian clip took 7.3 s in all
   (1.4 s on the card). Not fixed (section 4).
7. **Small ones, not fixed:**
   - `hub/tts.py:694-696` `resume` adds the whole quiet time to every queued line, also to lines
     that arrived during it, so `voice.log` shows negative waits (`waited=-12760ms` at
     00:10:05 tonight). Only the log and a slightly longer `max_age` for those lines.
     **Fixed** (fb20734).
   - `hub/tts.py:503-516` `CommandEngine.speak` (the system-voice fallback) checks for a stop
     only before starting its process: a stop that lands between the check and the process
     start is lost and the line plays whole. A window of milliseconds.
   - `hub/packs.py:233` `add_zh_voices` leaves `voices-v1.1-zh.bin.part` behind when the disk
     fills while it writes (the error itself reaches the window).
   - `hub/packs.py:309` the Piper program is unpacked in place: a full disk in the middle can
     leave `piper/piper` there without its libraries, and the next install then skips the
     program. Not reproduced (it needs the 26 MB archive and a full disk).

## 2. Fixed

| Commit | What | Test (fails without the fix) |
|---|---|---|
| ed52ad3 | Language guess: shared English words left out, a script weighed against the Latin words | `tests/test_languages.py` `GuessingALineWithNoMark`: Italian for the CI line, the French notice for an English-only user |
| f0bf178 | Language guess: a Chinese character counts as half a word, so Chinese lines full of code words stay Chinese | same class: "修好 overlay settings bug。" went English after ed52ad3 |
| 9fd0efa | Transcriptions take turns (`Transcriber._busy`) | `tests/test_voice_edges.py` `TwoRecordingsAtOnce`: `{'Ciao.': 'en'}` |
| 698f4aa | Stereo files read as one channel | `tests/test_clone.py` `test_an_uploaded_stereo_recording_is_heard_as_one_channel`: `OSError: ... is not mono` |
| 359ed30 | A long take's stretches go through Whisper one at a time | `tests/test_voice_edges.py` `ALongMixedRecording`: `60 != 1 : [60]` |
| fb20734 | After talking, a queued line gets only the quiet time it waited | `tests/test_voice_edges.py` `TalkingWhileLinesWait`: `-0.30 not greater than or equal to 0.0` |

## 3. Measured

**Where the time goes from a speak tag to the first sound** (the attention-latency story):

| Step | Time (median) | How measured |
|---|---|---|
| `hooks/display.sh` with a tag, to a silent hub | 7.4 ms (p90 7.9) | 60 runs of the real hook against a private silent hub (`SIDETONE_TTS=null`) |
| Hub: tag in to `engine.speak` | 0.3 ms one session; 0.65 ms six sessions with a stand-in overlay (p90 0.74) | 200 lines in process, `NullEngine` timed |
| Synthesis of the first part, graphics card | 75 ms first sentence (p90 120); 36 ms for a label | real Kokoro, 40 real first sentences from `voice.log` (median 14 words), best of 2, written to memory |
| Synthesis of the first part, processor | 641 ms first sentence (p90 1,118); 190 ms for a label | same |
| Player: sound handed over to sound at the speakers' monitor | about 260 ms | the author's `voice.log` since Dec 1 (157 streamed lines): `heard` p50 373 ms minus `first_audio` p50 114 ms |

So on this machine, about 380 ms from tag to sound, and **two thirds of it is the player**, not
the voice. 100 ms of it is the silence written before each line on purpose (`LEAD`, so WSL's
link to the speakers is awake); the other ~160 ms is the speakers' buffer under WSL (130 ms per
the measurement in `tts.Meter`'s comment) and starting `paplay` (the split is inferred, not
measured apart). On a machine without an NVIDIA card the first sentence dominates (0.64 s).
The hub is not worth speeding up.

**Whisper, through the hub's own `Transcriber`** (`en,it,zh`, 28 of the author's kept
recordings from 1.7 to 29 s, 24 English and 4 Italian, each once after a warm-up):

| | Seconds of work per second of speech | Clips under 3 s | 3 to 10 s | 10 s and more | Words marked unsure (`whisper_unsure` 0.4) |
|---|---|---|---|---|---|
| Graphics card, `large-v3-turbo` | 0.037 | 0.14 s | 0.18 s | 0.23 s (max 1.38) | 19 of 510 (3.7 %) |
| Processor, `small` | 0.166 | 0.77 s | 0.88 s | 1.03 s (max 10.5) | 28 of 519 (5.4 %) |

The language heard matched the kept one on all 28. The slow ones are the mixed-language
check (finding 6). Edge cases, both models: an empty recording, 0.2 s and 1 s of silence,
0.3 s of a tone and 5 s of hiss all came back empty in 10 ms or less, nothing invented, no
error. On the card a 285 s take took 3.4 s.

**The stretch check's memory** (`_runs` on a 59 s recording with 20 stretches, processor's
`small`, each run alone under a 4 GB cap, peak resident memory): all at once 3,335 MB in
16.7 s; four at a time 1,207 MB in 14.5 s; one at a time 790 MB in 12.7 s (the model alone
652 MB). Checked against the old way on a 30 s recording with 8 stretches: the same language
for each, likelihoods equal to two decimals.

**The language guess** over the 2,032 distinct lines in the author's `voice.log`, with no
languages named and with `en,it,zh`, before ed52ad3 and after f0bf178:

| | Before | After |
|---|---|---|
| Lines guessed Italian (`en,it,zh` / none named) | 106 / 105 | 106 / 105 |
| Lines guessed Chinese | 11 | 10: the eleventh is the English line quoting 已发送 |
| Lines whose guess changed | | only that one |

Eight made-up Chinese lines full of code words ("用 git push origin night/voice 推送了。"):
all eight Chinese before and after (two of them went English with ed52ad3 alone, fixed in
f0bf178).

## 4. For the author to decide

1. **When does a line count as heard?** (finding 5) I recommend: a line cut after its last
   part has been handed to the player and that part's sound has had time to play is not said
   again. It would end the repeat of a line you just heard when you tap to move on. The cost:
   it needs the player's buffer timing right, or a cut last word would not be repeated. Try
   it by ear.
2. **The 100 ms of silence before each line** (`LEAD`). It is a third of the player's time.
   It was set because 50 ms scratched through AirPods. Worth one more listen with today's
   larger buffer: if 50 ms is clean now, every line starts 50 ms sooner. I would not change it
   without your ears.
3. **The next line made while this one plays.** With several sessions, line two is only made
   once line one has finished: a pause of 75 ms on the card, 640 ms on the processor, plus
   the player's start. Making the next line's first part during the current one would close
   most of that gap. A new behaviour, so not built.
4. **The mixed-language check on the processor** (finding 6). Options: skip it on the
   processor for takes over a minute, or cut each stretch to the length Whisper needs
   instead of 30 s (needs checking that CTranslate2 accepts shorter input). I recommend the
   first as a setting's default; the second only if it is measured to work.

## 5. Proposed text for TODO.md / features.md

- features.md, language guess: "Words English shares (per, non, CI, AI, plus, OS, con, y,
  era, dove, del, des, du, em, sim) are not counted. Chinese, Japanese or Hindi characters
  decide only when there are at least half as many of them as words in Latin letters: an
  English line quoting 已发送 stays English, a Chinese line full of code words stays Chinese
  (2026-12-07)."
- features.md, push-to-talk: "Recordings are written down one at a time (`Transcriber._busy`):
  the language heard is kept between steps. The mixed-language check puts each stretch through
  the model on its own: all at once took 2.7 GB more for a minute's take (2026-12-07)."
- features.md, Clone a Voice: "Uploaded recordings may be stereo: the channels are averaged
  (2026-12-07)."
- TODO.md, step "try what is built": "Tap the talk key right after a line ends: is the line
  said again? (night report, voice, finding 5)."
- docs/dev/facts.md, latency: the table in section 3.

## 6. Not checked

- The queue with a real overlay and real sound: tonight nothing could play aloud, so the
  player's share is read from `voice.log`, not measured fresh.
- Kokoro's Chinese model and Pocket TTS (cloned voices) timings: one model at a time and the
  memory limit; their numbers in `voice.log` (Piper 493 ms first audio, clone 440 ms) are
  older.
- A download cut halfway or a full disk against a real server: read through instead
  (`fetch` catches `OSError` and checks size and hash; the window catches the rest).
- `hub/gpu.py`, `hub/sounds.py` and `clone/` were read, not tested further: nothing found.
- The first Whisper timing ran the machine out of memory (finding 1) and took this session
  down at 00:39; the numbers above come from the clips that finished before the long one.

## 7. Cross-review of overlay

The orchestrator asked at 05:25 for a read-only review of `night/overlay`'s four code fixes. I
ran them on a `git archive` copy in my scratchpad. **No fix is wrong.** The details went to
`inbox/overlay.md`.

- `9fbaadf` (VS Code extension: only the latest `listen()` sends). Its test fails without the
  fix (`[101] != [101, 102]`) and passed 3 of 3 runs with it. The hub is never left without a
  request: the latest call always sends, and as before, a terminal opening or closing drops the
  request it held.
- `ceb9937` (settings window leak: a `Popup` subclass in place of `AddValueChanged`). It
  behaves the same: the base `OnPropertyChanged` runs Popup's own open/shut first, as before,
  and a click outside shuts the list through the same path. No other refresh leaves a timer
  running.
- `407d49c` (3 ms floor on the frame step). It cannot starve anything: steps keep coming while
  motion runs, and each timed end is seen at most 3 ms late. One limit to its message: "skips
  no frame up to 240 Hz" holds only for evenly spaced frames. On the author's 200 Hz screen, a
  frame more than 2 ms late makes the next one skip: one 5 ms frame shows twice, too short to
  see. The overlay session's planned morning check, with the display on, settles it.
- `030b792` (compile test). It really compiles: with `Overlay.cs` broken on purpose it fails
  with the compiler's error, and whole it takes 0.26 s.
- Found on the way, older than tonight: in the settings window, a Reset or Remove asked a
  second time can be cancelled early by the first ask's 4 s timer (`Overlay.cs:2109`,
  `:2316`). Then one more click is needed, so it fails safe.
