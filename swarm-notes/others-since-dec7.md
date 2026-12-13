# Others since 2026-12-07 (scout run 2026-12-13)

Budget: 12 web lookups. Notes written as I go.

## Heard (heardlabs/heard)

- https://github.com/heardlabs/heard , 2,279 stars (2026-12-13), created 2026-04-24, last push 2026-12-06.
  Verified (GitHub API: repo, releases, commits, README).
- Nothing new in the engine since 2026-12-01: the commits on main since 2026-11-25 are README
  answers and a docs link (last one 2026-12-03). Latest release on the repo is v2.0.16 of the
  closed app (2026-11-08: shorter phone texts, "text me when this finishes").
- Streaming: no. Hooks are Stop, PreToolUse, PostToolUse, UserPromptSubmit; it speaks a summary
  after the fact ("judgment-based narration"), nothing on MessageDisplay.
- Windows: "headless, experimental" daemon, no menu-bar app, `heard run` does not narrate on
  Windows. Mac remains the real target.
- Push to talk: still paid. README: "It speaks; it does not listen. Push to talk and voice
  replies are app features on Power" ($24/mo yearly, $30 monthly). Right Command key, a
  "Listening" pill, a soft light at the screen edge.
- Already in their paid app (not new, but worth knowing): Parrot answers "what needs you"
  with a count first ("Two things need you"), at "Shorter" it names what is still waiting
  ("Two more updates, on the deploy and the merge"); several decisions in one phone text.
- What it does that Sidetone does not: phone texts and calls to the agent, a count-first
  spoken digest of what is waiting; cloud voices.

## GitHub search "claude code voice", created after 2026-12-04

All 0 stars; none speak agent output:
- JaysTilted/claude-code-voice-re (2026-12-10): reverse-engineering of Claude Code 2.1.340's
  native /voice (dictation). Unverified beyond the description. Tells us /voice is still
  dictation in 2.1.340.
- lucaslobasso/claude-actions (2026-12-08): quick-action buttons for Claude Code, voice input
  and hand-off to a fresh session. Unverified.
- urbanAspect/pheme-voice (2026-12-08): Windows PC microphone and speakers for a Linux server
  over SSH, for Claude Code /voice in VS Code Remote-SSH. Unverified. Relevant to Sidetone's
  WSL audio path only as a reference.

## Claude Code itself (CHANGELOG.md, versions 2.1.335 to 2.1.346; dates from npm)

Verified (raw CHANGELOG.md on anthropics/claude-code, release dates from the npm registry).
No spoken replies, no read-aloud, no TTS anywhere up to 2.1.346 (2026-12-11). /voice is still
dictation; 2.1.345 only fixes `/voice on` being refused as an unknown mode.
"Which session needs me", growing in the VS Code extension only:
- 2.1.336 (2026-12-03): [VSCode] a View button on the notification for a session that waits
  behind another in the same panel; `←` opens agent view on the first press.
- 2.1.340 (2026-12-08): [VSCode] the start screen's recent sessions now show which one needs
  your input.
Changes that touch Sidetone's hooks:
- 2.1.345 (2026-12-10): "Fixed background hooks failing silently: you now see when one fails,
  and Claude gets the message of an `async` hook that exits with code 2". listen.sh relies on
  asyncRewake + exit 2; worth a check that nothing changed in how the follow-up arrives, and
  that a failing report.sh now shows up in the terminal.
- 2.1.345: tool, permission and Stop hooks now receive `model` and
  `context_window.context_window_size` (usage.py could read context size from the hook
  instead of guessing).
