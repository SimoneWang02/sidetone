# features.md vs code (read-only audit, 2026-12-07)

Format: features.md:LINE, claim, what the code says (file:line), confidence.

## Lines 1-300

- features.md:91-95 — "`tts.PREFERRED_VOICE`, `it` = `piper:it_IT-paola-medium`" ... "the first session gets Paola". Code: hub/tts.py:32 `PREFERRED_VOICE = {"it": ["if_sara", "im_nicola", "piper:it_IT-paola-medium"], ...}` with the comment at tts.py:29 "Italian: Kokoro's two (graded C) before Piper's Paola". The first Italian session gets Sara, Paola is last. Sure.
- features.md:97-99 — Chinese voices taken: "`zh:zf_001`, `zh:zm_009`, `zh:zf_002`, `zh:zm_010`". Code: hub/tts.py:33 `"zh": ["zh:zf_049", "zh:zf_006", "zh:zm_056", "zh:zm_057"]` ("the four clearest as measured (settings.CHINESE_CLARITY)"). Told as that evening's history, but nothing in the paragraph says the set changed. Fairly sure it is stale.
- features.md:21 — report.sh row lists "SessionStart, SessionEnd, UserPromptSubmit, PreToolUse, PostToolUse(Failure), TaskCreated, TaskCompleted, StopFailure"; hooks/settings-snippet.json:129,140 also has SubagentStart and SubagentStop (CLAUDE.md's copy of the table has them). Minor omission. Sure.
- features.md:19 — stop.sh row only says it ends the turn; it also hands over steer words after a step (CLAUDE.md table). Omission only, low.
- features.md:23 — "The hub's code is in five files since 2026-11-17": hub/ now has 24 modules (characters, clone, gpu, packs, ...). Dated statement, low.

## Lines 300-600

- features.md:361 — "NVIDIA's cuBLAS 12 and cuDNN 9 come from their pip packages (`stt.GPU_PACKAGES`, ...)" and are loaded with `ctypes.CDLL` from stt. Code: no `GPU_PACKAGES` anywhere; the lists are `gpu.WHISPER_PACKAGES` / `gpu.VOICE_PACKAGES` (hub/gpu.py:16,19) and the loading is `gpu.load` / `gpu.libraries` (hub/gpu.py:29,45; stt.py:36 calls `gpu.libraries(gpu.WHISPER_PARTS, ...)`). Sure.
- Checked and matching: whisper_mixed / whisper_unsure 0.4 / whisper_device / whisper_gpu_model labels and defaults; overlay.size, still, close_motion, working_motion (out of window, comment at settings.py:224), session_tick, character* settings and labels; Transcriber.MARK, STEER, Glass.Zoom, AlongBar, Previewing, Ui.Motionless, FoldTakes/LeaveTakes/LeaveBy, Ui.WorkingCalm, Pip, CardRoom 104 (Overlay.cs:3626), PASTEL .10, OFF 4, AGENTS_SHOWN 3, AGENT_CHEER 3.0, Sprite.Lead, perch, UpdateSprite.

## Lines 600-900

- features.md:671-674 — "Label = folder name, spoken only when more than one session was active in the last 15 min and no overlay is on screen ... `label: always` brings it back." Code: `label` is `always | never`, default "never" (hub/base.py:279-280); hub/hub.py:1256 says the name only when `cfg.label == "always"`; hub/settings.py:1219 `# "auto" is gone`. The "more than one session in 15 min, no overlay" rule no longer exists. Sure.
- features.md:674-675 — "Voice = stable hash of the name over a pool of 13 clearer English Kokoro voices". Code: hub/state.py:15-17 `VOICE_POOL` has 7 voices (af_heart, af_bella, bf_emma, am_michael, am_fenrir, am_puck, bm_george). Sure about the count; the "stable hash" part not checked.
- Side note (code comment, not features.md): hub/settings.py, the comment on the removed "Release to Send" line, names the values of `overlay.talk_text` as "glint, breathe, still"; the real values are shimmer, pulse, still (hub/overlay.py `talk_text`, overlay/Overlay.cs:74,148). features.md:855 is right.
- Checked and matching: Hub._agent_event, editor_waits, Terminals.light/background, KokoroEngine._session, gpu.VOICE_PARTS, why_not_gpu, set_device, Hub.on_overlay, set_layout, BeginDrag/PressPanel/PlaceSides/PassClick/DragStep, Glass.settled, LiftStep/EndLift/LiftTarget/undecided/FoldForDrag/BarHeld/Row.TextShift, Sessions.reorder, COLORS 20, SOFT 8, TOO_CLOSE 40, short_title 44, Ui.MicLive/MoveMicInk/LiveInk/MicInk/GlintFor, TalkInk, tts.Meter; drag_keys "", reorder_keys Ctrl+Alt, hover always, resize quick, talk_text shimmer, talk_text_color "".

## Lines 900-1200

- features.md:1173 — `followup_when` is "A Busy Session Hears You" under Talking. Code: label is "Talking to a Busy Session" (hub/settings.py:121). Sure. Someone searching the window text from the doc will not find it.
- features.md:1132 — "Permission prompts (`Request` in `hub/hub.py`)"; `Request` is defined in hub/base.py (features.md:26 says so itself). Low.
- features.md:1161 — "the talk methods in `hub/hub.py`": they are in hub/talk.py (`class Talk`). Low (features.md:28-31 explains the split).
- Checked and matching: CLEAR_TWICE 3, END_TWICE 3, NEW_WAIT 60 (hub/talk.py:24-26); CLEAR_SLOW 5, CLEAR_CONFIRM 75, END_ANYWAY 8, END_SHOWN 10 (hub/base.py:73-84); HEIR_WITHIN (state.py:38); MIN_SHOWN 0.7; TONES cleared/ended (sounds.py:32,35; "ended" G4 Eb4 G3 matches 392/311/196); permission_grace 9; hotkeys clear Ctrl+Alt+C, new_session Ctrl+Alt+Plus, end_session Ctrl+Alt+Minus; end_background ask; end_progress, clear_progress on; terminal.raise on; terminal.new_session beside; words_in_terminal off; all Overlay.cs / hub names in this range exist.
- features.md:1171 — "Target: the session that spoke last; a quick tap of the talk key picks the next one." Code: `talk_tap` defaults to "none" (hub/base.py:292-296: "nothing, the focus is moved with the arrow keys or the wheel"; "next" is the old behaviour). The target is the session in focus. Sure.
- features.md:1170 — "shows 'sent → name: text' for 2.5 s". Code: hub/talk.py:772 `shown = max(2.5, self.cfg.unsend_seconds)`, and `unsend_seconds` defaults to 4.0 (base.py), so 4 s by default. Fairly sure (only checked that one call site).

## Lines 1200-1500

- features.md:1231-1232 — "`cancel_stops`: `always` (default), `sent` (only when taking words back) or `never`". Code: a switch, `cancel_stops: bool | str = True` (hub/base.py:323-328): "The old values 'always', 'sent' and 'never' are still read: 'sent' counts as on". So "sent" no longer means "only when taking words back". Window label "Cancel Key Interrupts Claude" (settings.py:136). Sure.
- features.md:1241-1242 — the extension "knows no other key, so the hub cannot have anything else typed" (only Escape). Code: vscode/extension.js:14-29 knows "escape", "clear" (Ctrl+C), "exit", `/clear`, and `claude` for a new session; later sections of features.md say so. Misleading if read as a security property. Sure.
- features.md:1266-1267 — "`aside`: `busy` (default ...), `always`, `off`". Code: `aside: bool | str = True` (hub/base.py:434-439: True/"busy" = only mid-turn, False/"off", "always"), shown as a switch "Side Questions". The doc's meaning holds; only the stored value is now true/false. Low, not misleading.
- features.md:1380 — "`Orb.Shocked`": no such name in overlay/Overlay.cs (0 hits); the face is `Orb.Dismayed` (named at 1386). Low, the paragraph tells the face's history.
- Checked and matching: EDITOR_WAIT 25 (base.py:71), TAKE_BACK, ASIDE_ASK (now in base.py:204, doc says `hub.ASIDE_ASK`, which still resolves through `from base import`), ASIDE_LEAD, aside_prompt, usage.asked/asks/asks_context/_asks_it/say_context/clock24, Hub._take_back/_unsendable/_sent/_heard/_signal/_waiting/_deliver, Orb.WaitingSince/Dismayed/Number/Sign, Badge.Aim, Permissions.toggle_mute, complained, shared/sharedDown, altGr/ctrlAltKeys/AltGrCtrl 0x21D (Overlay.cs:3577), muteChip/ShowMuteChip/mutedBox/mutedIcon/MutedSpeaker/VoiceRow/bubbleMuted; hotkeys toggle L, talk Space, repeat R, settings S, mute M; waiting_* defaults; muted_* defaults; talk_sign light; sound_volume 0.3; talk_feedback sound; unsend_seconds 4.

## Lines 1500-1800

- No mismatch found. Checked: allow/deny/option1-4/cancel/focus_prev/focus_next/focus_left/focus_right/mute_session hotkeys; muted_asks, muted_session_mark, limit_once, push_to_mute + F24, other_volume 30, focus_reach_back 1, focus_wheel Ctrl+Alt, base.TAP 0.35, talk_tail 0.4; history deque 100 (hub.py:117), KEPT_LINES 40 (base.py:608), followups over an hour dropped (talk.py:1399), terminal strength 0.09 / STRENGTH_TOP 0.3 / pulse 14 steps 0.7 s / pulse_strength 0.15 / background #181818; headset code is gone as the "Removed 2026-11-27" note says; every function/class name in the range exists (SpeechQueue.wait_idle, drop_session, Hub._limit_known, base.typed, MaskKeys, Duck, claude_sessions.tool_shells, _same_call, historyOf, _keep_sessions, ...). sessions.json "ignored when over 6 hours old" not located as a constant (FORGET_AFTER 6 h in state.py:36 is a different rule); not judged.

## Lines 1800-2100

- features.md:1935 — "No such end within `base.CLEAR_CONFIRM` (10 s): ... 'Not cleared: the chat is still there'". Code: hub/base.py:77 `CLEAR_CONFIRM = 75.0`. features.md:986 already says 75 s; this paragraph was not updated. Sure. Misleading for anyone tuning the clear-by-voice failure message.
- features.md:1906-1907 — "It knows these two by name, `escape` and `clear`, so the hub still cannot have anything else typed." Code: vscode/extension.js:14-29 also types "exit" (/exit, for the end key), opens a terminal and types `claude` (new session), and an Enter for "Exit and stop tasks". Same stale safety claim as features.md:1241. Sure.
- features.md:2078 — settings window "780 by 560". Code: overlay/Overlay.cs:1596 `const double High = 560, Broad = 790, NavWidth = 176;`. Fairly sure Broad is the width.
- features.md:2079-2080 — sections "(Voice, Voices, Talking, Overlay, Figures, Terminal, Keys)". Code: hub/settings.py SECTIONS: Speech, Voices, Talking, Overlay, Colors, Terminal, Keys (the comment there says Figures was folded into Overlay on 2026-11-22). Dated 2026-11-18 in the doc, but nothing says it changed. Sure, low impact.
- features.md:2086 — item kinds "choice/switch/number/key/pick". The window now also has color, button, text, file, step, heading (named elsewhere in features.md). Low.
- Checked and matching: SHOWN_ECHO 1 (talk.py:30), WINDOW_REST 0.25 (talk.py:28), EDITOR_GAP 3 (base.py:89), CLEAR_WAIT 30 min (base.py:72), HEIR_WITHIN 30, focus_on_prompt on, terminal.follow/jump/title defaults, keep_talk_key held, talk_frees_keys on, sent_first false, jump "" (Ctrl+Alt+T at 1885 is told as history); vscode/ files, tests/overlay_capture.ps1, tests/test_settings.py exist; every function name in the range exists.

## Lines 2100-2309

- features.md:2113-2116 — Keys page groups: "Speaking (Talk, Cancel or Stop, Mute, Say It Again), Answering (...), Moving Between Sessions, Window (Details, Switch Layout, Settings, Clear the Chat)". Code: hub/settings.py:322-358: Speaking also holds Switch Permission Mode and Mute One Session; Window is Details, Switch Layout, Settings; Clear the Chat is under a new heading "Sessions" with New Session and End Session (settings.py:353-358). Dated 2026-11-22; low-medium.
- features.md:2225-2226 — "The Voice section in the order of use: Mute, Volume, Speed, Language of the Summary, Say the Session Name". Code: the section is named "Speech" (settings.py:95) and now reads Mute, Muted Sessions Still Ask, Say the Usage Limit Once, Volume, Other Sound While Speaking, Speed, Language of the Summary, Say the Session Name, Voice Made On. Low.
- Side note outside features.md: CLAUDE.md says "the VS Code extension (0.8.0)"; vscode/package.json:5 is "0.9.0" (features.md:2260 is right).
- Checked and matching: removed spoken progress (`progress_after`, `progress_interval`, `_maybe_say_progress` all gone), settings.NAME "Sidetone", Logo, assets/logo.png, CanMinimize, InFront, ResetButton, _with_keys, AddGrips, ToggleMax, base.FEEDBACK_WORDS, base.set_volume, volume 100, sound_volume 0.3, usage_labels short, usage_full_color #EF5350, usage_resets on, mode_label on, MODE_LABELS, MODE_NEXT, Hub.mode_key (talk.py:445), mode_session Ctrl+Alt+P, server.ModeEvents, install.sh --mode-events, mode_events_port/token, detail_metrics [context, session_tokens, session_time], turn_tokens "new", usage.tally, _count_session, hooks/tts-lib.sh fallback order (say, Kokoro, Piper, spd-say, espeak-ng).

## Lines 2309-2517 (end)

- features.md:2358 — "by Kokoro's own grades (..., `settings.ENGLISH_GRADES`)". No such name; it is `KOKORO_GRADES` (hub/settings.py, used in `rank` at settings.py:605; features.md:2489 already says KOKORO_GRADES). Sure.
- features.md:2401-2402 — "the Chinese card lists only the four the author picked on 2026-11-19 (`settings.CHINESE_SHOWN`, from `tts.PREFERRED_VOICE`)". No `CHINESE_SHOWN` anywhere. Code: settings.py:675,795 `tts.PREFERRED_VOICE["zh"] + CHINESE_CLARITY[:MOST_VOICES]`, and PREFERRED_VOICE["zh"] is now the four clearest (zf_049, zf_006, zm_056, zm_057; tts.py:33), not the four the author picked (zf_001, zm_009, zf_002, zm_010). Sure. Same root as the finding at features.md:97-99.
- features.md:2356-2361 — English pool "Heart, Michael, Bella, George, Nicole, Fenrir, Emma, Puck", Nicole then dropped. Code: hub/state.py:15-17 order is af_heart, af_bella, bf_emma, am_michael, am_fenrir, am_puck, bm_george. The members match (7), the order does not, and the doc says new projects get voices "in the pool's order". Sure; medium-low.
- features.md:2367-2368 — "`voice_tag`, `FASTER`": no `FASTER` in the code; the next sentence says the tag became seconds the same day. Low.
- features.md:2313 — "`tests/test_hub.py`: 301 tests in all". Now 278 `def test_` in tests/test_hub.py and 541 across tests/*.py. Sure, low (a count).
- features.md:2309-2312 — `bin/sidetone` command list is incomplete: missing `mute`/`unmute`, `new-session`, `recordings`, `usage`, `discord-key`, `mode-events`, `voice clone|rename|remove` (covered by `voice …`), `overlay hover|layout`, `terminal new|jump|window|light-background`, `settings open|reset`. Omissions only; nothing listed is wrong (terminal `pulse on|off|N` is right, bin/sidetone:272). Low.
- Checked and matching: Config list at 2316-2321 (label always/never default never, titles ask/auto, glass blur/acrylic/none, talk_sign light/line, context_shown arc/text/both/off, turn_tokens new/output/all/off); voices.json in the state folder (hub.py:58); `.state/` and `.tts.pid` (hooks); voice-times.json (settings.py:455); ListMost 760 and min 700 by 400 (Overlay.cs:1599, matches features.md:2214-2216); every other name in the Voices-page paragraph (catalog, in_use, set_in_use, voice_label, Folded, PlayButton, Grip, Drag, QUALITY_WORDS, voice_tag, time_voices, TIMED, timing_group, KokoroEngine._making, set_spoken, stt.save_languages, reload_languages, Hub.set_voice, FoldHead, openGroups, KeepPlaces, Block, rank, SpeechQueue.drop_src, stop_preview, Hub._previewing, CHINESE_CLARITY); the "What the author said" pointers (characters.LOOK, hub.cleared_here, tts.LATENCY_MS, Ui.GlassClear, ResizeMode, docs/dev/looks/*.py, tests/characters_page.py) all exist.

## Ranked (most misleading first). Whole file checked, lines 1-2517.

1. Italian voice order, features.md:91-95: doc says the first Italian session gets Paola; tts.py:32 gives Sara, Nicola, then Paola.
2. Chinese voices, features.md:97-99 and 2401-2402: doc names the author's four (zf_001, zm_009, zf_002, zm_010) and `settings.CHINESE_SHOWN`; code uses the four clearest (zf_049, zf_006, zm_056, zm_057, tts.py:33) and CHINESE_SHOWN does not exist.
3. `label`, features.md:671-674: describes the removed "auto" rule (several sessions, no overlay) as current; code is always/never, default never (base.py:279-280, hub.py:1256).
4. CLEAR_CONFIRM, features.md:1935: "10 s"; base.py:77 is 75 s.
5. Extension "can type nothing else", features.md:1241 and 1906-1907: it now also types /exit, Enter, Shift+Tab and `claude` (vscode/extension.js:14-29).
6. `cancel_stops` values, features.md:1231: now a switch; "sent" counts as on (base.py:323-328).
7. Talk-key tap, features.md:1171: `talk_tap` defaults to "none" (base.py:292-296); the target is the session in focus.
8. `stt.GPU_PACKAGES`, features.md:361: gone; gpu.WHISPER_PACKAGES / gpu.load (gpu.py:16,45).
9. Voice pool, features.md:674 ("13") and 2356 (order): 7 voices, another order (state.py:15-17).
10. Label "A Busy Session Hears You", features.md:1173: window says "Talking to a Busy Session" (settings.py:121).
11. `settings.ENGLISH_GRADES`, features.md:2358: it is KOKORO_GRADES.
12. Low: "sent" 2.5 s (1170; 4 s by default, talk.py:772); Keys page groups (2113-2116); settings window 780 wide (790) and its section list (2078-2080); report.sh row lacks SubagentStart/Stop (21); `Request`/talk "in hub/hub.py" (1132, 1161); Orb.Shocked (1380), FASTER (2368); "301 tests" (2313); CLI list incomplete (2309-2312); Speech section order (2225).
Side notes, not features.md: settings.py comment calls talk_text values "glint, breathe, still" (real: shimmer, pulse, still); CLAUDE.md says extension 0.8.0, package.json is 0.9.0.
