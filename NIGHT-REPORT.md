# Night report: design (UI and UX), 2026-12-13

Session `swarm/design`. It changes no code: a critique of today's overlay and settings window,
and proposals for the author to choose from in the morning. Pictures are outside git, in
`~/personal/sidetone-swarm/pictures/design/`:

- `run1/`: every view of today's overlay, 210 pictures (`tests/overlay_check.py`, drawn opaque;
  the check proved the pictures hold only the overlay under test).
- `glass-white/`, `glass-dark/`: the real see-through glass over a plain white page with lines
  of text, and over a dark one (`--glass --behind=white|dark --only=glass`).
- `mocks/`: the proposals drawn on top of real pictures or with the overlay's own numbers
  (scripts in `swarm-notes/`). `sheets/`: pictures side by side, as looked at tonight.

The first five proposals as one page of pictures, before and after, with their numbers:
https://claude.ai/artifact/EjXFQa1H9xk3DsWKPT4Muc (private to the author; source and pictures
in `~/personal/sidetone-swarm/pictures/design/page/`).

Contrast is the WCAG ratio: 4.5 to 1 is the floor for text this small, 3 to 1 for shapes.

Status: list done 00:58 (items 1 to 5 of the brief), claims rechecked against the code.
01:40: the orchestrator's check of `swarm/overlay` done (section "Check of swarm/overlay"
below; sent to `inbox/overlay.md`).
02:45: the orchestrator's second check (7f3a5c5, 9090fa2, aa279ed) done: all three right; one
small gap found beside aa279ed (D11). Section "Second check of swarm/overlay"; sent to
`inbox/overlay.md`.
06:40: the morning job done: Seen Done (`swarm/overlay` c55db82) pictured against main and at
1, 5 and 20 sessions; the wording of Seen Done and Roll Call checked. Voice Instruction at Start
had not landed on `swarm/hooks` (looked at 06:35). Section "Morning check"; sent to
`inbox/overlay.md` and `inbox/hub.md`. No `--glass` pictures (the display is asleep).

## The point, in four lines

1. Since Dec 7 the overlay got clearly better: the agreed mends are in and look right in the
   pictures (Selected Session's row level with its light, the bubble full size at twenty, the
   number inside the light, the headings, one way to draw a key).
2. One new look disappears over a light window: a "seen" done is drawn in thin green, the only
   sign on the bar not drawn in white, and measures 1.6 to 1 over a white page (D1).
3. Words over a white window are still the biggest open problem, and no Glass Effect value can
   mend it: the glass's own color is too light. A glass that darkens itself when the window
   beside it is light would, without touching the words (D2, mock drawn).
4. In settings, Talking is now the largest page without headings (16 settings), and the
   "With Character on." note is as faint as what it explains (D4, D5).

## 1. Found

Ranked by how much it would hurt a user. None is fixed: this session changes no code.
"D" numbers are tonight's; "Dec 7 F" numbers are the night of Dec 7's (`night/design`).

### D1. A seen done vanishes over a light window

