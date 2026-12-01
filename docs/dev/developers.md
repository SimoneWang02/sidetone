# Who the developers are

What developers' setups and agent workflows look like, so Sidetone fits the people most likely to
use it. Researched 2026-11-30 by three research agents from surveys, vendor posts and papers;
each line names its source. Figures from preprints and recent surveys were sometimes read only
in part (marked). **M** = measured, **A** = anecdote.

## The answer in short

- Sidetone fits **Claude Code users who run a few sessions at once**: about a third of agent
  users, usually 2–3 sessions, in worktrees plus tmux or terminal tabs.
- Those early adopters are **mostly on macOS**, while developers as a whole are half on Windows.
  Sidetone runs on Windows only (the Mac port is on `mac-overlay`, not merged).
- **VS Code** is where most of them work, so the extension is the right place to hook in.
- Having an agent **open visible sessions** is a power-user wish; Claude Code's Agent View
  (`claude --bg`) already does it. Sidetone should make those sessions speak, not build its own.
- **About 37% work mostly in an office**, where speaking aloud is awkward: headphones and a
  chime-only mode matter.

## Setup (all developers)

- **Operating system** (M, Stack Overflow 2025, more than one answer allowed): Windows 49.5%,
  macOS 32.9%, Ubuntu 27.7%, WSL 16.8%. The 2026 survey dropped the question.
  An X poll by The Pragmatic Engineer (Sep 2026, ~4,000 votes, his "bubble"): macOS 61.6%,
  Linux 24.2%, Windows 12.8%. https://survey.stackoverflow.co/2025/technology
- **Editor** (M, SO 2025 professionals): VS Code 76.2%, Visual Studio 29.7%, IntelliJ 28.4%,
  Vim 24.0%, Cursor 19.3%, Claude Code 10.0%. SO 2026: VS Code 70.9%.
- **Work in a terminal**: no number found. Claude Code, terminal-first, went from ~3% at work
  (JetBrains, mid-2025) to 39% (JetBrains Developer Ecosystem 2026, 47% in the US).
  https://blog.jetbrains.com/research/2026/08/ai-coding-agent-adoption-2026/

## AI and agents

- **Daily AI use** (M): 50.6% of professionals (SO 2025); 73% of assistant or agent users
  (SO 2026); DORA 2025: 90% use AI at work, median 2 hours a day.
- **Agents** (M): JetBrains 2026: 90% of professionals use coding agents weekly, 68% daily.
  SO 2025 counted only ~32% using agents at work; the surveys define "agent" differently.
- **Which agent** (M): SO 2026, used in the past year: Claude Code 65.5%, Copilot 58.7%,
  Codex 29.5%, Cursor 25.5%. JetBrains 2026, at work: Claude Code 39%, Copilot 21%, Codex 16%.
- **Trust** (M): SO 2026: 48% trust AI "when I can easily verify the output"; the costliest
  mistake is plausible but wrong code (69.3%).

## Several sessions

- **How many run more than one** (M): SO pulse survey, Apr 2026, n≈1,100: 69% use a single
  agent, 17% several specialised, 16% several coordinated; 68% prefer a predictable single
  agent; of those using several daily, 70% use Claude Code.
  https://stackoverflow.blog/2026/05/27/agents-on-a-leash-agentic-ai-remains-mostly-monitored-at-work
  GitKraken 2026 (n=554, keen users): ~45% of Codex and Cursor users run agents in parallel.
- **How many at once** (A): mostly 2–3, sometimes 5–10. Never measured.
- **How** (A): git worktrees plus tmux or terminal tabs; cloud agents for riskier work
  (https://simonwillison.net/2025/Oct/5/parallel-coding-agents/). Anthropic's Agent View
  (`claude --bg`, May 2026) lists background sessions and says when one needs you.
- **While it works** (M, small studies, read in part): switching tasks 0–101 times an hour,
  33% of time on agent work, one person set 10-minute timers to remember to check back
  (arXiv 2610.33588, 11 developers). "Too long to watch, too short to leave" (Google, arXiv
  2610.27170). In a UCSD study all 13 watched the agent work.
- **Noticing** (A): people build their own phone pushes from hooks (ntfy); many just check.
- **Pain points** (M): users approved 97% of permission prompts, so auto mode became the
  default on 2026-08-14 (https://claude.com/blog/auto-mode-default-in-claude-code); review time
  up 91% on AI-assisted teams (Faros, via LeadDev); cost a barrier for 38% (SO 2026).
- **Visible peer sessions** (A): Claude Code issues ask to "spawn a peer, not a subagent"
  (Jun–Jul 2026). Anthropic's docs recommend subagents for work that only reports back.

## Voice and sound

- No survey counts voice use with agents. Happy (an agent client) has ~7% of its ~1,000 daily
  users on voice; engineers who use it speak 10–50% of their prompts, held back by feeling
  "goofy" at a desk, noise and accents (A, https://leaddev.com/technical-direction/engineers-are-coding-out-loud).
- Claude Code's `/voice` (push-to-talk input) rolled out from 2026-03-03. The request for
  replies read aloud (anthropics/claude-code#42700) has 82 reactions.
- peon-ping (game voice lines on agent events, ~5k stars): on HN people tired of the novelty
  and wanted "per-project, event-specific messages" (A, https://news.ycombinator.com/item?id=46985151).
- **Workplace** (M, SO 2025): 32.4% remote, 12.6% their choice, 17.2% hybrid mostly remote,
  19.9% hybrid mostly in person, 17.9% in person. No developer data on headphones.
