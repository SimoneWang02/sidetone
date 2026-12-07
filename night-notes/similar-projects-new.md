# Similar projects: new finds (night research, 2026-12-07)

Scope: projects not already in `docs/dev/similar-projects.md`'s known list, especially created or
active since mid-November 2026. Budget: 15 web searches/fetches. Written as I go.

Legend: "verified" = read on the project's own page; "unverified" = seen only in search results.

## Finds

### From GitHub search (descriptions only, unverified unless read below)

All 0–3 stars: a wave of small personal projects, not products. Dates are GitHub created / last push.

Speak replies aloud (output only):
- LukasSchimpf/claude-code-tts (c 2026-12-05): "speaks replies with local Kokoro TTS. Zero tokens,
  stops when you start dictating." The closest in spirit (Kokoro, no extra LLM). Read below.
- kanstantsin-laurenka/claude-code-tts (c 2026-11-15): macOS, Microsoft edge-tts (cloud neural voices).
- hsinclair6140/claude-code-tts (c 2026-10-22, u 10-25): Windows, offline Piper, settings app + installer.
- heardlabs/claude-code-tts (3*, c 2026-10-17, u 11-09): Heard's free MIT `/say` skill, "reads a short
  summary aloud", Claude Code and Codex. Heard is already known; this is its open-source spin-off.
- Dragonav4/Claude-Code-Voice (1*, c 2026-11-13): plugin, "reply personas that narrate their work out loud".

Talk to Claude Code and hear it back (full voice loop, usually one session):
- Akhilvallala1/claude-code-voice-assistant (c 2026-11-28): STT -> Claude Code -> TTS, barge-in, local.
- dakshgarg114/claude-code-voice-agent (c 2026-11-29, u 12-01): Mac, MLX local STT/TTS, helper agents,
  barge-in, phone access over Tailscale.
- suraud/claude-code-voice-skill (c 2026-11-18, u 11-27): Japanese. Mac, Whisper + Kokoro, local,
  **push-to-talk (listens only while a key is held), subtitles shown, several projects at once**.
  Closest feature overlap in this batch. Read below.
- themechanic-dev/claude-code-voice-console (c 2026-11-07, u 11-18): talk and hear it answer, on the
  computer and from a phone; Linux, Windows, Android.
- DroneSurveyCR/claude-code-voice (c 2026-11-03): Windows, hands-free, local STT, talks back.
- tyranno/aglink-voice (c 2026-11-01, u 11-08): VS Code, offline Whisper + Supertonic TTS, speaker
  verification.
- aidenwboudr/talk (c 2026-11-20): Android app + Python voice server around Claude Code, barge-in.
- nkseth/agentic-os (c 2026-12-02): voice assistant on Claude Code with approval gates.

