# Wording review: what a first-time user reads or hears outside the overlay

Read-only review, 2026-12-07. Each finding: `file:line`, the text, what goes wrong for a newcomer,
a proposed wording. Ranked within each part, worst first. Choices the author asked for (checked
in `docs/dev/features.md`) are marked so and not called mistakes.

## 1. Lines the hub says itself

1. `hub/hub.py:406` `f"I hit an error: {error}"`, where `error` is Claude Code's code with `_` made
   spaces ("rate limit", and "unknown" when none came). Heard: "I hit an error: rate limit" /
   "I hit an error: unknown". The limit line says nothing about when work can go on, though the
   same payload's `last_assistant_message` has "your 5-hour limit resets 4:20am" (facts.md:801) and
   `usage.clock` already turns such text into "4:20 AM". "unknown" tells the listener nothing.
   Propose: rate limit "Usage limit reached. Back at 4:20 AM."; unknown "My turn failed. The
   terminal says why."; others "My turn failed: <plain words>." (`limit_once` keeping it to one
   time is the author's and stays.)
2. `hub/hub.py:380` and `hooks/notify.sh:9` `"I need your input"`. With `label: never` (default,
   `base.py:280`; `_label_for` returns "" unless `always`) no line names its session, so with three
   sessions open the only clue is which of 13 similar Kokoro voices it was: a newcomer has not
   learned them yet. The author's no-label choice (features.md:677) was about summaries, which are
   frequent; asking for you is rare and needs an action in the right place.
   Propose: name the session on needs-you lines only, "api server needs you." (or a setting
   `label: asks` as the new default, keeping `never` for those who want it).
   Note: features.md:677 still says the label is "spoken only when more than one session was
   active ... and no overlay is on screen"; the code never says it unless `always`. One of the two
   is out of date.
3. `hub/talk.py:412` `"It has background work. Press the end key again to end it."` and
   `hub/talk.py:419` `"It asks in its terminal before it ends."` go through `_signal`, so with the
   default `talk_feedback: sound` neither is spoken: the listener hears only the "queued" sound
   and the session does not end, with no reason given unless they look at the banner. These are
   questions put to the user, not echoes of what they did, and "the end key" does not say which
   key. Propose: always say them (like "Allowed."), with the key's name: "api server still has
   background work. Press Ctrl+Alt+E again to end it." / "Claude Code is asking in the terminal
   before it ends."
4. `hub/hub.py:377` `f"Permission needed: {waiting[0].summary}"` (summary from `state.py:157`: Bash's
   own description, "edit config.py", "use the web", "use github"). Clear, but unlike the plan line
   (`base.py:755` "Say yes to approve it, or tell me what to change.") it never says the user can
   answer by voice, so a newcomer reaches for the terminal. Propose the first time each day:
   "May I run the tests? Say yes or no."; after that "May I run the tests?" (shorter than
   "Permission needed:", and first person like the other asking lines).
5. `hub/usage.py:139` `"15 percent of the five hours used, back at 2:39 AM."`: "back at" leaves the
   listener asking what comes back. Propose "15 percent of the five hours used; it resets at
   2:39 AM." The rest ("The week is at 37 percent, Fable at 70.") is good.
6. `hub/hub.py:1272` `"My main voice failed to load. The reason is in the hub log."` (agreed by the
   author, features.md:48). "hub log" is a word a newcomer does not have and no path is given.
   Propose "My usual voice failed to load. Run sidetone status to see why." (if `status` shows it;
   else "...see ~/.local/state/... hub.log" in the overlay, not aloud).
7. `hub/base.py:727` `" Tick any, then confirm."` for a multi-select question: "tick" is a mouse
   word, and how to confirm by voice or key is not said. Propose "Pick any, then say done." (or
   whatever the confirm key/word really is).
8. `hub/base.py:156` `"Queued."` (only with `talk_feedback: voice`): fine for developers; "Saved
   till it's free." would say what it means. Low.
9. Good as they are, short and clear eyes-free: "Allowed." / "Denied." (`permissions.py:76`),
   "Chat cleared." (`talk.py:646`), "Session ended." (`talk.py:518`), "Nothing from api server
   yet." (`hub.py:806`), "The context is at 40 percent." (`usage.py:194`), "My plan is ready: X.
   Say yes to approve it, or tell me what to change." (`base.py:755`), "Answered in Chinese,
   which is not installed." (`base.py:194`, agreed by the author), "bar layout"
   (`permissions.py:261`).

