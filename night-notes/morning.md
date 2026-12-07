# The morning merge, 2026-12-07

From the six night reports at 06:30, and what changed on the branches by 07:30.
Each branch has its own report, `NIGHT-REPORT.md`, for the details.

**The point.** 44 bugs are fixed, each with a test that fails without its fix. No code
file is changed by two branches, so the code merges cleanly in any order. Merge hub and hooks
together: each fixes half of the same bug. Afterwards restart the hub and the overlay, and
reinstall the VS Code extension. None of the fixes has been tried by you by hand.

## 1. The six branches

| Branch | What it brings | After merging | Before merging |
|---|---|---|---|
| hooks | 19 fixes (9 of them found by the hub and voice sessions' reviews), `display.sh` 40% faster (3.4 to 2.0 ms a batch), a new `tests/test_hooks.py`. Worst: the cancel key said "Stopped" while the session ran on (with an agent at work). | Nothing: the hooks run from the checkout and are live at once. | Merge with hub, never alone. |
| hub | 10 fixes. One changes what a key does: with "Clear X?" or "End X?" up, the cancel key now only takes the question back (b82ac3f, on the orchestrator's word; try it). Worst: your spoken words could go to a session's background agent instead of the session. | `sidetone hub restart`. | Not on GitHub (auto mode refused the push). It is a local branch of the same repository, so it merges without a push; pushing main afterwards may be refused the same way, so push by hand. |
| voice | 9 fixes, and 6 tests of push-to-talk where it meets the other keys. Worst: a long recording could take gigabytes, and English lines could be read in another language's voice. | `sidetone hub restart` (the voice is hub code). | Nothing. |
| overlay | 6 fixes (the sixth: the VS Code extension now refuses a run folder that is a link or not yours), a test that compiles `Overlay.cs`, 2 mends of test tools. Worst: with the display asleep, one working session used a whole core. | `sidetone overlay restart`; `sidetone vscode install` and reload the VS Code window. | Nothing. |
| design | No code: 15 proposals, pictures in `~/personal/sidetone-night/design-pictures/`, a private page drawing the first eight. | Nothing. | Nothing. |
| research | No code: measurements, an evaluation, the merge rehearsal. | Nothing. | Nothing. |

Two things before any merge:

- **Every branch adds `NIGHT-REPORT.md` at the root.** That is the only conflict. Merged as
  they are, three merges stop on it, and two more reports silently land at the root and then
  collide. My recommendation: keep the reports and `night-notes/` out of main. Delete them
  on main's side of each merge, and keep the branches as the record. If you want them in
  main, move each to a folder of its own first, for example `docs/dev/night/2026-12-07/`.
- **Restart only when you are not talking**: look first with `pgrep -x parec -a`. Then
  `sidetone status` says whether the hub or overlay is still older than the code.

New hooks with the old hub are safe for the minutes in between: no hook changed what it sends
the hub or expects back. The worst until the restart: words for a session whose agent works
after its turn wait until the agent ends (the hooks session's table, their section 7: hooks
alone delay words, the hub alone gives some to the agent).

## 2. For you to decide

Every item from the six reports, duplicates joined, most important for a user first. The
owner's recommendation is in one sentence after each.

1. **A turn that ends without its spoken line is silent** (research). One in 130 turns,
   mostly replies that wait on background work. Say "<name> is done" in the session's
   voice, as a setting, on by default.
2. **A background agent's permission prompt can sit open for minutes while the light says
   "done"** (hub, a proven bug left for you). Read Claude Code's session file, which says
   `waiting`, and show "needs you".
3. **Permission prompts wait 6 seconds before they are spoken** (research). Speak one at once
   when its terminal is not in front. It needs a new extension version.
   Related, from design: start only the lines that need an answer with the session's name
   ("api server needs you"), setting "Say the Name When Asking", on.
4. **Words on the glass over a white window** (design). One session's violet name works
   out invisible on a white page. Add a soft dark halo behind every word, setting "Shadow Under Words", on.
5. **The cancel key and agents** (hooks and hub agree). Since tonight it stops the agent and
   the session. Open questions: should it stop the agents at all; "Stopped" comes late when
   the session's own step is long (17.6 s in the lab), so say "Stopping" meanwhile; when
   the woken session only answers, nothing says "Stopped", so the hub says it when the agent
   ends; with several agents, one may run on.
6. **The cancel key in two more places** (hub and voice agree). While "Clear X?" or "End X?"
   is up, it stopped the session's work and left the question armed. Built at 07:15 on the
   orchestrator's word: it now only takes the question back. One commit (b82ac3f) if you
   want it otherwise. While a session asks, it does not stop the turn; leave it so,
   the deny key is there.
7. **The end key's question is only a sound** (design). "It has background work. Press
   again to end it" only plays the "queued" sound, which elsewhere means your
   words wait. Say it always, short, with the session's name. Same for the
   usage limit: say when work can go on ("Back at 4:20 AM").
8. **Done you have not seen** (design). A finished session keeps its full check until you
   select it, then settles to a thin outline. Setting "Settle Done Once Seen", on.
9. **The overlay costs 14.5% of a core while a session works** (overlay). Draw the steady
   motion at about 30 frames a second, the rest at full rate. Look at it side by side first.
10. **The context arc counts against 1M tokens; sessions compact near 400K** (research).
   Make 400K the default, so "full" means "about to compact".
11. **The Mac and Linux branch is 205 commits behind** (research). Decide now whether the
    first version waits for it. If yes, merge main into it before more features land.
12. **A run folder made by another user** (hooks and hub agree). Only without
    `XDG_RUNTIME_DIR`, so on every Mac. The hooks and the VS Code extension now refuse one
    that is not yours or is a link; the hub does not yet. Make the hub refuse it too, before
    the first public version; the Mac branch's `runDir()` needs the same. Hooks' cleaner end:
    keep the run folder in your own state folder instead of `/tmp`.
13. **Private files readable by other users** (hooks). On every normal install the
    mode-events secret sits in `settings.json`, `config.json` and their backups, all
    readable by anyone. With it, another user can set the mode the hub believes, which can
    decide whether your spoken words wait for a second tap. Make every file that gets the
    secret 0600, and the state folder 0700 (`voice.log` holds every spoken line).
14. **Reduce Motion still spins the working arc** (overlay). With Reduce Motion, a still arc
    and a steady needs-you light.
15. **The bubble and the request shrink with twenty sessions** (design). Keep them at full
    size; only the bar and rows shrink. A mend, no setting.
16. **Copied voices wait a second before any sound** (voice). Stream them: the first piece
    comes after 79 ms. The joins must be checked by ear.
17. **A cut "Sent.", "Allowed." or "Denied." is said again** (voice). Talk to two sessions
    quickly with spoken feedback on and you hear "Sent." three times. Don't bring those back
    once cut; a side question's answer still comes back.
18. **A line is said again when you tap on right after it ends** (voice). Count a line as
    heard once its last part has had time to play. Try it by ear.
19. **What a session shows while only its background agent works** (hub). Keep "working" for
    now; later give it a look of its own, and let the clear key follow the same rule as the
    words.
20. **The 100 ms of silence before each line** (voice). Try 50 ms with today's buffer, by ear,
    before changing it.
21. **The next line is made only after this one ends** (voice). Making it during the current
    one would close a gap of up to 640 ms on the processor.
22. **"Stop hook feedback" above your spoken words** (research). One line in the settings
    snippet, `rewakeSummary`, labels them "Your words, by voice". The field is internal to
    Claude Code.
23. **Selected Session: the name sits by another session's light** (design). Draw the row
    level with its own light. Setting "Selected Session Row".
24. **The waiting-words number in alarm red** (design). Put it beside the light, in the blue
    that means you. A color line "Your Waiting Words".
25. **Settings that do nothing are drawn like the rest** (design). Five Character settings do
    nothing while Character is None. Draw them faint, with "With Character on".
26. **The Overlay settings page is 20 entries in one card** (design). Headings, a clearer
    order, "Speech" renamed "Hearing".
27. **Mode tags in alarm colors** (design). Setting "Permission Mode Colors", Calm or Bright.
28. **Keys drawn three ways** (design). One way to draw a key.
29. **The listening light looks like the speaking one** (design). Setting "Listening Light",
    Bars or Meter.
30. **The mixed-language check is slow on the processor for long takes** (voice). Skip it on
    the processor for takes over a minute, as a setting's default.
31. **`sidetone status` and `hub.log` say nothing when there is no overlay** (hooks, hub,
    research all propose it). One line each.
32. **`install.sh` downloads before it asks** (design). Ask first.
33. **`sidetone status` needs `column`** (hooks). Check for it in `install.sh`, or print
    without it.
34. **Plain sentences for two errors** (hooks): a run folder that is not yours, and a
    `settings.json` that cannot be written.
35. **Wording** (design): a few labels, a message, the README's old lines.
36. **Four font sizes** (design). Only with a picture of every view before and after.
37. **Count a turn's tokens from the running tally** (hub). When the hub is next worked on.

Left as they are, by their owners' advice: `display.sh` speaking with the system voice when
the hub is slow, not dead (hooks); `uninstall.sh` rewriting the file's spacing (hooks);
words for an agent in front of the session wait for the agent (hooks, agreed with hub).
For your information: the live hub restarted at 00:27:22; the hooks session found none of
its own commands that could have done it.

## 3. Proposed text, by where it goes

Duplicates are joined. Clashes are marked **Clash**.

### TODO.md

**Step 1, Try what is built**

- Take out the stale "Found on the way, not looked at: ... `shell`" in "Ending shows its
  progress": fixed on 2026-11-30 (400ebf4). (hub and research, the same item.)
- New: "Words for a session with a background agent go to it at once, also after Esc in its
  turn. **Not tried by the author.**" (hub; its other half is the hooks' `stop.sh`.)
- New: "Tap the talk key right after a line ends: is the line said again?" (voice)
- New: "The overlay's 3 ms floor with the display on: about 200 steps a second, and the
  motion looks the same." (overlay)

**Step 2, To decide**: the items of part 2 above. One line for design's fifteen proposals
(design wrote it). New from overlay, not in part 2: refuse a hotkey another Sidetone key
already has; place the bar again when the screen's usable area changes.

**Step 4, Small extras** (if you agree): a waiting prompt said at once; waiting on
background work as a state of its own; the `Interrupt` event for Esc, rewind and a denied
prompt; `rewakeSummary`; stream copied voices.

**Step 5, What the first public version needs**: the hub refuses a stranger's run folder
(before the Mac branch); `install.sh` checks for `column`; mode-events keeps its secret
(0600); a line when there is no overlay; `install.sh` checks the Claude Code version. Take
out "Today `install.sh` fetches only English": it runs `sidetone languages`. The Mac
paragraph: 205 commits behind and 21 ahead.
**Clash**: hooks proposed "the VS Code extension checks the run folder" here; overlay built
it (37d2ba2), so it goes to Done.
**Clash**: research proposed "hook paths with a space" here; the hooks session has fixed it
(F2), so it goes to Done instead.

**Tests**: the push runs its files side by side (about 52 s instead of 115 s);
`test_characters.py` waits for the push, as `test_hub.py` does; a test for each answer of
`sidetone voice add` and `voice mix`.
**Clash**: research also proposed compiling `Overlay.cs` in the suite; overlay built it
(030b792), so it goes to Done.

**Done**: every fix in part 1, under "Rough edges mended", each marked not tried by hand.
Hooks wrote their list: a folder with a space; a private or linked `settings.json`; backups
never overwritten; a stranger's run folder; `display.sh` at 2.0 ms.

**Order that matters**: a Claude Code version check before any new hook event such as
`Interrupt`; "never end in silence" and "waiting on background work" are one change; a
prompt spoken at once needs a new extension, and the old 6 s wait for an older one; the
plugin moves the hooks out of the checkout.

### docs/dev/features.md

Corrections (research, checked against the code): the Italian and Chinese voice lists, the
pool of 7, `label` (`always` or `never`, never by default), `CLEAR_CONFIRM` 75 s, the
extension's five keys, `cancel_stops` true or false, `talk_tap` none, the GPU packages, a
label, `KOKORO_GRADES`, and a few small ones. Design wrote the same `label` correction for
line 677: one change.

New:

- **Speech**: a turn with no line, measured (research); the language guess's shared words
  and script weighting (voice); recordings written down one at a time, the mixed-language
  check one stretch at a time, freeing the model waits for a recording (voice); stereo
  uploads averaged (voice); the fallback voice's `.tts.pid` holds the start time too (hooks).
- **Follow-ups and stopping**: words for a session that shows only an agent's step go to it
  at once (hub); Esc beside a background agent read from the session's record (hub); an
  agent's step is stopped by the stop file but leaves it for the session (hooks).
- **Sessions and overlay feed**: a session Claude Code has a file for is never dropped for
  being quiet (hub); `publish` sends the rows as one step (hub).
- **Overlay**: the 3 ms floor and what the motion costs (overlay); the settings lists as
  their own `Drop` popup (overlay); over a light window the glass turns grey, with numbers
  (design).
- **VS Code**: only the latest `listen()` sends its request (overlay).
- **Install and hooks**: `settings-lib.sh` (backups, writes that keep permissions and links),
  quoted paths with a space, a run folder that is not ours, `display.sh` reading with
  `read -N` (hooks).

### docs/dev/facts.md

- Claude Code 2.1.337 (research): the `Interrupt` event; the `asyncRewake` cap;
  `rewakeSummary`; new session-file fields; auto-compact near 400K.
- Subagents (hooks and hub): `continue: false` ends only the agent; a background agent can
  ask no question and show no plan; what the session's record says after Esc; the
  MessageDisplay payload's size and keys; `read -N` against `read -d ''`.
- Latency (voice): the two tables, speak tag to sound.
- **Clash**: hooks writes "after Esc ... no hook reports the Esc". Research measured that
  the `Interrupt` event does report it, since 2.1.335. Both are true: Sidetone does not
  listen for `Interrupt`. Write "none of Sidetone's hooks reports the Esc". The hub's
  new way of reading the session's record could later give way to `Interrupt`.

### CLAUDE.md

- Deps: the graphics card is used now, by push-to-talk and the voice (research).
- Where the code is: add `characters.py`, `sketch.py`, `clone.py`, `gpu.py`, `language.py`;
  the extension is 0.9.0 (research).
- Testing: the commit takes about 52 s, the push about 115 s (research). A real session
  without the author: the scratch project's `settings.json` needs `"theme": "dark"`, and
  while `~/.claude/voice-off` exists its hooks need a stand-in home (hooks).

### README.md

The `label` lines at 27-28 (design) and the other old lines (research).

## 4. Try by hand after the merge

Most important first. The tests cannot prove these.

1. Speak to a session whose background agent works after the session's turn has ended:
   the session should answer, not the agent.
2. Press the cancel key while a session's agent works: the session should stop too, and
   "Stopped" should come when it has.
3. Press the clear key on a session, then the cancel key while "Clear X?" is up: the
   question should go and the session's work go on (a key that changed tonight).
4. Let one agent ask a permission while another agent of the same session keeps working:
   the session should stay at "needs you" until you answer.
5. Answer a permission prompt by voice just as it appears: its line should not start and
   then be cut by your yes or no.
6. Speak to a session while it runs an agent in front of it: the words should reach the
   session when the agent returns, not the agent.
7. With the display on, run the overlay's fps script: about 200 steps a second, the motion
   unchanged.
8. In the settings window, press Reset twice within 4 seconds, then Remove: each should act
   on the second press, as before.
9. Open two terminals quickly in VS Code: the overlay should know both at once.
10. Talk twice quickly, once in each language: each should be written in its own language.
11. Listen to a short English line that quotes a Chinese word, and a Chinese line full of
    code words: each should keep its own voice.
12. Press Esc in a turn while a background agent works, then speak to the session: the
    words should go at once.

## 5. The merge rehearsal

Section 11 of the research report: at 05:20 the six branches merged onto main with the
report as the only conflict; three full runs failed only two tests, which failed on main too
and are now mended (overlay, b4a47e1).

**Again at 07:19, on the newest commits** (hooks ebf855d, hub 8f78e45, voice 6b3f0d3,
overlay d9952f9, design 3304aa6, research 6d2115f; `night-notes/merge/final.txt`): all six
merged onto main with no conflict once each report was set aside. Two full runs of the
merged code, isolated as the night's rules say: **658 tests, all pass, both times** (123.8
and 122.7 s). A commit pushed to any branch after 07:19 is not in this.
