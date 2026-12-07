# Night report: voice (speech out and in)

Branch `night/voice`. Files: `hub/tts.py`, `hub/stt.py`, `hub/sounds.py`, `hub/sndfile.py`,
`hub/packs.py`, `hub/language.py`, `hub/clone.py`, `hub/gpu.py`, `clone/`.

The point first: nine bugs fixed, each with a test that fails without the fix. Three of them
came from the overlay session's review of this branch. The worst for a user: a long
push-to-talk recording could take gigabytes of memory, and English lines could be spoken in
another language's voice or replaced by a notice. The speech queue itself held up. From speak
tag to sound takes about 380 ms here, and two thirds of that is the audio player, not the
voice or the hub. The slowest voice is a copied one: a first sentence takes 1.0 s to make,
and streaming it would start the sound after 0.08 s (section 4). Of ten tests of push-to-talk
against other features, four fail, on three problems. Two are in the hub's code and went to the
hub session: a prompt answered by voice can be asked again, and the cancel key stops a
session's work while "Clear?" is on screen. One is in mine: a feedback word said twice, for
you to decide (section 8). The hooks session's later fixes hold; the worst gap left there is that
`sidetone mode-events on` writes its secret into files anyone on the machine can read (section 9).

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
   orchestrator's review): see section 3. The overlay session's review then found short ones
   still guessed Chinese: "Renamed the label to 设置." (two characters, four words).
   **Fixed** (0035cde): English's own small words (the, to, now) now count against a script.
   One made-up line goes the other way: "提示写的是 "Do you want to allow this?"" (a Chinese
   lead-in to a quoted English question) is now read in English. None of the real lines
   changes. A limit left: a longer quoted word still wins. "The word नमस्ते means hello." is
   guessed Hindi, because each of its 6 letters and vowel signs counts as a character. It was
   Hindi before tonight too, and no such line is in `voice.log`.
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
   - Same place, older than tonight (from the overlay session's review): the model is freed
     10 minutes after the last recording (`whisper_unload_minutes`). That timer is cancelled
     only when the next recording has been written down, so it could fire during one, and
     `unload` (`hub/stt.py:244`) set the model to None mid-pass. The words were lost: "'NoneType'
     object has no attribute 'transcribe'", then "Didn't catch that". **Fixed** (32d3d41):
     `unload` waits for the recording in hand. Its other caller, a change of `whisper_device`
     in the window, now waits too, at most for one pass; told to the hub session.
4. **Clone a Voice: an uploaded stereo recording could not be used.** `hub/sndfile.py:52` (before the fix)
   refused any file with two channels ("... is not mono"). Upload offers .wav, .flac and .ogg,
   and most recordings made on a phone or another program are stereo: the file showed 0 s of
   speech, its ▶ was silent, Hear It failed with "is not mono". **Fixed** (channels averaged).
   The overlay session's review noted the averaging ran in float64: reading a 10-minute 48 kHz
   stereo file then peaked at 416 MB, more than the speech cut after it (306 MB). An hour
   would be about 2.3 GB (scaled from 10 minutes), in the hub. **Fixed** (6500ab8): float32 gives the same samples,
   and the peak is now 306 MB, as for mono. Any long upload is still read whole: an hour of
   mono needs about 1.7 GB in the clone steps, as before tonight. Capping what is read would
   change what the meter shows, so it is left for the author.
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
| 0035cde | Language guess: English's small words count against a script, so a short English line quoting 设置 stays English | `tests/test_languages.py` `GuessingALineWithNoMark`: `'zh' != ''` |
| 32d3d41 | Freeing the Whisper model waits for a recording being written down | `tests/test_voice_edges.py` `FreeingTheModelWhileItWorks`: `'NoneType' object has no attribute 'transcribe'` |
| 6500ab8 | Stereo uploads averaged in float32: half the memory, the same samples | `tests/test_clone.py` `test_a_long_stereo_upload_is_read_in_little_more_memory_than_its_samples`: peak 3.5 times the samples, under 3 wanted |

f0bf178's message says a character "counts as half a word"; the code weighs it as two words,
as its docstring says. The message can't be corrected without rewriting a pushed commit.

## 3. Measured

**Where the time goes from a speak tag to the first sound** (the attention-latency story):

| Step | Time (median) | How measured |
|---|---|---|
| `hooks/display.sh` with a tag, to a silent hub | 7.4 ms (p90 7.9) | 60 runs of the real hook against a private silent hub (`SIDETONE_TTS=null`) |
| Hub: tag in to `engine.speak` | 0.3 ms one session; 0.65 ms six sessions with a stand-in overlay (p90 0.74) | 200 lines in process, `NullEngine` timed |
| Synthesis of the first part, graphics card | 75 ms first sentence (p90 120); 36 ms for a label | real Kokoro, 40 real first sentences from `voice.log` (median 14 words), best of 2, written to memory |
| Synthesis of the first part, processor | 641 ms first sentence (p90 1,118); 190 ms for a label | same |
| Player: sound handed over to sound at the speakers' monitor | about 260 ms | the author's `voice.log` since Dec 1 (157 streamed lines): `heard` p50 373 ms minus `first_audio` p50 114 ms |

**The other voices** (measured at 05:45, one model per process under a 4 GB cap, nothing
played; the time to make the first sentence, which is when its sound can start):

| Voice | Load | First line after load | Label | First sentence p50 (p90, max) | Work per second of sound |
|---|---|---|---|---|---|
| Kokoro Chinese, graphics card | 2.9 s | 1.35 s (word lists) | 35 ms | 99 ms (158, 259) | 0.024 |
| Kokoro Chinese, processor | 2.0 s | 0.58 s | 317 ms | 645 ms (883, 1,206) | 0.166 |
| Pocket TTS (copied voice), processor | 0.5 s | 2.1 s (the voice's state, once per voice) | 276 ms | 1,036 ms (1,813, 2,615) | 0.222 |
| Pocket TTS, streamed (not how the hub uses it) | | | | first piece 79 ms (p90 98) | |

The Chinese lines: the 10 of `voice.log` guessed Chinese plus 8 made-up ones (18, best of 2).
Pocket: 20 real English first sentences, a voice copied from 13.6 s of Kokoro's `am_michael`
(not the author's voice), peak 1.2 GB. The text-to-sounds step of the Chinese voice
(misaki, with English words in it) costs about 1 ms. `voice.log`'s older figure for copied
voices (440 ms) is for the short preview line "Hello, ...", not a real first sentence. The live
hub's Chinese lines show `first_audio` p50 361 ms (28 lines): between the card's and the
processor's numbers. Which one each line ran on is not logged.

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
5. **Stream copied voices.** A copied voice makes its whole first sentence before any sound:
   1.0 s typically, 1.8 s for a long one. Pocket can hand over its sound in pieces
   (`generate_audio_stream`): the first piece comes after 79 ms, and it makes sound four
   times faster than it plays, so the rest keeps ahead. I recommend it: about a second sooner
   on every line in a copied voice. It changes how `speak` feeds the player, and the joins
   between pieces must be checked by ear, so it was not built tonight.
6. **Should a cut feedback word come back?** (section 8.3) A line cut by the talk key is said
   again afterwards. For "Sent.", "Queued.", "Allowed." and "Denied." that repeats an answer
   to something already done: three "Sent." for two recordings. I recommend not bringing back
   a cut line of the kinds "allowed" and "denied" (`tts.FEEDBACK` without "notice": a side
   question's answer is a notice and must come back). The hints said the same way ("It has
   background work. Press the end key again to end it.") would then not come back either,
   but they stay on the banner. A one-line change in `SpeechQueue.resume`, with the test
   ready in `night-notes/where-features-meet.py`.

## 5. Proposed text for TODO.md / features.md

- features.md, language guess: "Words English shares (per, non, CI, AI, plus, OS, con, y,
  era, dove, del, des, du, em, sim) are not counted. Chinese, Japanese or Hindi characters
  decide only when there are at least half as many of them as words in Latin letters, and
  more than twice as many as English's own small words (the, to, now): "Renamed the label to
  设置." stays English, a Chinese line full of code words stays Chinese (2026-12-07)."
- features.md, push-to-talk: "Recordings are written down one at a time (`Transcriber._busy`):
  the language heard is kept between steps. The mixed-language check puts each stretch through
  the model on its own: all at once took 2.7 GB more for a minute's take. Freeing the model
  after `whisper_unload_minutes` waits for a recording being written down (2026-12-07)."
- features.md, Clone a Voice: "Uploaded recordings may be stereo: the channels are averaged
  (2026-12-07)."
- TODO.md, step "try what is built": "Tap the talk key right after a line ends: is the line
  said again? (night report, voice, finding 5)."
- docs/dev/facts.md, latency: the two tables in section 3 (tag to sound; the other voices).
- TODO.md, step "small extras" (if the author agrees, section 4.5): "Stream copied voices:
  Pocket's first piece after 79 ms in place of the whole first sentence after 1.0 s."

## 6. Not checked

- The queue with a real overlay and real sound: tonight nothing could play aloud, so the
  player's share is read from `voice.log`, not measured fresh.
- Kokoro's Chinese model and Pocket TTS were timed (section 3) but not heard. Piper was not
  re-timed: its older `voice.log` figure is 493 ms to first audio.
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

## 8. Where push-to-talk meets the rest

The orchestrator asked at 06:16 for tests of push-to-talk against the other features, in a
silent hub with the fake microphone. I wrote ten tests. **Six hold** (committed, 7df59ef and 2bc1848,
`tests/test_voice_edges.py` `WhereTalkingMeetsTheRest`):
- another session's prompt is still said after you talked;
- the mute key during a recording silences what waited, and the words still go;
- the cancel key during a recording brings back every line that waited;
- words for a session whose turn ends while you talk, or while they are written down,
  reach it once;
- a talk-key tap that moves the focus between the two presses of the clear key only asks
  again ("Clear b?"), and clears nothing.

**Four fail.** They are in `night-notes/where-features-meet.py`, outside the suite so the
hooks still pass:

1. **Answering a prompt by voice can say the prompt again.** (`hub/talk.py:789-797`, the hub
   session's file; sent to it.) A's permission prompt is open and you hold the talk key to
   answer it; Claude Code's notification comes meanwhile, so "Permission needed: Run tests"
   waits. If you give more details, the request is refused for now as designed, but the
   waiting line is never dropped: it is said in full after your words, about a prompt that is
   gone. A yes or no drops it, but only once the words are known. The queue starts again
   before that, so on the processor the line can begin and then be cut.
2. **The cancel key while "Clear a?" is up stops a's work.** (`hub/talk.py:1303-1338`; sent
   to the hub session.) With nothing else to cancel, the key ends the turn of the session in
   focus, and the clear question stays armed: a clear press within 3 s still clears. The
   end key's question works the same way, by the code. Pressing cancel there most likely
   means "no". Suggested: with a question up, the cancel key takes it back and does nothing
   else. That is a behaviour change, so it is for you or the hub session to agree.
3. **A cut "Sent." comes back after the next recording** (`hub/tts.py:692-693`, mine; for you,
   section 4.6). Only with spoken feedback (`talk_feedback` "words"); the default plays a
   sound. You talk to A, "Sent." starts, you talk to B at once: afterwards you hear "Sent.
   Sent.", A's again, then B's. "Allowed." and "Denied." are always spoken, so they come back
   the same way.

Not tested: the end key's question (needs an editor stand-in; read in the code); the mute
key's "voice off" sound plays while the microphone records, so it may end up in the words.

## 9. Review of the hooks session's later fixes

At 06:42 the orchestrator asked for a fresh read of six `night/hooks` commits. I ran them on
a `git archive` copy with a fake home and played nothing. **All six do what they say.** The
details went to `inbox/hooks.md`, and the extension point to `inbox/overlay.md`. What they
miss, most important first:

1. **`sidetone mode-events on` writes its secret into files anyone on the machine can read**
   (b9f1c8c, `bin/sidetone:327-329`). The fix makes only *new* files private. On a normal
   install both files already exist and are readable by all; here, `settings.json` and
   `config.json` are both 644. The secret goes into both, and into each later backup. With it,
   another local user could make the hub believe a session's permission mode, which decides
   whether spoken words wait for a confirming tap.
2. **The same command says "On" when it could not save the secret** (`bin/sidetone:338`). With
   a read-only `config.json`, Claude Code is set up with a token the hub never gets, so every
   mode event is refused and nothing says so.
3. **The VS Code extension trusts the run folder without the new check** (f104e27 misses
   `vscode/extension.js:43-50`). On a Mac, another user's link could answer the extension as
   the hub and have it press Enter in our terminals, which answers a permission prompt. Read in
   the code, not run on a Mac. Linux here blocks such links.
4. Small: a config value of only spaces still shifts the reminder's settings (0fa7d80); a
   20-digit monitor number passes the new check (378e38d), harmlessly.

**The fallback voice still stops whole** (0c1d87a). With stand-ins for the voice and the
player, a new line left none of the first speaker's three processes, and a stop none of the
second's.

## 10. Where I stopped, and what is left

I stopped at 06:55, when the orchestrator ended the night. No item was half done. Every fix is
committed and pushed, and the tree is clean. Usage was 50%.

**For the author**, in the order I would take them:

1. **Merge the nine fixes** in section 2. They need `sidetone hub restart`, after
   `pgrep -x parec -a` shows nobody is talking.
2. **Decide section 4.** Of the six, two are worth a listen soonest:
   - (1) a line said twice after a tap of the talk key;
   - (5) streaming copied voices, which would start them about a second sooner.
3. **Read the problems left with the other sessions**, in case they did not fix them:
   - `talk.py`, with the hub session: a prompt answered by voice can be asked again, and the
     cancel key stops a session's work while "Clear?" is up (section 8). Both have failing
     tests in `night-notes/where-features-meet.py`.
   - The hooks session: the mode-events secret goes into files anyone can read (section 9).
   - The overlay session: the VS Code extension's run folder (section 9).
4. **The proposed text** for `TODO.md` and `features.md` (section 5), to apply at the merge.

**Not done**, beyond section 6:
- Nothing was heard: no sound could play tonight.
- The end key's question was checked only in the code.
- A long upload in Clone a Voice is still read whole. The stereo part is fixed; capping it
  would change what the meter shows.
