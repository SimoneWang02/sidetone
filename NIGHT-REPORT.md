# Night report: voice (speech out and in)

Branch `night/voice`. Files: `hub/tts.py`, `hub/stt.py`, `hub/sounds.py`, `hub/sndfile.py`,
`hub/packs.py`, `hub/language.py`, `hub/clone.py`, `hub/gpu.py`, `clone/`.

## 1. Found

Ranked by how much it would hurt a user.

1. **English lines spoken in another language's voice, or replaced by a notice.**
   `hub/language.py:27-39` (the word lists), `:51-56` (the scripts). A line with no `lang`
   mark is guessed from its words. Words English shares with Italian, French and the others
   counted as votes: "CI passed: non-zero exit fixed, two per run." was guessed Italian (ci,
   non, per), "AI review done: two bugs, plus a slow test." French (ai, plus). For an
   English-only user the hub then said "Answered in French, which is not installed." in place
   of the line. An English line quoting a Chinese word (已发送, seen in `voice.log` on
   2026-11-20) was guessed Chinese. **Fixed.**
2. **Push-to-talk: two recordings close together could mix up their language.**
   `hub/stt.py:247` (`transcribe`). A second hold can end while the first is still being
   written down (`talk_start` does not wait for `_transcribing`). The language heard lives on
   the `Transcriber` and on `Named`; the second call reset it while the first was in the
   model, so an Italian recording came back heard as English: "Sent." in the wrong language, a
   side question answered in English, the "last language" lean set wrong. **Fixed.**
   What is left is in talk.py (inbox `hub.md`): it reads `transcriber.marked` a few lines after
   `transcribe` returns, so in principle a second recording finishing in that gap would hand
   its words to the first session.
3. **Clone a Voice: an uploaded stereo recording could not be used.** `hub/sndfile.py:52`
   refused any file with two channels ("... is not mono"). Upload offers .wav, .flac and .ogg,
   and most recordings made on a phone or another program are stereo: the file showed 0 s of
   speech, its ▶ was silent, Hear It failed with "is not mono". **Fixed** (channels averaged).
4. **A line heard to the end can be said again.** `hub/tts.py:461-464` and `:682`. After the
   last word, `KokoroEngine.speak` still writes 0.3 s of silence (TAIL) and waits for the
   player, so the line stays "current" for about 0.4 s after it is heard. A press of the talk
   key in that moment (a tap to move to the next session, or a hold for another session) cuts
   it, and on release `resume` says the whole line again. Not fixed: deciding when a line
   counts as heard changes what is heard (section 4).

## 2. Fixed

| Commit | What | Test |
|---|---|---|
| ed52ad3 | Language guess: shared English words left out, a script counts only against the Latin words | `tests/test_languages.py` `GuessingALineWithNoMark` (failed before: Italian for the CI line, the French notice for an English-only user) |
| 9fd0efa | Transcriptions take turns (`Transcriber._busy`) | `tests/test_voice_edges.py` `TwoRecordingsAtOnce` (failed before: `{'Ciao.': 'en'}`) |
| 698f4aa | Stereo files read as one channel | `tests/test_clone.py` `test_an_uploaded_stereo_recording_is_heard_as_one_channel` (failed before: `OSError: ... is not mono`) |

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
the voice: 100 ms of it is the silence written before each line on purpose (`LEAD`, so WSL's
link to the speakers is awake), about 130 ms the speakers' own buffer under WSL, about 30 ms
starting `paplay`. On a machine without an NVIDIA card the first sentence dominates
(0.64 s). The hub itself is not worth speeding up.

- The language guess over the 2,032 distinct lines in the author's `voice.log`, before and
  after the fix, with no languages named and with `en,it,zh`: only the English line with 已发送
  changed (from zh to English). No Italian or Chinese line lost its guess.

## 4. For the author to decide

(filled in as the night goes)

## 5. Proposed text for TODO.md / features.md

- features.md, language guess: "Words English shares (per, non, CI, AI, plus, OS, con, y,
  era, dove, del, des, du, em, sim) are not counted, and Chinese, Japanese or Hindi characters
  decide only when there are at least as many of them as words in Latin letters (2026-12-07)."
- features.md, push-to-talk: "Recordings are written down one at a time (`Transcriber._busy`):
  the language heard is kept between steps (2026-12-07)."

## 6. Not checked

(filled in as the night goes)
