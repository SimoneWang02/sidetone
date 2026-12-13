# What Claude Code users ask for (attention latency), by demand

Scouted 2026-12-13. Source 1: GitHub issues on anthropics/claude-code, sorted by reactions
(total reactions of all kinds, read via the GitHub API). "Closed 2026-08-17" on many feature
requests looks like a bulk close on that day, not a shipped feature (checked below where noted).

## 1. GitHub issues

### Notifications: a session needs you, or finished
| # | Title | Reactions | Opened | State | Ask |
|---|---|---|---|---|---|
| [13024](https://github.com/anthropics/claude-code/issues/13024) | Add hook for when Claude is waiting for user input | 81 | 2025-12-04 | closed 2026-08-17 | a hook that fires whenever Claude waits on the user |
| [9516](https://github.com/anthropics/claude-code/issues/9516) | User Interrupt Hook | 73 | 2025-10-14 | closed 2026-12-05 | a hook when the user presses Esc / interrupts |
| [29438](https://github.com/anthropics/claude-code/issues/29438) | Remote Control: push notifications on iOS when permission approval is needed | 69 | 2026-02-27 | closed 2026-08-17 | phone push when a permission prompt waits |
| [8985](https://github.com/anthropics/claude-code/issues/8985) | "Notification" hook doesn't work in VS Code extension native UI | 67 | 2025-10-05 | closed 2026-08-19 | bug: no needs-you hook in VS Code |
| [57230](https://github.com/anthropics/claude-code/issues/57230) | VS Code: native toast notifications when Claude needs attention | 61 | 2026-05-08 | open | OS toast when a session needs you |
| [10168](https://github.com/anthropics/claude-code/issues/10168) | Hook for user input/question events (UserInputRequired) | 55 | 2025-10-23 | closed 2026-08-17 | hook when Claude asks a question |
| [28765](https://github.com/anthropics/claude-code/issues/28765) | Push notifications for completed tasks in remote-control mode | 44 | 2026-02-25 | closed 2026-08-17 | phone push when a task finishes |
| [1288](https://github.com/anthropics/claude-code/issues/1288) | Sound notifications | 44 | 2025-05-24 | closed 2025-08-22 | a sound when done / waiting |
| [13922](https://github.com/anthropics/claude-code/issues/13922) | Configurable timeout for idle_prompt notification hook | 43 | 2025-12-13 | open | the 60 s idle notice is too slow; make it configurable |
| [29928](https://github.com/anthropics/claude-code/issues/29928) | Built-in completion notifications for VS Code extension | 41 | 2026-03-01 | closed 2026-10-22 | notice when a VS Code session finishes |
| [12046](https://github.com/anthropics/claude-code/issues/12046) | Option to disable notifications | 41 | 2025-11-20 | closed 2026-08-17 | the opposite: fewer notices |
| [26581](https://github.com/anthropics/claude-code/issues/26581) | System notifications when Claude needs attention or completes tasks | 34 | 2026-02-18 | closed 2026-08-17 | OS notification, needs-you and done |
| [74914](https://github.com/anthropics/claude-code/issues/74914) | Desktop app fires "Claude is ready" on focus switch but not Alt-Tab | 35 | 2026-07-06 | closed 2026-11-28 | bug in the desktop app's ready notice |
| [106491](https://github.com/anthropics/claude-code/issues/106491) | Desktop (macOS): "Task complete" notifications posted muted | 12 | 2026-11-01 | open | done notice has no sound/banner |
| [2427](https://github.com/anthropics/claude-code/issues/2427) | Audio notification on task completion | 11 | 2025-06-22 | closed 2025-08-21 | sound on done |
| [36850](https://github.com/anthropics/claude-code/issues/36850) | Terminal bell (BEL) when waiting for tool approval | 9 | 2026-03-20 | closed 2026-08-17 | bell on permission wait |
| [15795](https://github.com/anthropics/claude-code/issues/15795) | Audio notifications for permission prompts and task completion | 7 | 2025-12-30 | closed 2026-03-14 | sound for both |

### Spoken replies (TTS) and voice
| # | Title | Reactions | Opened | State | Ask |
|---|---|---|---|---|---|
| [42700](https://github.com/anthropics/claude-code/issues/42700) | TTS readback of responses + voice mode for Remote Control sessions | **97** (82 in Nov) | 2026-04-02 | open | replies read aloud, voice both ways |
| [104372](https://github.com/anthropics/claude-code/issues/104372) | Voice mode (talk + spoken replies) in the mobile Code tab for Remote Control | 28 | 2026-10-22 | open | two-way voice on the phone |
| [108890](https://github.com/anthropics/claude-code/issues/108890) | Desktop app: two-way voice chat with any session of a project (Codex app already offers this) | 27 | 2026-11-10 | open | talk to any session; cites Codex |
| [104784](https://github.com/anthropics/claude-code/issues/104784) | 2 way voice to code | 17 | 2026-10-24 | open | talk and hear back |
| [58429](https://github.com/anthropics/claude-code/issues/58429) | [A11y] Built-in option to speak Claude's responses aloud | 15 | 2026-05-12 | closed 2026-08-25 | accessibility: read replies |
| [50720](https://github.com/anthropics/claude-code/issues/50720) | JARVIS-style voice-to-voice hands-free mode | 15 | 2026-04-19 | closed 2026-06-08 | hands-free both ways |
| [45863](https://github.com/anthropics/claude-code/issues/45863) | Add text-to-speech / voice output to Claude Code CLI | 1 | 2026-04-09 | closed 2026-05-25 | TTS in the CLI |
| [37369](https://github.com/anthropics/claude-code/issues/37369) | Bidirectional voice mode in VS Code | 0 | 2026-03-22 | closed 2026-03-26 | two-way voice in VS Code |
| Voice *input* asks (dictation, not output): [31724](https://github.com/anthropics/claude-code/issues/31724) voiceLanguage setting 55; [33170](https://github.com/anthropics/claude-code/issues/33170) STT language 40; [31599](https://github.com/anthropics/claude-code/issues/31599) custom vocabulary 33; [74534](https://github.com/anthropics/claude-code/issues/74534) configurable dictation timeouts 31; [50214](https://github.com/anthropics/claude-code/issues/50214) Russian 31; [32497](https://github.com/anthropics/claude-code/issues/32497) voice mode in WSL2 6 |

### Many sessions at once
| # | Title | Reactions | Opened | State | Ask |
|---|---|---|---|---|---|
| [41836](https://github.com/anthropics/claude-code/issues/41836) | No session identifier sent to MCP servers | 46 | 2026-04-01 | open | tell concurrent sessions apart |
| [69554](https://github.com/anthropics/claude-code/issues/69554) | --worktree support for parallel sessions in VS Code | 35 | 2026-06-19 | open | parallel sessions in VS Code |
| [89783](https://github.com/anthropics/claude-code/issues/89783) | Programmatically spawn multiple named child sessions | 21 | 2026-08-26 | open | fan-out of named sessions |
| [24537](https://github.com/anthropics/claude-code/issues/24537) | Agent Hierarchy Dashboard: real-time view of multi-agent workflows | 20 | 2026-02-09 | open | one live view of all agents |

### Status line / terminal title
| # | Title | Reactions | Opened | State | Ask |
|---|---|---|---|---|---|
| [7229](https://github.com/anthropics/claude-code/issues/7229) | Terminal window title settings | 50 | 2025-09-06 | open | control the tab/window title |
| [17951](https://github.com/anthropics/claude-code/issues/17951) | Terminal title configuration (script-based, like statusLine) | 35 | 2026-01-13 | closed 2026-08-17 | title from a script, e.g. state |
| [15029](https://github.com/anthropics/claude-code/issues/15029) | session_name in statusline JSON | 46 | 2025-12-22 | closed 2026-05-18 | name each session in the status line |
| Usage in the status line (most-wanted status line data, not state): [5621](https://github.com/anthropics/claude-code/issues/5621) 71, [20636](https://github.com/anthropics/claude-code/issues/20636) 59, [8412](https://github.com/anthropics/claude-code/issues/8412) 46 |

### Answering permission prompts from elsewhere
- [29438](https://github.com/anthropics/claude-code/issues/29438) iOS push for permission approval, 69 (above).
- [29006](https://github.com/anthropics/claude-code/issues/29006) Enable Remote Control for sessions in the Desktop app, 165, closed 2026-08-17.
- [34255](https://github.com/anthropics/claude-code/issues/34255) Remote Control: connection drops silently, no recovery, 112, open.
- [28351](https://github.com/anthropics/claude-code/issues/28351) slash commands over remote-control, 138, closed 2026-08-17.

### More, from a search on attention, sessions and questions
- [73125](https://github.com/anthropics/claude-code/issues/73125) AskUserQuestion: "No response after 60s — continued without an answer", **413**, opened 2026-07-02, closed 2026-07-04 (144 comments). The biggest attention-latency signal found: people away from the screen came back to find Claude had answered its own question. Fixed or reverted within two days (not read in detail).
- [58243](https://github.com/anthropics/claude-code/issues/58243) Agent view: sort by most recently updated, 32, open; [66202](https://github.com/anthropics/claude-code/issues/66202) mark an agent session done / dismiss it from the agents view, 25, closed 2026-08-17; [16901](https://github.com/anthropics/claude-code/issues/16901) /list-sessions, 59, closed. So Claude Code now has an "agents view" (TUI and VS Code) listing sessions; asks are about sorting and dismissing in it.
- [29214](https://github.com/anthropics/claude-code/issues/29214) Remote Control mobile app shows permission prompts despite skip-permissions, 87, open.

### What Anthropic answered (maintainer comments, read 2026-12-13)
On 2026-08-17 a Claude Code maintainer closed a batch of these with "this exists today" answers:
- **Hooks for waiting / questions** (#13024, #10168): use `PreToolUse` with matcher `AskUserQuestion`, `PermissionRequest` (fires at once), and `Notification` types `permission_prompt` (~6 s), `idle_prompt` (~60 s), `elicitation_dialog`. The ask for a configurable idle delay (#13922, 43) is still open.
- **Phone push** (#29438, #28765): shipped. `/config` → "Push when actions required" (permission prompts and questions) and "Push when Claude decides" (e.g. a long task finished), to the Claude mobile app, for Remote Control sessions.
- **OS / sound notifications** (#26581, #36850): Claude Code emits a notification when done or waiting; desktop notices on by default in Ghostty, Kitty, iTerm2; `"preferredNotifChannel": "terminal_bell"` rings the bell on permission waits and when a task finishes.
- **Terminal title** (#17951): set `CLAUDE_CODE_DISABLE_TERMINAL_TITLE=1` and have a hook return a `terminalSequence` with an OSC title. #7229 (50) still open.
- **User interrupt hook** (#9516, 73): closed as completed 2026-12-05 by an Anthropic engineer, no comment saying how (not checked further).
- **VS Code toast when it needs you** (#57230, 61): open, no maintainer reply. #29928 closed as its duplicate.
- **Spoken replies** (#42700, 97): open, no maintainer reply. #58429 (a11y read-aloud) closed as a duplicate of it; #45863 and #50720 closed by the inactivity bot ("not planned"). Two-way voice asks from Oct–Nov 2026 (#104372 28, #108890 27, #104784 17) open, no reply. #108890 says the Codex app already has two-way voice with any session.

## 2. Hacker News (from 2026-10-01)

Stories since 2026-10-01 matching "claude code agents" with over 40 points (Algolia search):
- [Ask HN: What's your current AI agentic setup?](https://news.ycombinator.com/item?id=50366117), 573 points, 718 comments, 2026-11-04. Read in full for attention and voice (below).
- [Tmux and Claude Code: Sessions, Send-Keys, and the Ceiling](https://news.ycombinator.com/item?id=50148855), 174 points, 128 comments, 2026-10-19 (not read).
- [Show HN: Corgi, a helpful {agent, terminal} multiplexer](https://news.ycombinator.com/item?id=50214373), 142 points, 48 comments, 2026-10-23 (not read).
- [Show HN: Offrun – manage every coding agent from one workspace](https://news.ycombinator.com/item?id=49942434), 78 points, 68 comments, 2026-10-03 (not read).
- [From one Claude Code session to a team of agents](https://news.ycombinator.com/item?id=50710011), 62 points, 38 comments, 2026-12-01 (not read).
- Also high but off the story: "Claude Code regularly sends each background agent's transcript to its model" (591), "Don't Ask Again exposes passwords" (629).

What people in the Ask HN thread (Nov 2026) say about noticing sessions and voice, short quotes:
- Sound cues per state, built by hand: "A custom plugin to ring a bell whenever a task is finished and a gong when a question needs an answer, that way I can play backgammon or mahjong in the meantime" ([50373796](https://news.ycombinator.com/item?id=50373796)). Same idea as Sidetone's two signals.
- Multiplexers that ping: "Herdr is awesome - it pings me when an agent is done or needs my attention and shows me all my terminal panes that are running an agent that I can access with one click" ([50373956](https://news.ycombinator.com/item?id=50373956)); "configure `tmux` to show alert popups when one of the clauds finished its work or needs my input" ([50391245](https://news.ycombinator.com/item?id=50391245)); "a little board in tmux ... indicators of activity / needs me to take a look" ([50386447](https://news.ycombinator.com/item?id=50386447)); "CMUX ... + Stream Deck that shows me which agent has finished" ([50378479](https://news.ycombinator.com/item?id=50378479)); "I get notified when they need me" (own frontend, [50378016](https://news.ycombinator.com/item?id=50378016)); "notification sound for when an agent done" ([50409929](https://news.ycombinator.com/item?id=50409929)). Tools named: herdr, belfry (tmux), Hangar, Remuda, cmux, Rex.
- The open question, asked plainly: "With several running at once, how do you know one is ready for review: a notification, or do you just check on them between other work?" ([50451027](https://news.ycombinator.com/item?id=50451027)).
- Limits: "I used to work with up to 6 Claude CLIs in parallel and couldn't go further" ([50370886](https://news.ycombinator.com/item?id=50370886), who went "voice first, I mostly speak" with a phone companion); "I try not to run more than three sessions at once" ([50367399](https://news.ycombinator.com/item?id=50367399)); "I don't want to multi-task several agents, spreading my attention thin" ([50378706](https://news.ycombinator.com/item?id=50378706)).
- Hands-free voice with Claude Code, built by hand: "my very own voice interface where I don't even need to look at a screen ... kokoro, parakeet ... hooks into claude code where each project gets it's own session", with an Android app so a Bluetooth headset button takes "my turn"; "I hate pre-emptive voice agents ... So I have an intentional turn concept" ([50381098](https://news.ycombinator.com/item?id=50381098)). Very close to Sidetone (Kokoro, hooks, a session each, push-to-talk).
- Wants: "voice integration without having to click on the speaker icon ... I want the ability to get off my chair and away fr[om the screen]" ([50373255](https://news.ycombinator.com/item?id=50373255)); "voice input ... on Linux they all frankly suck. So I made my own" ([50380334](https://news.ycombinator.com/item?id=50380334)). Dictation tools named: Wispr Flow, Handy (Parakeet).
- Snoozing / hiding sessions "so I can focus on what needs me now" (praise for a commercial app, [50376898](https://news.ycombinator.com/item?id=50376898)).

Voice with coding agents, HN comments since 2026-10-01 (Algolia comment search "voice claude code", 110 hits, most off-topic):
- "One thing that would make it nicer would be voice support for Claude Code, so I could watch the game and chat with CC what could be done better, without having to read/write" ([50302771](https://news.ycombinator.com/item?id=50302771), 2026-10-30).
- "The lack of a true voice mode is curious at this point: ChatGPT has had it for a long time" ([50300119](https://news.ycombinator.com/item?id=50300119), 2026-10-30, thread on an Anthropic assistant harness); in the same thread on its voice calls: "did not feel realtime ... in the middle of talking to me it would stop to do work" ([50295795](https://news.ycombinator.com/item?id=50295795)).
- "I wanted to really keep Claude but ChatGPT voice mode is too good" ([50367582](https://news.ycombinator.com/item?id=50367582)); "claude voices are meh" ([50771644](https://news.ycombinator.com/item?id=50771644)). Voice quality is compared against ChatGPT.
- Built by others, same parts as Sidetone: "Show HN: Audio-chat-box – offline speech in and out for any program" (Kokoro + Parakeet + Silero VAD, [50287289](https://news.ycombinator.com/item?id=50287289), 2026-10-29); SKI "a voice-first coding harness" (dead post); obeya (narrated demo videos you answer by voice, phone remote control).
- "Ask HN: Do you have daily voice conversations with AI?" (2026-11-09): "I think voice interfaces for AI are the future ... I was using speech to text when prompting Claude code but stopped" ([50430008](https://news.ycombinator.com/item?id=50430008)).

## 3. Reddit
Not reachable from here: reddit.com answered 403 to a plain request, and the web search tool refuses the reddit.com domain. No Reddit data in these notes.

## 4. Tools people build to notice agents (HN, Oct–Dec 2026, story points)
- [Rex is now available to everyone](https://news.ycombinator.com/item?id=50749139), 1117 points, 2026-12-03: a multiplexer with a mobile app and "support for agent notifications".
- [Herdr has released native app](https://news.ycombinator.com/item?id=50298436), 368 points, 2026-10-30: praised for its "agentic inbox [see which agents are waiting for your input/working/idle etc]" ([50303907](https://news.ycombinator.com/item?id=50303907)).
- [How I'm fighting the AI brain fry](https://news.ycombinator.com/item?id=50416363), 317 points, 2026-11-08: "the problem is context switching ... impossible to focus deeply on one task if your thought process is constantly interrupted every few minutes" ([50417584](https://news.ycombinator.com/item?id=50417584)). The cost of being pinged, not only of missing a ping.
- [Codex CLI installs a persistent background daemon](https://news.ycombinator.com/item?id=50060694), 610 points: complaint that Codex's notifications are "token-burning distractions that are glitchy ... I'd get a random beep about a minute later when the agent had been waiting" ([50065919](https://news.ycombinator.com/item?id=50065919)). A late beep is a complaint of its own.
- [A Terminal Protocol for Program Status (OSC 7501)](https://news.ycombinator.com/item?id=49984159), 188 points, 2026-10-06: a proposed escape code for "working / done / needs input"; a reply: "when an agent is done or needs something, it emits a bell ... desktop notification if I'm not in the terminal, or a toast from my multiplexer if I'm in the terminal" ([50013800](https://news.ycombinator.com/item?id=50013800)).
- Small Show HNs: Pippin "message your agents from any device" (53), Pocketty "iPhone SSH terminal that pings you when an agent is blocked" (32; "I don't have to babysit my agents at all"), a tool to "avoid missing HITL steps in claude code" ("sometimes I forget to answer the conversation when it needs my input", 2), Muster, a Mac menu-bar switcher where ⌥Tab "show[s] you agents that are waiting for you first, agents that are still going second" (1).

## Top asks (ranked by demand)
| # | Ask | Demand | Anthropic | Sidetone already? |
|---|---|---|---|---|
| 1 | Don't let a question go unanswered while I'm away (AskUserQuestion moved on after 60 s) | #73125: 413 reactions | fixed within 2 days | likely yes: says "I need your input" and holds questions (`permissions.py`); not checked against AskUserQuestion |
| 2 | One place that shows which agent waits, works, or is idle, waiting ones first | HN: Rex 1117 pts, Herdr app 368 pts (stories, not issues); #58243 agents-view sort 32 | "agents view" exists; sort open | yes, the overlay panel; "waiting first" order unknown |
| 3 | A signal the moment Claude waits on me (hooks for input, interrupt, faster idle) | #13024 81 + #9516 73 + #10168 55 + #13922 43 = 252 | hooks exist; idle delay (~60 s) not configurable, open | yes, from Stop/PermissionRequest at once, not the 60 s idle notice |
| 4 | OS / IDE notice when a session needs attention or finished | #57230 61 (open, no reply) + #29928 41 + #26581 34 = 136 | bell/desktop notices in some terminals; VS Code toast still open | yes (overlay, voice, sounds), on Windows only |
| 5 | Replies read aloud | #42700: 97 (82 in Nov) + #58429 15 + #50720 15 = 127 | open, no maintainer reply; others closed as duplicates or inactive | yes, the core feature |
| 6 | Approve prompts / get pinged away from the terminal | #29438 69 + #28765 44 (+ Remote Control in Desktop 165) | shipped: push to the Claude mobile app via `/config` | from another window yes (hotkeys); phone no |
| 7 | Session state in the terminal title or tab | #7229 50 (open) + #17951 35 | do it with a hook's OSC sequence | partly: tints terminals; title unknown |
| 8 | Two-way voice with any session (talk and hear back) | #104372 28 + #108890 27 + #104784 17 = 72, all opened Oct–Nov 2026 | open, no reply; #108890 says Codex has it | yes on the desktop (push-to-talk to a chosen session); phone no |

Caveats: reaction counts are all reactions, not only thumbs-up. Lookups used: 12 (one failed gh call, one rejected search; several GitHub searches were batched into one GraphQL call). Reddit not reachable. HN threads named "not read" were not opened.