- 2.1.339 (2026-12-07): Windows, Bash refuses commands whose backslashes a PreToolUse hook
  doubled (not Sidetone's case: its hooks run in WSL).
- 2.1.337 (2026-12-04): the "Claude is waiting for your input" notification no longer fires
  while a background subagent waits on its own command.

## Codex, Cursor, Copilot, Gemini CLI (one web search, snippets only: all unverified)

The search found nothing dated December 2026 for the big tools; what it says, unverified:
- Codex CLI: `/voice` or F8 starts a spoken conversation in which Codex answers aloud; on by
  default since 0.156 (September 2026), "depends on build". Not new since 2026-12-01.
- Cursor: "Voice Chat with Agents", powered by xAI's Grok Voice, on iOS and web. Date not seen.
  Headline: "Cursor and Google Give Coding Agents a Voice, Claude Code Stays Silent"
  (https://opentools.ai/news/cursor-google-coding-agents-voice-claude-code-silent-2026).
  Worth one fetch next time to get the date: if it is December, it is the biggest news here.
- Google: voice mode is in Antigravity (Gemini Live), not in Gemini CLI.
- GitHub Copilot: experimental Voice Mode in VS Code that reads answers aloud, individual plans.
- None of these is said to do "which of my sessions needs me" by voice, or a spoken line
  while the reply streams.

New names from the same search (checked below with the GitHub API where possible):
- ElMastho/Agent-Voice: "Hear your AI coding agent and answer it by voice. Local, CPU-only FR/EN
  speech for Claude Code, Codex, Gemini CLI and Cursor, with a glass status widget."
- vois-so/agent-voice: speaks at the end of a task in a "Vois Studio" voice; Claude Code plugin
  plus hooks for Codex, Cursor, Gemini CLI.
- HalbonLabs/agent-voice: "Spoken TL;DR summaries for coding agents (Claude Code, Codex, Kimi).
  Adds a plain-language <spoken> summary to replies and reads it aloud. Windows and macOS."
  (The same trick as Sidetone's speak tag.)
- agentsroom.dev "Voice Mode: talk to your AI coding agents and hear them reply" (unverified).
- Agent Callout, https://agentcallout.com/ : "Voice Notifications for AI Coding Agents"
  (unverified).

HN: the Algolia request failed (400, an unescaped `>` in my filter); no retry, out of budget.

## The three agent-voice repos (verified: GitHub GraphQL, README read)

None was created after 2026-12-05, but none was on the known list either.

- **ElMastho/Agent-Voice**, https://github.com/ElMastho/Agent-Voice , 0 stars, created
  2026-10-11, last push 2026-11-24, GPL-3.0. Verified. The closest match to Sidetone found so
  far: Windows 11 first (macOS and Linux beta), a Windows .exe download with no Python, all
  local on the CPU (Piper by default, Kokoro opt-in, Whisper). A black notch at the top of the
  screen with a dot per conversation (busy / needs you); approvals and questions from every
  agent in one list, Allow/Deny by click or by voice ("approve Codex", "the second one"); after
  an answer a tone and the mic opens, and the reply goes to that conversation; "Hey Claude,
  tell Codex to run the tests". Several conversations each with a colour and voice pitch, a
  second one waits its turn and is announced by name. Asks Claude Code for a "Voice summary:"
  line; speaks progress notes between tool calls too. Covers Claude Code, Codex, Gemini CLI,
  Cursor, Cline, Antigravity, Claude Desktop, ChatGPT and Claude in the browser. Extras: "while
  you were away" digest, sends "Continue." after a usage limit resets, 18:00 daily recap,
  other apps duck to 30% while it speaks and videos pause while you reply, ntfy phone push,
  scheduled and saved prompts, a screenshot of the window you look at sent with your question.
  Does that Sidetone does not: many agents beyond Claude Code, a wake phrase, answering
  multiple-choice questions by voice, audio ducking, resume after limit, a .exe with no WSL.
  Sidetone still has what it lacks on paper: speech starting while the reply streams, words
  to a busy session mid-turn (steer), hotkeys for allow/deny without the mouse.
- **HalbonLabs/agent-voice**, https://github.com/HalbonLabs/agent-voice , 0 stars, created
  2026-08-08, last push 2026-12-11, MIT. Verified. Two hooks per agent: UserPromptSubmit asks
  for a `<spoken>` TL;DR at the END of the reply, Stop speaks it (not while streaming). Prefixes
  the spoken line with measured facts: the turn's diff, whether tests actually passed, and says
  so when the model claims success over red tests. An intent tone per turn (question, done,
  blocked, failed) and an "attention policy" for when words follow. Six agents (Claude Code,
  Codex, Kimi, Qwen Code, Droid, Goose), Windows and macOS, edge-tts or Kokoro, `voice stop` /
  `shush` typed as a message, Ctrl+Alt+S stop hotkey on Windows.
  Does that Sidetone does not: checks the model's claim against the real test result and says
  so out loud; a distinct tone per turn outcome.
- **vois-so/agent-voice**, https://github.com/vois-so/agent-voice , 1 star, created
  2026-11-05, last push 2026-12-05, MIT wrapper around the closed Vois Studio app (Apple
  Silicon or Windows, license needed, Free tier). Verified. Speaks a summary at the end of a
  task and says when it waits for approval. Nothing Sidetone lacks; a vendor funnel.

## Worth borrowing

- HalbonLabs: check "tests pass" claims against the real tool result and say it in the
  spoken line when they disagree (the hub sees PostToolUse already).
- ElMastho: when several things wait, a spoken "while you were away" digest on return
  (Heard's paid app does a count-first version: "Two things need you").
- ElMastho: duck other apps' audio while a line plays (a setting, off by default).
- HalbonLabs: a short tone per outcome (question, done, blocked, failed) before or instead of
  words, as a setting.
- Claude Code 2.1.345: hooks now get `context_window.context_window_size`; and a failing async
  hook is now shown: re-test listen.sh's exit-2 wake on 2.1.345+.

## Searched, found nothing

- Claude Code up to 2.1.346 (2026-12-11): no spoken replies or read-aloud; /voice still
  dictation (verified in the changelog).
- Heard: no engine change since 2026-12-01; still no streaming speech, Windows still headless
  and experimental, push to talk still paid only.
- GitHub repos named "claude code voice" created after 2026-12-04: four, all 0 stars, none
  speaks agent output.
- Gemini CLI: no built-in spoken replies seen (snippet only).

## Not done (budget of 12 lookups spent)

- Hacker News: the Algolia request failed (400); not retried.
- Reddit r/ClaudeAI: not searched.
- Cursor's "Voice Chat with Agents" (Grok Voice) and Copilot's Voice Mode: dates not checked;
  the opentools.ai article above is the one page to read next.
- agentsroom.dev Voice Mode and agentcallout.com: not opened.
