State: done

# prompts-at-once: report

Branch `work/prompts-at-once`. Two decisions of `TODO.md` step 2: a background agent's prompt
shows "needs you" for as long as it is open, and a prompt is spoken at once unless you are
looking at its terminal, with the session's title before it.

All four steps are built, tested, tried in a lab and pushed; the second look as an adversary is
done and its two fixes are in. Nothing here has been tried by the author yet.

**One mistake of mine, said first.** At 22:42 my first lab session reached the author's live
hub for about a minute: `tmux new-session` does not hand a new session the variables exported
in the calling shell when a tmux server already runs, so its hooks found no `CS_RUN` and used
the real one. A session "alpha" showed in the overlay, one line of it was spoken ("I launched a
background agent ..."), it took the focus (`hub.log`, 22:42:59 "focus on alpha: a prompt was
typed to it") and its request card was up for 9 s (22:43:15). I ended it at once; nothing was
answered or typed there, no words of the author's went to it (no "talk:" line in between). The
focus the author had before is not restored: I did not touch the live hub. The second run had
the variables inside the command and was checked before any prompt (its own `hub.sock`, the
live `hub.log` silent). Proposed line for `CLAUDE.md` in section 4.

## 1. Built

1. `55d7e42` **"Needs you" for as long as Claude Code's file says a permission prompt is open.**
   `claude_sessions.asks` reads it (`waiting`, `permission prompt`). `Hub.reconcile` (once a
   second) notes such a session in `Hub._prompt_open` and shows "needs you"; `Hub._apply` keeps
   it so after every later event (`_prompt_stays`), which is what wiped it before; it ends in
   `reconcile` when the file no longer says so ("working", then the events take over).
   `Permissions.let_go` is what `server.py` calls at `permission_grace` in place of `abandon`:
   an agent's request stays "needs you" through the release (the file says `waiting` only a
   moment after the hook has returned), the session's own goes to "working" as before, unless
   the file says its prompt is still open. For `base.PROMPT_LAG` (2 s) after the hub answered a
   prompt or let one go, the file is not asked: it lags.
   Proof: `tests/test_prompts_at_once.py`, `AnAgentsPromptThatStaysOpen` (the lab's timeline of
   2026-12-07; on the old code the same steps gave "working" at the release, "working" when
   spoken to and "done" at the end of the turn, replayed by hand before the fix) and
   `TheSessionsOwnPrompt` (answered with the key it does not come back; a picker is not a
   prompt; a hub started with a prompt open shows it).
2. `b82ffaa` **VS Code extension 0.10.0.** When its window loses the keyboard it posts
   `{"away": <the active terminal's process>}` to `/terminal` (a new key, so a hub from before
   ignores it), and each `/editor` request carries `"front"`: the process of the terminal you
   are at, 0 when its window has not got the keyboard. Proof: `tests/test_vscode_extension.py`,
   `test_it_says_when_its_window_loses_the_keyboard_and_gets_it_back`,
   `test_each_request_says_which_terminal_you_are_at` (the real extension under node).