## 2. `bin/sidetone`: help, errors, `status`

1. `bin/sidetone:82` and 14 more places (`:104 :138 :142 :148 :171 :177 :193 :217 :219 :226 :232
   :238 :280 :188`) `"hub is not running"`. The first thing a new user types after installing,
   before any Claude session, is likely `sidetone status`, and this is the answer: it sounds
   broken, uses a word they were never told ("hub"), and says no next step. The hub starts by
   itself with a Claude Code session (CLAUDE.md), which the user cannot guess.
   Propose one shared message: "Sidetone is not running. It starts with your next Claude Code
   session, or now with: sidetone hub start". Better still, `status` could start it like `say`
   and `demo` already do (`:97`, `:304`).
2. `bin/sidetone:7-63` the help text: 50 commands in one flat list with no first line saying what
   the tool is, no groups, and everyday commands (`status`, `on|off`, `mute`, `repeat`, `settings`)
   mixed with tinkering ones (`sound sent|queued|failed`, `discord-key`, `mode-events`,
   `voice clone ... said by Pocket TTS`). `vscode install` sits inside the `terminal` group
   (`:53`, between `terminal new` and `terminal strength`). `st` is not mentioned anywhere.
   Propose: a first line "Sidetone: hear what your Claude Code sessions did, and answer by voice.
   (st is short for sidetone.)", then groups "Every day", "Voices", "Overlay", "Terminals and
   VS Code", "Advanced"; move `vscode install` to the end of the terminal group.
3. `bin/sidetone:7-63` names a newcomer does not have: "the hub" (`status`, `say`, `hub start`),
   "the session in focus" (`mute`, `repeat`, `new-session`, `terminal find`), "follow-up",
   "the talk key and the cancel key", "Pocket TTS", "Claude Code's telemetry". Propose one line of
   words before the list: "hub: the background program that speaks; it starts by itself. In
   focus: the session your keys and voice go to (the highlighted one in the overlay)."
4. `bin/sidetone:23` `stop  stop speaking and clear the queue`. Elsewhere "stop" means ending a
   session's turn (the cancel key, `hooks/stop.sh`); a newcomer will expect `sidetone stop` to stop
   Claude. Propose the description "stop speaking now (sessions keep working)"; a name like
   `hush` would be clearer still.
5. `bin/sidetone:22,26,30,32` `PROJECT` in `mute|unmute [PROJECT]`, `follow-up [-s PROJECT]`,
   `target [PROJECT]`, `voice PROJECT VOICE`, while the descriptions say "session". A newcomer
   does not know a session's name is its folder's. Propose `SESSION` in the synopsis plus "(a
   session is named after its folder)" once at the top.