- Where: `overlay/Overlay.cs:517-522` (`Orb`, case `done` with `Seen`): ring in Done's green at
  50 %, 1.2 px; check in green at 75 %, 1.5 px. Built 2026-12-07 evening ("Settle Done Once
  Seen", on by default); the author agreed a thin outline, the color was the build's choice.
  Not yet seen by the author.
- What goes wrong: every other light draws its sign in white (check, "!", cross, dots), which
  stays readable on any glass; the seen check is the only sign in a color, so it sinks with the
  glass. Measured on the real glass (`glass-white/glass-blur-done-seen.png`, bar beside it
  `#777A82`): check **1.57 to 1**, ring 1.34. An idle ring beside it is 2.04, so a seen done is
  the faintest thing on the bar, fainter than "nothing going on". Over a dark window: check
  3.43, ring 2.31 (a shape under 3 to 1). Opaque: check 4.10, ring 2.62.
- With twenty sessions the bar is drawn at about 63 %: the ring becomes 0.76 px and the check
  0.95 px wide (worked out from the code, not in a picture: `many-20` has no seen done).
- Seen: `sheets/seen.png` (the real pictures, 2x), `mocks/seen-x3.png` (drawn).
- Reproduce: Glass Effect 50 % (default), a browser or a light theme behind the bar, a session
  that finished and that you then selected.

### D2. Words over a white window (Dec 7 F1, still open), and why no slider value mends it

- Where: `Ui.GlassFill` (`overlay/Overlay.cs:291`). The blur's tint is `#3A4150` at the top,
  55 % opaque at Glass Effect 50 (`0x8C`), 92 % at Glass Effect 0 (`0xEB`).
- Measured tonight on the real glass over a white page with text
  (`glass-white/glass-blur-open.png`, top row to bottom row): white titles 4.4 to 6.3, second
  lines (Dim) 3.4 to 4.6, faint labels and times 2.5 to 3.1; names: web-app's violet **1.5** to
  2.2, notes' pink 2.0 to 2.9, sidetone's blue 2.1 to 3.0, api-server's orange 2.2 to 3.2.
  Over a dark page every one of them passes (white 11.8 to 14.6, violet 4.0 to 5.0).
- New tonight, worked out from `GlassFill`'s numbers for a plain white page: the violet name is
  1.00 at 50 %, 1.47 at 30 %, 2.00 at 15 % and still **2.77 at 0 %**. Even at 0 the tint lets
  8 % of the white through and its own color is a mid slate, lighter than the opaque glass
  (`#2B303A`). So the slider cannot mend it, and neither can a darker Glass color chosen by hand
  without losing the look over dark windows.
- The halo (Shadow Under Words) was taken out on 2026-12-07 ("the blur effect is pretty
  annoying"). `TODO.md` step 2 keeps it open: "lighten a session's name color when the page
  behind is bright, or leave dark violet out of the palette". The palette's 20 colors all sit
  at about 4.0 to 1 on the opaque panel (lowest `#8C9802`, `#AA85A7`, `#A98C68`, `#ED44EC`,
  `#FE4B93`, 4.05 to 4.07), so lightening one color moves little: over the white page every
  one of them is 1.4 to 3.
- Who it hurts: anyone with a light theme or a browser behind the overlay, which sits at the
  screen's edge where a browser often is.

### D3. Two meanings share one sign: a blue ring with three dots

- Where: `Overlay.cs:529-535` (state `background`, "waiting on background work", built
  2026-12-07 evening, not yet seen by the author) and `:959-965` with `:5795` (the talk sign
  `dots` for `transcribing`, `ready` and `aside`, since November).
- What goes wrong: "waiting on background work" is the work blue `#4FC3F7` ring with three
  white dots, still. "Working out what you said", "your words wait for a second tap" (Confirm
  Before Sending) and "answering on the side" are the microphone blue `#006896` ring with three
  hopping dots. The two blues are 34 apart by `state.color_distance` (the project keeps 40
  between two sessions' colors). At a glance both read "something is being worked out".
- How often: the talk dots last a second or two after you spoke, up to 20 s with Confirm
  Before Sending (off by default, `base.CONFIRM_WINDOW`); the background light lasts as long as
  the work runs, often minutes. So the two meet when you talk to one session while another
  waits on its background work.
- Seen: `sheets/dots.png` (real pictures, 4x), `mocks/background-x3.png`.

### D4. "With Character on." is as faint as what it explains

- Where: the faint rule (`hub/settings.py:82`, `:1327-1329`; drawn faint by the window).
  Measured in `run1/settings-overlay-character.png`: a faint setting's name 3.9 to 1, its
  description 2.7, and the note "With Character on." **2.7**, where an ordinary description is
  6.8. The note is the one line that says why the rest is faint and what to do.
- Seen: `mocks/faint-note.png` (left today, right the note at full strength).

### D5. Settings that do nothing still look like any other (Dec 7 F7, partly mended)

- Only the five Character settings got the faint rule. Still drawn as if they mattered:
  Selected Session Row and History in Selected Session (while Details is not Selected
  Session, the default being Bar Only), When Usage Resets (Plan Usage off), Color Strength
  (Terminal Color Off), Mixed Languages on the Processor (Mixed Languages off).
- Selected Session Row is new since Dec 7 and sits third on the Overlay page, right under
  Details, where a newcomer with Bar Only meets it first.
- The rule takes one value (`needs: [key, value, note]`); "not Selected Session" is two values
  (Bar Only, All Sessions), so it needs a list there. Small.

### D6. Talking is 16 settings in one card; Hearing 12

- The Overlay page got headings (agreed 2026-12-07); Keys has them. Talking (16) and Hearing (12)
  are now the two largest cards without any. Talking mixes four subjects: sending (Talking to a
  Busy Session, Confirm Before Sending, Side Questions, Your Words in the Terminal, Release
  Delay), stopping and clearing (two cancel-key switches, Clear the Chat by Voice, Show
  Clearing Progress, After Approving a Plan), writing your words down (Mixed Languages, its
  processor limit, Mark Unsure Words, Transcribe On) and recordings (Keep My Recordings,
  Recordings Folder).

### D7. Two neighbours about the name, two controls, two names

- Hearing, 4th and 5th: "Say the Session Name" (Always / Never, "its name ... from its
  folder") and right under it "Say the Name When Asking" (a switch, "starts with its title").
  Side by side they read as one subject drawn two ways, and they say two different names for
  one session. Dec 7 F7 noted the choice-not-switch; the open `TODO.md` item asks whether the
  title should be said everywhere ("sidetone 6" is not recognizable by ear, the author).

### D8. The longest description is three times the median

- "Say a Request at Once": 61 words (median of the 90 settings: 18), including the version of
  the VS Code extension it needs. Beside a three-way choice it runs to six lines and past the
  bottom of the window's first screen (`run1/settings-hearing.png`). Next longest: Ending With
  Background Work 45, Companions for Subagents 43, Mixed Languages on the Processor 36.

### D9. Smaller

- Red ring, white sign: Failed (cross), Stopping (square, `run1/stopping.png`) and "Didn't
  catch that" (struck microphone, `run1/talk-failed.png`). The last two are short and follow
  something you did, so a glance meets them rarely; no proposal.
- The Minus key's cap (end key, `run1/end-ask.png`) holds a 3 px dash: the faintest of the
  caps; "Ctrl Alt -" reads at a glance as two keys and an empty one. `sheets/caps.png`.
- Still as on Dec 7 and open in `TODO.md`: eleven font sizes (counted again tonight: 8, 10.5,
  11, 11.5, 12, 12.5, 13, 14, 15, 16, 19); "It gets this right after its current reply"
  (`run1/talk-queued.png`); the corner badge with the dismayed face over a failed light's
  cross (`run1/waiting.png`; noted in `TODO.md` as "not asked").
- The settings pictures that open Clone a Voice and two pack views came out maximized
  (2560 by 1440), as on Dec 7: the test tool, not the overlay.

## The glance, at 1, 5 and 20 sessions

What a glance must tell in a second: does anyone need me, who, who is speaking.

- **One.** All three at once, as on Dec 7.
- **Five.** Needs you: at once (amber, "!", the only fast motion; the details come out with
  every name). Who speaks: the bubble at its own light, centred on it to the pixel
  (`speaking-closed`: bubble 33 to 106, centre 69.5; light centre 69.5). Rows level with their
  lights within 1 px (`open`, `permission`). New and good: which done is new (a seen done
  settles), and the number of your waiting words inside the light. Weak: a seen done over a
  light window (D1); "waiting on background work" beside the talk dots (D3).
- **Twenty.** Lights 17 px; the bubble and the request now keep full size (letters 13 px from
  top to baseline in `many-20-speaking`, 8 px on Dec 7), and the bubble is centred on its
  light (43.5 and 43.5). Rows keep their small letters (about 8 px, as measured on Dec 7), level with their lights within 3 px; agreed.
- **Over a white window**, any count: the white signs on the lights stay readable (white 4.3 on
  the bar's glass); names and faint labels do not (D2); a seen done is gone (D1).

## Since Dec 7 (32 commits to the overlay and settings)

- Better, seen in pictures: Selected Session's row level with its own light (the name 6.5 px
  above the light's centre; 108 px away on Dec 7); bubble and request full size at twenty;
  the waiting number inside the working light; Reduce Motion's still circle and steady
  needs-you; headings on the Overlay page, Hearing and Talking side by side, Character
  settings faint while off; caps everywhere with the bracket round "Y allow N deny"; the
  ending, clearing and stopping notices; title case now consistent in every name and choice
  (checked by script; "With" and "Without" capitalized as four-letter words throughout).
- Worse or new: the seen done's green (D1); the background-work sign (D3); the faint note
  (D4); Selected Session Row is one more setting that does nothing in the default view (D5).
- Still open: words over a white window (D2); the four font sizes; the wording items.
- Taken out: Shadow Under Words.

## Check of swarm/overlay's visible changes (asked by the orchestrator, 01:24)

Commits f87fbad (a hotkey another key has is refused, with a message), 36bee69 and d5e5b22
(Selected Session: the row level with its light at every size; even room round the card).
Pictures in `~/personal/sidetone-swarm/pictures/design/check1/`: the branch from a detached
worktree (`design-check`), main from another (`design-main`, with only the branch's
`tests/overlay_check.py`, so the views match). All 211 pictures of each were diffed pixel by
pixel; besides the Selected Session views, every difference is motion (arcs, waves, figures).
Sent to `inbox/overlay.md`.

- **36bee69, right.** The `notes` name against its light's centre in `focus-low`: main 27 px
  above at 75 % and 38 px below at 150 %; branch within 1 px at 75, 100 and 150 %.
- **d5e5b22, right where it aims.** Room above / below the card: `focus-only` (bottom bar, the
  default view there) 6 / 13 on main, 9 / 9 on the branch, the same to the pixel as the top
  bar's `focus-top`; beside a key's notice 3 px under the card on main, 9 on the branch;
  with a figure on the edge 7 / 13 on main, 10 / 9 on the branch.
- **D10. A neighbouring view got tighter: a figure inside the row** (Character Place = Inside,
  Selected Session; all three characters alike): 7 / 5 on main, **10 / 3** on the branch, the
  card 3 px from the panel's edge. Probably older: the row is 9 px taller with the figure
  inside but the details keep the same height, so the room under the card was already 8 px
  short on main. Off by default.
- **f87fbad, reads well.** "Ctrl+Alt+Space is already the key for Talk. Change that one first,
  or choose another.", under Mute, whose caps keep Ctrl Alt M (`check1/keys/`). Light red
  `#E8A0A0` on the card: 6.0 to 1, against 5.0 for an ordinary description, so it stands out
  and reads. A combination typed in another order is answered in the other key's own spelling.
  Small: a hotkey with no line in the window (`jump`, config only) would be named by its raw
  key ("the key for jump").
- Not pictured: Selected Session with the bar shrunk for many sessions (the same zoom factor
  in the code). Both full runs at about 01:25 could not lay their proof cover over the overlay
  (the screen likely locked); the window pictures themselves came out whole.

## Second check of swarm/overlay (asked by the orchestrator, 02:25)

Commits 7f3a5c5 (the bar placed again when the work area or the display changes), 9090fa2
(Character inside the row: the details at full height at once), aa279ed (the refused hotkey
names Go to the Terminal). Pictures in `~/personal/sidetone-swarm/pictures/design/check2/`:
`branch/` at aa279ed, `main/` at 85899a1 with the branch's `tests/overlay_check.py` and
`overlay_capture.ps1`. Sent to `inbox/overlay.md`.

- **9090fa2, right, all three figures.** Main: "250 px tall, 258 when drawn again: !! THE DETAILS
  WERE CUT SHORT"; branch: 257 and 257. Room round the card with the figure inside: main 7 above
  and 5 below, branch **10 / 9**, as with the figure on the edge (10-11 / 9-10). This closes
  D10 of the first check. Every other Character picture differs from main only by motion or by
  d5e5b22's 3 px move of the card (checked at 01:40).
- **7f3a5c5, right.** `--only=placed-again`: main "!! THE BAR STAYED WHERE IT WAS PUSHED" for both
  pieces of news, branch "placed again". Nothing to picture. The voice session read the code for
  dragging and loops (none). Not checked live: a wallpaper slideshow sends the same news, so the
  bar is drawn and placed again at each new wallpaper; it should not show.
- **aa279ed, reads well and fits.** The sentence for Go to the Terminal (109 letters) and the
  longest the hub can make (116, "... the key for Previous Session (Island). ...", worked out over
  all 23 hotkeys) each take two lines under the key, nothing cut
  (`check2/keys/settings-key-refused-jump.png`, `-longest.png`). It settles the first check's
  "the key for jump".
- **D11. Reset on the Keys page refused with no word in the window** (found, not fixed;
  `hub/settings.py` `reset()`, `hub/permissions.py:433`). `reset()` takes the sentence from
  `_taken_by` itself and never sets `hub._key_refused`, which is what the window draws in red;
  `set_setting` only logs it. So the Reset seems to do nothing. Proved with the tests' own hub:
  `swarm-notes/reset_probe.py` (jump at Ctrl+Alt+R in config.json, Say It Again changed, Reset
  Keys: the hub returns the sentence, the window is told nothing). Only `jump`, which is in
  config.json alone, can cause it: rare. And its words do not fit there: "Change that one first"
  cannot be done in the window for Go to the Terminal, and after a Reset "or choose another" has
  nothing to answer. Proposed to the overlay session: "Not reset: Ctrl+Alt+R, Say It Again's own
  key, is Go to the Terminal's in config.json (jump)." under Say It Again's line.

## Morning check: Seen Done and the new settings lines (asked by the orchestrator, 06:23)

Pictures in `~/personal/sidetone-swarm/pictures/design/check3/`, all opaque (the overlay's own
windows; no glass picture, the display is asleep): `main/` at 85899a1 and `branch/` at c55db82
(`overlay_check.py --only=done-seen`), `probe/` for one and twenty sessions
(`swarm-notes/seen_shot.py`), `settings/` for the window (`swarm-notes/settings_lines_shot.py`),
side by side in `sheet-1-5.png` and `sheet-20.png`.

- **Seen Done at its default (Thin Green) is today's look, to the pixel.** Of main's five
  done-seen views against the branch's, the two seen lights are identical in every one; the
  pixels that differ are all in the moving lights beside them (the working arc, the new done's
  check, the needs-you pulse; bounding boxes from y 103 in the bar, x 101 in the island).
- **Firmer reads at every size.** The white check stands out on the ring at 1, 5 and 20 sessions
  (at twenty the bar is drawn at 63 %, lights 17 px). Worked out as last night (ink over the
  background read from the pictures): check **9.8 to 1** on the opaque bar (thin 4.1), 8.0 over
  a dark window (3.4), **3.4 over a white one (1.6)**; ring 4.5 / 3.7 / 1.6 (thin 2.6 / 2.3 /
  1.3). The strongest drawn pixel of the check at twenty: 9.2 to 1 (thin 3.8).
- **A new done stays the brightest done, clearly on the opaque bar and over a dark window,
  barely over a white one.** Mean gray inside the light: new done 82, Firmer seen 65, thin seen
  55, a working light 66 (five sessions; 87 / 65 / 56 at twenty). The new done keeps its fill,
  full size and a 2.3 px check. But over a white window its fill is 1.17 to 1 and its check 3.5,
  against Firmer's 3.4: the two then differ only by stroke (2.3 px against 1.7) and size (100 %
  against 85 %). Today's thin seen does not have this problem only because it is not there at
  all (1.6). To look at live once the screen is awake; if the two look alike, Firmer's check at
  65 % would keep it near 3 to 1 over white and further from the new one (a number, no picture).
- **The Seen Done line reads well**, two lines, nothing cut, faint with "With Settle Done Once
  Seen on." while the switch is off (`settings/settings-marks*.png`). Title case right; 25 words,
  one sentence. One mismatch beside it: **Settle Done Once Seen still ends "Then its check settles
  to a thin outline."**, which is no longer true with Firmer. Proposed: "Then its check settles to
  an outline." (`hub/settings.py:276`, `swarm/overlay`). Sent to `inbox/overlay.md`.
- **Roll Call reads well** (`swarm/hub` 0c5568b, Keys, last under Speaking, "No key"; one
  line, 13 words, `settings/settings-keys.png`). One small wording: "Says where every session
  stands in one line" can be read as the sessions standing in a line. Proposed: "Says in one line
  where every session stands, those that need you first." The name is the only noun among the
  key names (Talk, Mute, Say It Again); kept, since the description says what it does at once.
  The spoken words (`base.roll_call`) read right for one, several and none ("api needs you.",
  "Two need you: api, docs.", "No sessions are open."). Sent to `inbox/hub.md`.
- **Voice Instruction at Start**: not on `swarm/hooks` at 06:35 (its last commit 07a81fa, no
  settings line in its worktree). Not checked.

## 2. Built

Nothing: this session changes no code (brief).

## 3. Measured

All with `python3` and PIL on the pictures named; scripts in `swarm-notes/`.

- Contrast on glass and opaque, every ink: `python3 swarm-notes/contrast.py`
  (output kept in `swarm-notes/contrast.txt`). Backgrounds read left of each name, inside the
  panel; the bar's beside its first light.
- Contrast per Glass Effect value over a plain white page, from `GlassFill`'s numbers
  (top of the panel, tint `#3A4150`):

  | Glass Effect | glass over white | white | Dim | Faint | violet | pink | seen check |
  |---|---|---|---|---|---|---|---|
  | 50 % (default) | `#93979F` | 2.93 | 2.41 | 1.90 | 1.00 | 1.35 | 1.16 |
  | 30 % | `#757A85` | 4.30 | 3.32 | 2.44 | 1.47 | 1.99 | 1.57 |
  | 15 % | `#5F6571` | 5.86 | 4.34 | 3.01 | 2.00 | 2.71 | 2.01 |
  | 0 % | `#49505E` | 8.10 | 5.74 | 3.73 | 2.77 | 3.75 | 2.59 |

- The darkened-glass mock (D2's proposal, `mocks/darken-open.png`), read the same way: white
  10.6 to 11.4, Dim 7.3 to 7.7, Faint 4.4 to 4.7, violet 3.6 to 3.9, pink 4.9 to 5.3.
- Rows against lights: `python3 swarm-notes/rows.py FILE x0 x1` (Dec 7's script) on the
  lights' column and the names' column; numbers above.
- Settings: names, kinds, choices and descriptions of all 90 settings dumped to
  `swarm-notes/settings-dump.txt`; words per description counted from `settings.SECTIONS`.
- Font sizes: every `FontSize` in `Overlay.cs`, counted by `grep`.

## 4. Proposed

Ranked by how much each helps. Each is a setting whose default keeps today's look, as the
project's rule asks. **Marked ★: the three I would build first.**

1. ★ **Glass Over Light Windows** (D2). About once a second the overlay reads a thin strip of
   the screen a few pixels outside its own window (left of the details or the bar, below the
   island): that is almost always the window behind it, and reading beside it, not under it,
   needs no capture of the overlay itself (hiding it from capture would also hide it from the
   author's screen recordings and shares). A window edge that falls right there can fool it
   for a moment; the margin below keeps that from flickering. When that strip is light, the glass blends toward its own opaque color (as if a
   dark layer of 80 % lay under the words), over 0.3 s (at once with Reduce Motion), with a
   margin so it does not flicker at the threshold. Over a dark window nothing changes.
   Measured in the mock over a white page: white 10.6, Dim 7.3, Faint 4.4, violet 3.6 (1.5
   today). Picture: `mocks/panel-glass-white-glass-blur-open.png` (today),
   `mocks/panel-mocks-darken-open.png` (proposed), `mocks/panel-glass-dark-glass-blur-open.png`
   (over dark, unchanged); the same three for a request (`...-permission.png`); side by side
   in `sheets/darken.png`. Setting: "Glass Over Light Windows", As Set (today, default) or
   Darker. Who it helps: everyone with a light window behind the overlay; it keeps the words
   sharp (no effect on the text, the cause of the halo's blur). Size: medium-small (a timer, a
   copy of a 1 px strip of the screen, the brightness, a floor on `GlassFill`'s tint), about
   60 lines of C#; to be checked live over a browser, since a picture cannot show the change
   as a window moves behind it. My recommendation is to make Darker the default once seen.
2. ★ **A seen done that stays readable** (D1). The ring in Done's green at 80 % and 1.5 px, the
   check in white at 80 % and 1.7 px, still smaller than a new done's (85 %) and with no fill.
   Over white: check 3.38 (1.57 today), ring 1.61; over dark: check 8.0, ring 3.7. A new done
   stays the brightest thing in its place. Picture: `mocks/seen-x3.png` (columns: new done,
   today's seen, white check only, firmer, idle; rows: over white, over dark, opaque). Setting:
   "Seen Done", Thin Green (today) or Firmer; or no setting, as a mend before the author first
   sees it. Size: tiny (two pens in `Orb`).
3. ★ **Headings on Talking and Hearing** (D6). Talking: Sending (Talking to a Busy Session,
   Confirm Before Sending, Side Questions, Your Words in the Terminal, Release Delay); Stopping
   and Clearing (Cancel Key Interrupts Claude, Cancel Key Refuses Requests, After Approving a
   Plan, Clear the Chat by Voice, Show Clearing Progress); Writing Down Your Words (Mixed
   Languages, Mixed Languages on the Processor, Mark Unsure Words, Transcribe On); Recordings
   (Keep My Recordings, Recordings Folder). Hearing: The Voice (Volume, Speed, Other Sound While
   Speaking, Mute, Voice Made On); What Is Said (Language of the Summary, Say the Session Name,
   Say the Name When Asking, Turn Ends Without a Line); Requests and Limits (Say a Request at
   Once, Muted Sessions Still Ask, Say the Usage Limit Once). No setting: the look of the Overlay
   page's headings, agreed on 2026-12-07. Size: small (`heading()` lines and an order in
   `settings.SECTIONS`; the test that checks the sections).
4. **The faint rule for every setting that does nothing, with a readable note** (D4, D5).
   The note at the strength of an ordinary description (6.8 to 1; 2.7 today), the rest stays
   faint. And five more lines get the rule: "In Selected Session." for Selected Session Row and
   History in Selected Session, "With Plan Usage on." for When Usage Resets, "With Terminal
   Color on." for Color Strength, "With Mixed Languages on." for its processor limit. Picture:
   `mocks/faint-note.png`. No setting: it extends what was agreed on 2026-12-07. Size: small
   (`needs` takes a list of values; five lines; one color in the window).
5. **A sign of its own for waiting on background work** (D3). The check of done, white, on the
   work blue: "its turn is over (you can talk to it), work runs on". Picture:
   `mocks/background-x3.png` (today's dots, the talk dots, the blue check, a check with a blue
   dot at its corner, rejected because the corners already carry the waiting badge and the
   mute mark). Setting: "Background Work Sign", Three Dots (today) or Blue Check. Size: tiny.
6. **One setting for saying the name** (D7). "Say the Session Name": Before Every Line / When It
   Asks (default, today's pair: `label` never and `ask_name` on) / Never; the name said is the
   title in all three (the open `TODO.md` question). Replaces two settings with one. Size: small
   (a choice in the window mapped onto the two config keys `label` and `ask_name`; the title
   before every line is one line in `Hub._label_for`, which says the folder name today).
7. **Shorter descriptions** (D8). For example "Say a Request at Once": "A permission, a
   question or a plan is said as it comes up. At its own terminal it waits about six seconds
   first, since you may be answering already." (27 words; the extension's version goes to the
   README). Joins the open wording item in `TODO.md`. Size: tiny.
8. **The Minus cap** (D9): the word "Minus" in the cap, or the dash drawn as wide as a letter.
   Size: tiny. Low.

Not proposed: a search box for the settings window. With headings on every large page (3) and
faint settings (4), 90 settings in 7 sections are findable; search would be the first thing
to add if the count passes about 120.

## 5. For the author to decide

1. Glass Over Light Windows: build it (as a setting, As Set by default), and if you like it
   live, make Darker the default? Recommended: yes to both. It is the one way found that keeps
   the words sharp and the glass as it is over your dark editor; the halo blurred the words,
   and no slider value or palette change gets the names readable over a white page (D2).
2. The seen done: mend it without a setting, before you first meet it? Recommended: yes; the
   thin green was the build's choice, not yours, and over a light window it is the faintest
   thing on the bar.
3. The background-work sign: the blue check, or keep the dots? Recommended: the blue check;
   low urgency, since you have not met either yet.
4. Say the Session Name as one three-way choice, with the title: recommended, and it settles the
   open `TODO.md` question about which name is said.

## 6. Proposed text for TODO.md / features.md

For `TODO.md`, step 2 (To decide), one item:

```
- [ ] The design review of 2026-12-13 (`NIGHT-REPORT.md` of `swarm/design`, pictures in
      `~/personal/sidetone-swarm/pictures/design/`): eight proposals. Most important: a glass
      that darkens itself over a light window ("Glass Over Light Windows", mock measured: the
      violet name 3.6 to 1 where it is 1.5 today); a seen done that stays readable (its green
      check is 1.6 to 1 over a white page, fainter than an idle ring); headings on Talking (16
      settings) and Hearing (12).
```

For `docs/dev/features.md`, under the glass slider (`overlay.glass_clear`):

```
  No value of the slider makes the words readable over a white page: worked out from
  `GlassFill` (2026-12-13), the violet name is 1.00 to 1 at 50 %, 2.00 at 15 % and 2.77 at 0 %,
  because the blur's tint `#3A4150` lets 8 % through even at 0 and is lighter than the
  opaque glass `#2B303A` (`swarm/design`'s report, D2).
```

For `docs/dev/features.md`, under "Settle Done Once Seen":

```
  Over a light window the seen check (green at 75 %) is 1.57 to 1 and its ring 1.34, fainter
  than an idle ring (2.04): measured on the real glass over a white page on 2026-12-13. Every
  other light draws its sign in white (`swarm/design`'s report, D1).
```

## 7. Not checked

- Motion: the pictures are stills; nothing was watched moving. The darkening's transition and
  its threshold (proposal 1) need a live look over a browser.
- The darkened glass is a mock: computed from the pictures over white and over dark (where they
  agree is the words; the glass is blended toward `#2B303A` by 80 %), not drawn by the overlay.
  Its rim shows a thin fringe that the real glass would not have. The bar was left out of the
  mock: its moving lights differ between the two pictures, which the method needs to agree.
- The acrylic glass pictures were taken, not measured (the code says it is blur on Windows 11).
- Seen done at twenty sessions: worked out from the code, no picture has it.
- The settings pages below their first screen were read in `settings.SECTIONS`, not seen.
- Characters (off by default) were not reviewed.
- Words outside the overlay (the CLI, install, README): Dec 7 covered them; not redone.
- Seen Done = Firmer on the real glass, over white and over dark: not pictured (the display is
  asleep; a glass picture would copy the author's screen). The numbers over white and dark are
  worked out from last night's glass pictures. Firmer in the island: same drawing, not pictured.