3. `9db708d` **Said at once unless you are at its terminal.** `Hub._at` holds, per terminal,
   whether you are at it and when its editor last said so (`Permissions.editor_sees` from each
   `/editor` request, `Permissions.at_terminal` from `front` and `away`). `request_permission`
   says the line the moment it asks when `_said_at_once`: the editor says the keyboard is not at
   that terminal, and said so within `base.EDITOR_SEEN` (31 s; the extension asks again every
   25 s). At the terminal, in a terminal no such editor has, and with an older extension, it
   waits for Claude Code's notice as before. `Request.said` and `Hub._said_asking` keep the
   notice that follows from saying it again. Setting `ask_at_once`: `away` (default), `always`,
   `never`. Proof: `SaidAtOnce` (another program, at its terminal, another terminal,
   losing and regaining the keyboard, two windows in either order, an older extension, a
   terminal no editor has, an editor not heard of for a while, the three choices, a question,
   a plan, an agent's request and its late notice, the voice off) and
   `TheEditorSaysWhereYouAre` (the same over the socket).
4. `649605e` **Say the Name When Asking.** `Hub._say` puts who it is before every line of the
   kind "needs you": "Night review decisions. Permission needed: Run tests"; with nothing more
   to say the line is "Night review decisions needs you". The second question of a dialog has
   no name. Setting `ask_name`, on. `base.name_to_say` is the helper `work/silent-end` wrote
   (7b3cdf6): the same four lines at the same place, so the two merge. Proof:
   `TheNameWhenAsking`.
5. `0d4f051` **Two fixes from my own second look.** Only the notice of what was already said
   is kept quiet, not the next dialog's (`test_a_notice_that_follows_another_is_said_as_before`);
   a title in Chinese gives way to the folder's name before an English line, which the session's
   English voice could not read (`Hub._who`,
   `test_a_title_its_english_voice_cannot_read_gives_way_to_the_name`).

Files outside my brief's list, each a small change the feature needs: `hub/server.py` beyond
"the hold" (`/terminal` takes `away`, `/editor` takes `front`: 10 lines), `CLAUDE.md` (the
extension's version, one word), `tests/test_hub.py` (one line: `HubCase.make` turns `ask_name`
off by default, so the other 288 tests keep their lines). `hub/talk.py` is untouched.

## 2. Pictures and numbers

No look changed, so no pictures. A real run instead: Claude Code 2.1.339, a haiku session in
tmux with a silent hub of its own running this branch, 2026-12-07 22:44 to 22:47. Its logs are
in `~/personal/sidetone-work/pictures/prompts-at-once/` (`lab-run1-watch.log`: the hub's state
and Claude Code's file, read twice a second; `lab-run1-voice.log`; `lab-run1-hub.log`).

- **A background agent's prompt** (`ask_at_once: always`, as no editor has a tmux terminal):
  request 22:44:20.4, said 22:44:20 ("Background file touch task. Permission needed: Create
  made-by-agent.txt file"); the hub let go 22:44:29 and the file said `waiting`, `permission
  prompt` at 22:44:29.5, the light on "needs you" without a break; the notice 22:44:35.5, not
  said again. Before: first said at that notice, 15 s after the request, as "I need your input".
- **The five minutes under "done"**: words sent to the session with the prompt open at
  22:45:01, its reply 22:45:02, its turn ended 22:45:03: "needs you" throughout (before:
  "done"). "Yes" in the terminal at 22:45:31.3: the file said `busy` by 31.7, the light
  "working" at 32.7, "done" at 35.7. So the light follows an answer in the terminal by up to
  about a second (the once-a-second pass); measured 1.4 s.
- **The session's own prompt**, `always`: request seen 22:46:08.3, said 22:46:08; allowed from
  the hub at 22:46:20 (held past 9 s, the notice had confirmed it), and "needs you" did not come
  back. `never` (the old way, set with `sidetone settings ask_at_once never`): request seen
  22:46:35.9, said 22:46:41.
- **So**: a session's own prompt is said 5 to 6 s sooner, a background agent's 15 s sooner.
  Taken the same way both times (the watcher's first sight of the request against the second in
  `voice.log`), once each.

## 3. Choices I made

Also in `~/personal/sidetone-work/questions/prompts-at-once.md`.

1. A terminal the hub cannot see (not VS Code's, tmux inside it, an older extension) waits as
   today. The hub cannot know you are not answering there; "Always" is one choice away.
2. The setting: "Say a Request at Once" with "When I Am Elsewhere", "Always", "Never".
3. No number of seconds for the wait: the six seconds are Claude Code's notice, not the hub's.
   `permission_grace` is the hold, as the brief says. A number would need a timer of the hub's.
4. The words: "<title>. Permission needed: ..." and "<title> needs you". Design's sentence
   ("api server asks to run the tests") not taken: the summaries are not all verbs.
5. A background agent's request is said once; Claude Code's notice 15 s later is not said after.
6. The keyboard in a file of the window whose active terminal is the session's counts as "at
   its terminal": VS Code tells an extension nothing finer.
7. The second question of a dialog has no name before it.
8. A title in Chinese before an English line gives way to the folder's name.

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

**`TODO.md`, step 2, the two items, each marked done-but-untried:**

- [x] A background agent's permission prompt can sit open for minutes while the light says
      "done". **Built 2026-12-07 (`work/prompts-at-once`), not yet tried by the author:** while
      Claude Code's session file says `waiting`, `permission prompt`, the session shows "needs
      you", through every later event; it ends within a second of the answer. Tried in a lab
      (2.1.339): the agent asked, the session was spoken to and answered, its turn ended, and
      the light stayed on "needs you" until "Yes" in the terminal. To try by hand: let a
      background agent ask, wait ten seconds, talk to the session, and watch its light.
- [x] Permission prompts wait 6 seconds before they are spoken. **Built 2026-12-07
      (`work/prompts-at-once`), not yet tried by the author; needs `sidetone vscode install`
      (extension 0.10.0) and a reload of the VS Code windows:** said the moment it asks unless
      you are at its terminal ("Say a Request at Once": When I Am Elsewhere, Always, Never),
      and with the session's title first ("Say the Name When Asking", on). To try by hand: with
      another program in front, have a session ask; then the same with its terminal in front.
      Not checked on the real VS Code: that the window reports losing the keyboard to another
      program on Windows with WSL (the test uses a stand-in for the editor).
- [ ] New, found on the way: a session's newer line replaces its line still waiting in the
      queue, whatever the kind (`SpeechQueue.put`, `hub/tts.py:658`): a "needs you" line that
      waits behind another session's speech is dropped by the session's own next reply and never
      said. One condition would keep it: do not drop a waiting `needs_you` for a line of another
      kind. Not changed: `tts.py` is nobody's tonight.
- [ ] New, open: whether Claude Code can send `PermissionRequest` for a prompt it then answers
      itself within a moment (auto mode's own judge). Such a request was only shown before; now
      it would also be said. Not seen; the author's 87 prompts in 21 days say it is rare at most.
- [ ] New, a possible next step, not built: the same file could end "needs you" for a prompt of
      the session's own the moment it is answered in the terminal (today: when its tool has run,
      or its command is seen starting). Left out: the brief was the agent's prompt.

**`docs/dev/features.md`, after "Permission prompts (`Request` in `hub/base.py`)":**

- A prompt that stays open (2026-12-07, `claude_sessions.asks`, `Hub._prompt_open`,
  `Hub._prompt_stays`, `Permissions.let_go`): for an agent in the background Claude Code shows
  its prompt only once the hub's hook has returned, so the hub lets go at `permission_grace`
  and from then on held nothing that said a prompt was open. Each later event of the session
  wiped "needs you": the night review's lab had one open for almost five minutes under "done".
  Claude Code's session file says `waiting`, `permission prompt` all that time. `reconcile`
  reads it once a second and notes the session in `_prompt_open`; `_apply` ends by putting
  "needs you" back for a noted session (`resting` when the session was not in a turn of its
  own, so words for it still go at once); when the file no longer says so the session is
  "working" and the events take over. The hub's own knowledge comes first for
  `base.PROMPT_LAG` (2 s): after it answered a prompt the file may still read `waiting`, and
  after it let an agent's request go the file reads `busy` until the prompt is on screen, so
  for those two seconds the file is not asked (no moment of "working" at the release, no
  "needs you" coming back after the allow key). Only `permission prompt` counts: `dialog open`
  is a picker or the question before exiting. The light follows an answer in the terminal by up
  to a second (measured 1.4 s in the lab). The author agreed it by voice on 2026-12-07.
- Said at once (2026-12-07, `ask_at_once`, `Permissions._said_at_once`, `Hub._at`,
  `editor_sees`, `at_terminal`): what a session asks waited for Claude Code's notice, about
  6 s, so as not to nag someone answering in the terminal; of the 87 prompts and questions in
  the author's `hub.log` 47 were answered by key, 20 by voice and 17 in the terminal (research,
  the night review). Now the hub says it the moment it asks when it knows you are not at that
  terminal. It knows from the VS Code extension (0.10.0): `{"away": pid}` to `/terminal` when
  its window loses the keyboard, the old `{"front": pid}` when it gets it or you change
  terminal, and `"front"` in every `/editor` request (0: not here), so a hub that has just
  started knows within seconds and a lost report is put right within 25 s. A terminal counts
  as known for `base.EDITOR_SEEN` (31 s) after its editor last named it: a terminal's number is
  handed out again, and one no editor names is not judged. Not known means it waits as before:
  an older extension (it never says it lost the keyboard), a terminal program of its own, tmux.
  "Say a Request at Once" (`ask_at_once`): "When I Am Elsewhere" (`away`), "Always", "Never"
  (the old way). The six seconds are Claude Code's own; the hub has no number for them. What
  was said is not said again at the notice (`Request.said`; `Hub._said_asking` for a prompt the
  hub holds no request for: a question the keys cannot answer, an agent's request it let go).
  Limit: VS Code tells an extension which window has the keyboard and which terminal is active
  there, not whether the keyboard is in that terminal or in a file beside it. Measured in the
  lab (2.1.339): a session's own prompt said 5 to 6 s sooner, a background agent's 15 s sooner.
- Say the Name When Asking (2026-12-07, `ask_name`, on; `Hub._say`, `Hub._who`,
  `base.name_to_say`): with `label` at "never" nothing said which session asks, and "sidetone
  6" is not recognizable by ear (the author). A line of the kind "needs you" starts with the
  session's title, its name while it has none: "Night review decisions. Permission needed: Run
  tests"; with nothing more to say it is "Night review decisions needs you" in place of "I need
  your input". The folder's name is then not said as well (`label: always`), the question after
  one you answered has no name, and a title in Chinese gives way to the name (the English
  voice cannot read it). Design proposed a sentence ("api server asks to run the tests"); not
  taken, as the summaries are not all verbs.

**`docs/dev/facts.md`, under "Subagents' permission prompts":**

- Measured again 2026-12-07 on Claude Code 2.1.339: request at 0 s with the file `busy`; let
  go at 9 s and `waiting`, `permission prompt` within half a second; the notice at 15 s; "Yes"
  in the terminal and `busy` within 0.4 s. A session's own prompt reads `waiting`, `permission
  prompt` in the same half second as its request, and its notice comes 5 to 6 s after.

**`CLAUDE.md`, Testing, the tmux recipe, one sentence more:** "Give the variables inside the
command (`tmux new-session -d ... "env CS_RUN=... SIDETONE_TTS=null ... claude ..."`): a tmux
server that already runs does not pass on what the calling shell exports, and the session's
hooks then reach the real hub. Before the first prompt, check the hub's socket is in your
`CS_RUN`." (My mistake above.)

**`README.md`, "How it works", the `PermissionRequest` line (not changed by me: not my file):**
"... until you answer it in either place. The voice says a prompt the moment it comes up when
you are somewhere else, and at its terminal only once it has waited about six seconds, so it
stays quiet when you are answering there anyway (Say a Request at Once; it knows where you are
from the VS Code extension)."

## 5. Not checked, and notes for other sessions

What the second look went through, and what it found:

- **Clear key**: a session with such a prompt open is "needs you", so `/clear` is refused as
  for any busy session (`Talk._cannot_clear`); its Enter would have answered the prompt.
- **End key**: as before (Escape closes the prompt, `/exit` ends the session); nothing new.
- **Cancel key**: does nothing for a session that is "needs you" with no request held; left to
  `work/cancel-key`, note in its inbox.
- **Mute**: the line said at once is of the kind "needs you" like the one it replaces, so
  `muted_asks` decides as before. **Voice off**: shown at once at the light, not said (tested).
- **Talk keys**: while you speak the line waits in the queue like every line.
- **Several sessions**: two editor windows in either order (tested). Found: a waiting "needs
  you" line is dropped by the same session's next line (proposed for `TODO.md` above).
- **A hub restart**: a prompt open at the start shows "needs you" (tested). Where you are is
  known again with the extension's next request, about 5 s; until then it waits as before.
- **Reduce Motion**: no look or motion changed.
- Found and fixed: the two of commit `0d4f051`.

- **The real VS Code.** The extension is tested under node with a stand-in editor. Not checked:
  that `onDidChangeWindowState` fires with `focused: false` when another Windows program takes
  the keyboard from a WSL window, and how late for a window that is hidden. Until the author
  installs 0.10.0 the hub waits as before (it is "an older extension").
- **Sessions in tmux inside a VS Code terminal** (the five work sessions tonight): tmux's
  terminal is not one the editor names, so they wait as before.
- **`input needed`** (a question) and the plan dialog's status in the file: not read. A
  question the keys cannot answer has no request held, so a step of a background agent can
  still wipe its "needs you"; the same fix would cover it once the file's words are measured.
- **Two prompts of one session at once** (its own and an agent's): after the hub answers one,
  the other shows "needs you" again only after `PROMPT_LAG` (2 s of "working" between).
- **A foreground agent's prompt answered in the terminal** with a tool that then runs longer
  than 9 s shows "needs you" 2 s longer than before (until the file is asked again).
- Notes left in `inbox/cancel-key.md` (a session can be "needs you" with no request held, the
  cancel key does nothing there; `_resolve` has a new parameter), `inbox/silent-end.md` (the
  same helper; a Chinese title in an English sentence; "is done" said while an agent's prompt
  keeps the light on "needs you"), `inbox/done-seen.md` (the state at `Stop` with such a prompt
  open).
- The push hook waited 10 to 25 minutes each time behind the other sessions' test runs.