6. `bin/sidetone:87-89` `status` prints its sessions as bare columns with no header ("api
   needs_you - - af_heart"): the raw state `needs_you`, a voice id, and dashes for empty fields.
   Propose a header row "SESSION  STATE  DOING  TASKS  VOICE" and states in words ("needs you",
   "working", "done").
7. `bin/sidetone:90` `"queued: [\(.kind)] \(.text)"` shows internal kinds ("[done]", "[notice]",
   "[needs_you]"). Propose "waiting to be said: <text>".
8. `bin/sidetone:140` `echo "done"` after every `voice ...` command, and `:162` `"queued"` after a
   follow-up: terse and "queued" unexplained. Propose "Voice af_heart now speaks for api." /
   "Sent to api; it gets it when its turn allows."
9. `bin/sidetone:189` `"no overlay to press the key"`, `:260` `"no overlay (hub not running, or not
   on Windows/WSL)"`: fine for the author; a Linux-desktop newcomer reads "not on Windows/WSL" as
   the answer. OK as is: the README's status line (`README.md:18-19`) says the overlay is Windows only.
10. `bin/sidetone:209` `"The running hub is older than this command: 'sidetone hub restart' applies
    it."` and `:85`: clear, only "hub" again. Fine once finding 3 is done.

## 3. `install.sh`, read top to bottom by a first-time user

1. Order of the run (`install.sh:44,52` then `:68-71`, `:81`, then `:101-105`, then `:177-178`): the
   script starts downloading (~350 MB voice) with no word on what it is about to do, then stops to
   ask about languages, downloads again (speech model, "several hundred MB"), then asks about the
   graphics card (4.5 GB), then about VS Code. A user who walks away during the first download
   comes back to a question waiting. Propose: a first screen "Sidetone will: download a voice
   (~350 MB) and a speech-to-text model (~500 MB), add its hooks to ~/.claude/settings.json (a
   backup is kept), and link the commands sidetone and st. Three questions first, then it runs
   by itself." Then all three questions, then the downloads.
2. `install.sh:68-69` "Which languages will you speak to it? Name only those, so a short recording
   is not taken for another language. Its spoken lines are in these languages only. English and
   Italian come with it; Chinese is about 430 MB more." "it" is unclear (Claude? Sidetone?), "a
   short recording" is push-to-talk, which has not been introduced, and the codes on offer are
   not listed (es, fr, de, pt, ja, hi exist in `base.LANGUAGE_NAMES`). Propose: "Which languages
   will you speak to Claude? Sidetone will listen for and speak only these. Codes: en English,
   it Italian, zh Chinese (+430 MB), es, fr, de, pt, ja, hi. (Enter = en)".
3. `install.sh:177` "VS Code is here. Its Sidetone extension tells the hub which terminal you are
   in, so going to a terminal gives its session the focus, and it lets the cancel key stop a
   session at once." "VS Code is here" reads oddly; "the hub", "the focus" and "the cancel key"
   are all unknown at install time. Propose: "Found VS Code. Install Sidetone's VS Code
   extension? It lets Sidetone follow the terminal you click into, and lets the stop key
   interrupt Claude at once. (Enter = yes, n = no)".
4. `install.sh:189` "Done. Start a new Claude Code session and it will speak. Try: sidetone demo".
   Good and short, but leaves out what the user needs next: sessions already open stay silent
   until restarted, the key to talk, and how to quiet it. Propose: "Done. Claude Code sessions
   you start from now on will speak (open ones need a restart). Hear it now: sidetone demo.
   Hold <talk key> to talk to a session. Settings: sidetone settings. Silence: sidetone off."
5. `install.sh:163` "Note: $BIN is not on your PATH, so 'sidetone' will not be found yet." gives no
   fix, and `:158` "Note: 'st' already exists, so it was not linked." (`st` is also the suckless
   terminal) does not say to use `sidetone` instead. Propose: "... add this line to ~/.bashrc:
   export PATH=\"$HOME/.local/bin:$PATH\"" and "'st' is taken by another program; use
   'sidetone'."
6. `install.sh:102-105` the graphics-card question: clear, says the size, the default and how to
   change your mind later ("./install.sh --gpu"). Only "Push-to-talk" is unexplained here (it is
   the first time the word appears). Propose "Push-to-talk (talking to Claude while holding a
   key) and the voice can run on it...". Good otherwise.
7. `install.sh:29` `./install.sh --help` answers "unknown option: --help"; the options live only in
   the comment at the top. Propose a `--help` that prints that comment.
8. `install.sh:145` "Hooks registered in ~/.claude/settings.json (backup: ...)": fine for Claude Code
   users; "Sidetone added to Claude Code's settings (... your old file is kept as ...)" says the
   same to everyone.

## 4. `README.md`: the first screen, and what is out of date

1. `README.md:21-105` "What you get" is the first section and runs ~85 lines before `## Install`
   (`:118`); single bullets carry ten settings each (`:51-71`, push-to-talk: `talk_text`,
   `talk_text_color`, `talk_sign`, `talk_feedback`, `sound_volume`, `focus_on_prompt`,
   `unsend_seconds`, `followup_delay`, `followup_confirm`). A newcomer meets setting names before
   knowing how to install. Propose: each bullet one or two sentences of what it does for you
   (keys allowed), settings moved to a "Settings" section after "Using it"; a three-line
   "Install" right after the intro, before "What you get".
2. `README.md:27-28` "without an overlay the project's name is spoken first when more than one
   session is active." Out of date: `label` defaults to `never` (`hub/base.py:280`) and
   `Hub._label_for` (`hub/hub.py:1252`) says the name only with `label: always`; the README's own
   config sample (`:210`, `"label": "never"`) contradicts the bullet. Propose: "Each session has
   its own voice; the overlay shows who is talking. `label: always` says the session's name
   before each line." (and fix features.md:677 the same way).
3. `README.md:146-160` the key table leaves out keys that exist by default
   (`hub/overlay.py:212-224`): `Ctrl+Alt+M` (voice off for everyone, the one a newcomer needs
   first), `Ctrl+Alt+Shift+M` (mute the session in focus), `Ctrl+Alt+C` twice (clear the chat),
   `Ctrl+Alt+Plus` (new session), `Ctrl+Alt+Minus` twice (end the session), `Ctrl+Alt+P`
   (`mode_session`). Propose adding them, with "pressed twice" where it applies.