Voice input only (dictation; not competitors to the spoken output):
- olliebuckthorpe/claude-code-voice (c 2026-11-11): macOS, whisper.cpp, Option+Return sends.
- itrimble/coding_voiceby_default, 1300Sarthak/murmur, AkshayReddyGujjula/murmur (Windows tray,
  around Claude Code's own /voice), slevin-7/mic-serve (Claude Code /voice on a remote host).

### From Hacker News (stories since 2026-11-01 matching "claude voice"; unverified unless read below)

- Readback, github.com/badedokun/readback, Show HN 2026-12-04: "hear Claude Code and approve its
  prompts by voice". Speaks + answers permission prompts. Read below.
- Aq, github.com/nodo-labs-uk/attention-queue, Show HN 2026-11-11 (19 points): "an attention queue
  TUI for Claude Code". Same framing as Sidetone's attention-latency story. Read below.
- HeyAtom, heyatom.ai, Show HN 2026-12-03: "turning coding agent into a voice AI assistant".
- Smalt, getsmalt.com, Show HN 2026-11-02: "Talk to Claude Code by voice, hands-free, on your Mac".
- Ski, justski.it, Show HN 2026-11-05: "voice-first multilingual coding harness".
- storminthecastle.com/posts/claude-voice/ (2026-11-05): blog, "I gave Claude Code a realtime voice
  mode on my MacBook".
- Terminess (github.com/Terminess/terminess, 2026-11-18): harness running the official Claude Code and
  Codex CLIs; Tierwyn (tierwyn.dev, 12-02) "meta-harness"; Harness Relay (11-13). Multi-agent
  harnesses, not voice; noted only.

## Read on their own pages

### Readback (verified, README read)
- github.com/badedokun/readback, 2 stars, created 2026-11-24, last push 2026-12-01, v0.1.0, MIT,
  Claude Code plugin (`/plugin install readback --marketplace badedokun/readback`). macOS first; Linux
  engines and listener pass smoke tests; no Windows.
- Does: speaks a 1–2 sentence summary **when Claude finishes** (Stop hook), alerts when Claude is idle
  or needs permission, and **approves or denies permission prompts by voice** ("go ahead" / "no" /
  "show me"; whisper.cpp; destructive commands never by voice; keyboard always wins). Input is Claude
  Code's own `/voice` dictation. Modes alerts | brief | chatty, quiet hours, `min_turn_seconds`.
- Summary source: `summarizer = "rules"` by default (rule-based extraction, no LLM), opt-in
  `claude-haiku` (extra call through the user's `claude` CLI, ~1 s per turn). Not Claude writing its own
  line in the reply, and not while streaming.
- Voices: system `say`, Piper, espeak-ng. No per-session voices or labels mentioned; several sessions
  not mentioned (its design doc lists a "queue" and "broker", not read).
- Closest new overlap: voice answers to permission prompts, attention alerts, same "never read code
  aloud" rule. Well documented (requirements, ADRs, 3,422-answer test for voice approval).

### aq, "attention queue" (verified, README read)
- github.com/nodo-labs-uk/attention-queue, 15 stars, created 2026-11-10, last push 2026-12-04, Rust TUI,
  MIT, **Linux + tmux only**. Show HN 2026-11-11 (19 points). Docs book at nodo-labs-uk.github.io/attention-queue.
- Does: one queue of everything that needs you across Claude Code, Codex and Antigravity sessions
  (joined through hooks: PreToolUse, PostToolUse, PermissionRequest), shown **one card at a time**;
  each card answered with one key (`y` allow, `a` approve, `Enter` reply, review comments on diff
  lines sent back as one message). A card arriving while you are on another waits its turn.
  Per-project modes: review each turn like a PR, approve each edit, quiz on the change, or nothing.
  Haiku writes a one-line summary of each permission prompt; `T` sums up a turn, `W` says where a
  session is, both by Haiku from the last two turns (extra LLM calls, nothing added to the session).
  Flags merges and pushes to main. Sessions view, new sessions in worktrees, `F` hands work to
  another agent.
- **No voice at all** (no speech in or out in the README). Not an overlay: a terminal you look at.
- Overlap: the same "your brain is serial, your agents are not" story as Sidetone's attention
  latency, one-at-a-time turns across sessions, one-key permission answers from one place. Its
  comparison table names Claude Squad, Conductor, Vibe Kanban, tuicr (tuicr new to the list, a
  terminal diff reviewer).

### LukasSchimpf/claude-code-tts (verified, README read)
- github.com/LukasSchimpf/claude-code-tts, 0 stars, created 2026-12-05, last push 2026-12-06. Linux
  (PulseAudio/PipeWire), Claude Code plugin (`/plugin install tts --marketplace LukasSchimpf/claude-code-tts`).
- Does: on Stop, reads **the whole reply** (markdown, code blocks and URLs stripped) through a local
  Kokoro-FastAPI server; chunks synthesized ahead while the current plays. Stops when you send a
  message, press a hotkey or Claude Code's dictation key (`voice:pushToTalk`). `/tts` commands
  (speed, voice blends, replay), a `tts:` status-line segment, and a "Hands-free" output style
  asking Claude to write replies to be heard (answer first, 30–60 s, no tables).
- No extra LLM call ("zero tokens"), but after the reply ends, not while streaming; one voice; no
  sessions, no overlay, no voice input of its own (relies on `/voice`).

### suraud/claude-code-voice-skill, "10-voice" (verified, README read; Japanese)
- github.com/suraud/claude-code-voice-skill, 0 stars, created 2026-11-18, last push 2026-12-03, MIT.
  Apple-silicon Mac only, Japanese conversation assumed. A Claude Code skill (`/10-voice`) on top of
  **VoiceMode 9.0.2** (already known) with local Whisper and Kokoro.
- Does: **push-to-talk on the right Cmd key** (mic only while held, cue sound), long press stops the
  reading; a **subtitle window** showing what was read and what was heard, with replay, speed and
  pause; **several projects at once: only one speaks at a time, they take turns automatically, and
  a tab picks which one you talk to**; spoken "memo, ..." notes for later, even while Claude works.
- Speech is VoiceMode's converse loop (Claude calls a tool to speak), so not a line streamed in the
  reply and not while the reply streams (inferred from VoiceMode, its own design doc not read).
- Overlap: the most Sidetone-like feature set found (PTT to a chosen session, sessions in turn, a
  caption window), but Mac-only, Japanese, a skill session must be in voice mode, 0 stars.

### CVA, Claude Code Voice Agent (verified, README read)
- github.com/dakshgarg114/claude-code-voice-agent, 0 stars, created 2026-11-29, last push 2026-12-04,
  MIT, macOS 13+ on Apple silicon. Its own app (web UI + launcher), each chat a Claude Code session
  through the Agent SDK; Parakeet STT and Kokoro TTS on MLX.
- Does: hands-free talk (pause sends, barge-in with echo cancellation), reads the answer back,
  several chats in a sidebar (working / unread / popups waiting), helper agents in a live tree that
  speak up when done, **permission and question popups answered by click or voice** ("yes",
  "option two"), phone web app over Tailscale, voice commands for the app.
- Replaces the terminal rather than sitting beside it: sessions must be started inside CVA. Streaming
  speech not stated.

## Built-in voice in the vendors' coding tools

### Claude Code (verified against its CHANGELOG.md, latest 2.1.337, fetched 2026-12-07)
- Still **dictation only**: `/voice` with hold-to-talk (Space) and tap mode (mic stays on up to 60 s
  without words or 10 min), in the CLI, in the agents view, and in VS Code (Ctrl+D). Needs a claude.ai
  sign-in; off under `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`.
- **No spoken output**: no entry anywhere in the changelog for reading replies aloud, TTS or spoken
  summaries. The only "speaking" is screen-reader support (VoiceOver announcements of waiting prompts,
  "Ready for your input."). A web search found GitHub feature requests for a `--tts` flag
  (anthropics/claude-code issues 37369, 45863, 50720), none shipped.
- Anthropic's support article on the Claude apps' voice mode says Claude Code and Cowork have
  dictation but not voice mode (search result, unverified date). TechCrunch, 2026-03-03, "Claude Code
  rolls out a voice mode capability" was the `/voice` dictation launch.

### OpenAI Codex (partly verified)
- Codex **does speak back**, unlike Claude Code, but as a realtime voice *conversation*, not
  spoken summaries of a typed session. From search results (third-party, unverified): Codex CLI
  0.155.0 (2026-09-17 per ai-tldr.dev) added an experimental `/voice` conversation mode (enable in
  `/experimental`), live transcripts in the composer; a blog (codex.danielvaughan.com) describes the
  default "conversational" realtime mode as speech in and speech out, narrating while it runs code;
  ChatGPT Voice reached the desktop app for Work and Codex on 2026-07-23 (Fortune, xenospectrum);
  digg: "Voice Mode reaches existing Codex threads". An OpenAI forum thread still asks for a plain
  "Read aloud" button in Codex Desktop and Mobile; staff acknowledged, no timeline.
- Verified on the official changelog (learn.chatgpt.com/docs/changelog, newest entry 2026-12-04):
  Codex CLI 0.174.0 (2026-12-04) has "Use ChatGPT account preferences for Codex voice chat" and
  "Increase Linux voice callback periods at 48 kHz", so CLI voice chat is live and on Linux. Only the
  first half of the page was read.

- Verified on OpenAI's Codex voice page (learn.chatgpt.com/codex/features/voice): voice lives in the
  **ChatGPT desktop app** (Chat, Work and Codex) and **Codex on iOS** paired with a desktop host;
  the page does not mention the CLI or IDE. "Start voice chat" in an existing task or "Start new voice
  chat", a configurable voice-chat hotkey, interrupt it mid-response, plans Plus and up, voice in
  existing tasks "rolling out". **Only one voice chat at a time across the app; by voice you can
  start tasks, check existing ones, send follow-ups and switch to another task**, and voice "brings
  progress, blockers, and results back to your voice conversation". Powered by GPT-Live (cloud).
  Voice approval of permission prompts and spoken updates from background tasks are not stated.
- What that means for Sidetone: OpenAI now covers "voice to a specific session" and "hear progress"
  for Codex in its own app, as a cloud realtime conversation that steers tasks. It is not a spoken
  line written by the coding model, not several sessions announcing themselves in turn, and not for
  terminals.

## Multi-session overlays, panels and remotes (GitHub search "claude code sessions", created since 2026-11-10; descriptions only, all unverified, search budget spent)

A crowded month: dozens of new session dashboards. The ones touching Sidetone's ground:
- **MedRu/claude-island** (3*, c 2026-11-19): PySide6 desktop widget for sessions, plan limits,
  context, sub-agents, usage; **Windows**, macOS notch, Linux. A Windows glanceable widget, no voice
  or answering mentioned. (Not the known macOS "Claude Island".)
- **helloaiwithalex-oss/agent-huddle** (5*, c 2026-11-15, u 11-30): floating Mac widget, sessions as
  little bots, **answer their permission prompts** from it.
- **Ditou007/dekhrekh** (3*, c 2026-11-22): always-on-top macOS panel for several sessions: who's
  waiting, context left, usage, CI, PRs.
- **lima1016/pitwall** (4*, c 2026-11-10, u 12-03): "control tower" to approve, reply and track
  sessions from one screen.
- **gursewak8427/loop** (2*, c 2026-11-10, u 11-22): workspace control room for sessions with a phone
  app and **hands-free voice mode**.
- **tcsenpai/ccsend** (5*, c 2026-11-20): send messages to running Claude Code sessions over Claude
  Code's native local socket, no `claude -p` ("unofficial, research-based"). Worth a look as a way to
  deliver spoken follow-ups to a specific running session without a hook listener.
- Ehsu745/Vigil (terminal, one glowing polyhedron per session coloured by state incl. needs-you),
  theo-mrn/PNotch (Mac notch with sessions), yasaricli/codebuddy, zinkxx/agent-office and
  brstic/orchestrator (3D offices), stfnhdr/watch-em-code (second-monitor viewer).
- Dashboards / phone remotes: krispuckett/rounds (148*, a canvas of what sessions make),
  Ya-zid/pilotage (19*, PC + phone cockpit), alexmanokhin/vibe-wars, ncuria/nogt, foxpixelhq/bulbboard,
  danhhuynh/agent-hub, DeepSnowNeeL/claude-dashboard (sessions ask decisions as cards),
  romcodedao/tgbridge (Telegram), lucard17/ai-workbench (GNOME, Zellij tab status, notifications).
- Multi-session apps: fiberevm/studio (macOS), frostlogic-ab/oIDE, TR4SC3ND3NT/Corral (Linux, macOS,
  Windows), ZSlayerHQ/Synapse (coordination bus with decision cards).

## Not read (search hits, unverified)
- VeGETz/VoiceCode: hooks speak replies through Gemini TTS, Azure Speech or Kokoro (search summary).
- dev.to/souliane "Text-to-speech for Claude Code: hear what the agent is doing" (a personal hook).
- HeyAtom (heyatom.ai), Smalt (getsmalt.com), Ski (justski.it), themechanic-dev/claude-code-voice-console,
  storminthecastle realtime voice post: see the HN and GitHub lists above.

## What now overlaps Sidetone's differentiators
- Speaking **while the reply streams**, from a line **Claude writes itself (no extra LLM call)**: no
  new project found does this. Readback speaks at Stop from a rules-based (or opt-in Haiku) summary;
  LukasSchimpf reads the whole reply at Stop; VoiceMode-based tools have Claude call a speak tool.
- **Several sessions in turn + voice to a chosen session**: suraud's 10-voice (Mac, Japanese, on
  VoiceMode, tabs pick the target, right-Cmd push-to-talk, caption window) is the nearest; CVA and
  OpenAI's own Codex voice (one voice chat that starts, checks and switches tasks) do it inside their
  own apps rather than beside existing terminals.
- **Answering prompts from outside the terminal**: Readback (by voice), aq (one key, one queue, Linux
  TUI), agent-huddle and pitwall (widgets/panels), CVA (popups by click or voice). aq shares the
  attention story outright but has no voice and no overlay. A Windows overlay with hotkey answers and
  per-session voices remains unclaimed in what was found.