4. `README.md:162-163` "Every key can be changed or switched off in the settings file." There is a
   settings window with every hotkey (`:202-203`, `Ctrl+Alt+S`). Propose "...in the settings
   window (`Ctrl+Alt+S`)."
5. `README.md:5` "*Sidetone was called claude-speaks until November 2026.*" is the second line a
   newcomer reads, about a name they never knew (the repo is not public yet). Propose moving it to
   the end (History or License), or dropping it at the first public release.
6. `README.md:66` "(`talk_feedback` can be `sound`, `voice` or `none`; `sound_volume` is 0 to 1)":
   the author took `talk_feedback` out of the window (features.md:2207) and there is now one
   `volume` 0 to 100 (`hub/base.py:452`) beside `sound_volume`. Two volume scales (0-1 and
   0-100) side by side will confuse; at least say how they combine ("the sounds' level beside the
   voice; `volume` sets both"). Low.
7. `README.md:174` `sidetone follow-up [-s PROJECT] TEXT` has no description in a list where every
   other line has one. Propose "send words to a session as if you had said them".
8. `README.md:13-15` the intro: clear and well put ("noticing it and switching to it was the slow
   part"). `README.md:18-19` the status line says the overlay and hotkeys are Windows only: good,
   keep it on the first screen.

## 5. The VS Code extension (`vscode/`)

The extension shows no messages of its own (no `show*Message`, no status bar item, no commands in
`package.json`); the words a user meets are its description and the CLI's answer to
`sidetone vscode install`.

1. `vscode/package.json:4` the description is one 90-word sentence ("Tells the Sidetone hub which
   terminal you are in, so the Claude Code session running there gets the focus, types Escape
   into ... and switches a session's permission mode with the mode key."). VS Code's extension
   list shows only its start, and it opens on "the Sidetone hub", a word the user may not have.
   Propose: "Lets Sidetone follow the terminal you are in, and stop, clear, open or end Claude
   Code sessions there by key or by voice." (the full list can go in a README of the extension).
2. `bin/sidetone:298` after `sidetone vscode install`: "Go to another terminal in VS Code: the
   session running there gets the focus. The cancel key now stops a session at once, and "clear
   the chat" said to an idle session types /clear. If this was an update, restart VS Code's
   extensions once (Ctrl+Shift+P, Restart Extension Host)." Three ideas in one paragraph; "the
   cancel key" is not named. Propose: "Installed. Click into a Claude terminal in VS Code: that
   session now has the focus. Ctrl+Alt+Backspace stops it at once. (After an update: Ctrl+Shift+P,
   Restart Extension Host.)"
3. No sign that the extension is connected: with nothing in the status bar, a newcomer cannot
   tell whether clicking terminals does anything until they look at the overlay. Not a wording
   fix; worth a thought (a status bar word "Sidetone" while the hub answers), low.
4. `bin/sidetone:299` `uninstall` prints nothing of its own (only `code`'s output). Low.
5. Housekeeping, not user-facing: `CLAUDE.md` says "the VS Code extension (0.8.0)",
   `vscode/package.json:5` is `0.9.0`.

## Best five, across all parts

1. Usage limit line (`hub/hub.py:406`): "I hit an error: rate limit" -> "Usage limit reached. Back
   at 4:20 AM." (the reset time is already in the payload); "unknown" -> "My turn failed. The
   terminal says why."
2. "hub is not running" (`bin/sidetone:82` and 14 more): the first answer a new user gets, with
   jargon and no next step -> "Sidetone is not running. It starts with your next Claude Code
   session, or now with: sidetone hub start" (or let `status` start it).
3. Asking lines carry no session name (`hub/hub.py:380`, `:377`; `label: never`): with several
   sessions a newcomer cannot tell who needs them -> name the session on needs-you lines only,
   "api server needs you."
4. `hub/talk.py:412,419` the "background work, press the end key again" line is never spoken with
   the default `talk_feedback: sound`: the session just does not end -> always say it, with the
   key's name.
5. `install.sh` asks its three questions between long downloads, and says nothing up front of
   what it will download and change -> one opening screen, all questions first, then the
   downloads; the final "Done" line adds the talk key, `sidetone off`, and that open sessions
   need a restart.
