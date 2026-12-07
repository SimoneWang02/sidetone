# Night report: design (UI and UX), 2026-12-07

Session `night/design`. It changes no code: a critique and proposals for the author to choose
from in the morning. Pictures are in `~/personal/sidetone-night/design-pictures/` (outside git):
`run1/` is every view of today's overlay (190 pictures, `tests/overlay_check.py`, drawn opaque),
`glass/` the real see-through glass over the tool's own test card, half of it white rows
(`--glass --only=glass`). Pixel and contrast numbers were read off those pictures with small
scripts (PIL); contrast is the WCAG ratio: 4.5 to 1 is the floor for text this small, 3 to 1
for shapes.

Status: list done 00:44; rechecked and extended while usage allows.

## The point, in four lines

1. Over a white window (a browser, a light theme) the default glass turns grey and the names
   sink into it: one session's violet name is 1 to 1 against it, invisible (F1).
2. "Done" looks the same an hour later as the moment it finished, so with five or more
   sessions the bar cannot say which result you have not looked at yet (P2).
3. In Selected Session the name sits beside another session's light, 108 px from its own (F2).
4. The settings window has grown to 86 entries: the Overlay page is 20 in one card, and five
   Character settings do nothing while Character is None, the default (F7).

The first eight proposals drawn today beside proposed, at the overlay's sizes and colors:
https://claude.ai/artifact/Dqgw16rtA9ZNv6Dbq7e9xv (private to the author; source
`night-notes/proposals.html`, picture `design-pictures/proposals.png`).

## 1. Found

Ranked by how much it would hurt a user. None is fixed: this session changes no code.

### F1. Over a light window the glass makes names unreadable (default settings)

- Where: `overlay/Overlay.cs:286` (`Ui.GlassFill`), default `overlay.glass_clear` 50
  (`hub/overlay.py:37`), glass kind `blur`, which adds no tint of Windows' own. No text has a
  shadow or halo.
- What goes wrong: at 50 % the tint over the blur is 55 % opaque at the top of the panel and
  65 % at the bottom. Over a white page the glass turns mid-grey and the session colors sink.
- Seen: `glass/glass-blur-open.png`. Measured there: sidetone's name 2.7 to 1, web-app's
  violet 2.2 to 1, notes' pink 3.6 to 1; titles and second lines 4.7 to 5.5.
- Worked out for a plain white page behind (from `GlassFill`'s own numbers): the top of the
  panel becomes `#93979F`. White titles 2.9 to 1, the second lines (`Ui.Dim`) 2.4, faint
  figures and times (`Ui.Faint`) 1.9, web-app's violet **1.0 (invisible)**, the failed red as a
  shape 1.2, the idle ring 1.4. At the bottom of the panel: white 5.7, faint 2.9, violet 1.9.
- No tint alone mends it: even plain glass (Glass Effect 0) over white leaves the faint text at
  3.7 and the violet at 2.8; the tint would have to be near opaque, which is no longer glass.
- Over VS Code's dark theme everything passes (white 13, faint 5.1, violet 4.5). That is why it
  has not been seen: the author works on dark windows.
- Reproduce: Glass Effect at its default 50 %, the details open over a white web page.
- Who it hurts: anyone with a light theme or a browser behind the overlay, which sits at the
  screen's edge, where a browser often is.

### F2. Selected Session puts the name level with another session's light

- Where: the Selected Session view (`overlay.mode` `focus`), `run1/focus-only.png`.
- Measured: api-server's light is the second, centre at y 69.5. Its row is drawn at the foot of
  the panel, the name at y 172 to 184: 108 px below its own light, 20 px under data-pipeline's
  red ✕ (centre 157.5).
- What goes wrong: at a glance "api-server" reads as the failed one. The rule "rows level with
  their lights" holds in All Sessions (measured: within 1 px for every row of `open.png`) and
  breaks here.
- Reproduce: Details = Selected Session, the focus on a session near the top of the bar.

### F3. With twenty sessions the bubble and the request shrink too, to 8 px text

- Where: the shrinking of 2026-11-26 scales the whole overlay (bar, details and bubble).
- Measured: the bubble's words are 13 px tall (ascender to baseline) with five sessions
  (`speaking-closed.png`) and 8 px with twenty (`many-20-speaking.png`). The bubble and the
  request are one at a time; only the bar and the rows need the room.
- What goes wrong: "who is speaking" and "what does it ask" are the two things to read, and
  they become the smallest text on the screen exactly when there is most going on.

### F4. The waiting number and its face cover the state, in the color of Failed

- Where: `overlay/Overlay.cs:558-580` (the badge), `waiting_size` 9.2 (`hub/overlay.py:162`),
  `waiting_color` `#FF3B30` (`:169`, only in `config.json`).
- Measured: an 18 px disc on a 26 px light. In `context-waiting.png` the dismayed face (more than
  nine messages) covers the right half of a failed light's ✕. With a session muted by itself
  the struck-out speaker sits on another corner (`mute-one-list.png`): one light can carry a
  badge, a mute mark and the context arc, and the state shape is what is left between them.
- Color: the badge is red, near Failed's `#EF5350`: on a working light (`talk-queued.png`) it
  reads as "something broke", where it means "your words wait here". The white digit on
  `#FF3B30` is 3.6 to 1. By `state.color_distance` the badge's red is 21 from Failed's, where the
  project keeps 40 between two sessions' colors.
- The context arc turns orange at its limit (`Ui.ContextFull` `#FF8A3D`, 33 from Needs You's amber):
  in `metrics-model.png` three of five lights wear an orange ring, one of them the amber "!" light,
  where the ring melts into the disc. The plan usage bar at its limit is Failed's red.

### F5. Permission-mode tags borrow the two alarm colors

- Where: tag colors for `base.MODE_LABELS` (`hub/base.py:32`); picture `mode-open.png`.
  Claude's choice of colors (2026-11-30), not yet seen live by the author.
- What goes wrong: Auto is amber, the color of Needs You; Bypass is red, the color of Failed.
  In `mode-open.png` an amber "Auto" sits in the row of a done session: the only two colors on
  the overlay that mean "look here" now also mean something calm and lasting.

### F6. Listening and speaking lights look alike

- Pictures `talk-while-another-speaks.png`, `talk-listening.png`, `speaking-closed.png`: a
  session speaking is a blue disc with white bars; the session you talk to is a deeper blue disc
  with white bars. Shape is the same, color 34 apart (`state.color_distance`, where 40 is the
  least kept between two sessions' colors). The bubble tells them apart ("Release to send");
  the light alone does not. The nearness of the two blues was the author's call
  (`docs/dev/name-and-logo.md`); the same shape is the part not decided.

### F7. The settings window as a newcomer meets it

- 86 entries in 7 sections; no search.
- "Speech", "Voices" and "Talking" side by side: a newcomer cannot tell Speech (what you
  hear) from Talking (what you say) by the name.
- Overlay: 20 settings in one card with no headings (Keys has headings). The six Character
  settings sit in the middle, between Details Closing and Session Color on the Bar.
- Settings that do nothing now look like any other: five Character settings while Character
  is None (the default), Color Strength while Terminal Color is Off, When Usage Resets while
  Plan Usage is off, History in Selected Session outside that view. Nothing in `describe`
  (`hub/settings.py:1282`) marks one setting as depending on another.
- Speech opens with Mute, Muted Sessions Still Ask and Say the Usage Limit Once: two rare cases
  above Volume and Speed, which a newcomer looks for first.
- Keys: the group "Speaking" holds Switch Permission Mode, which is not about speaking, between
  Mute and Mute One Session.
- "Say the Session Name" is Always or Never, where every other two-way setting became a switch
  (the author, 2026-11-21: "isn't it better to have only always and never ... on and off?").
- Title case: only "Ending With Background Work" writes a short preposition with a capital
  (checked by script over every name and choice in `settings.SECTIONS`).
- Voices: every Kokoro voice carries the same "0.5 s" tag (`settings-voices-open.png`); a tag
  that never differs tells nothing. Shown only where a voice is quicker (Piper) it would.
- Clone a Voice says "Keep" for two things on one page: Keep My Recordings (save them on disk)
  and Name and Keep (save the voice).

### F8. Keys are drawn three ways, and the deny key reads as a lone N

- Caps in requests and questions (`permission.png`, `question.png`, `plan.png`); plain grey
  text in the end and clear confirmations (`end-ask.png`, "Ctrl+Alt+Minus to confirm";
  `end-background.png`); in brackets inside the settings' sentences.
- In `permission.png` and `plan.png` the deny key is a single `N` cap after
  `Ctrl Alt + Y allow`: it reads as "press N". The two share Ctrl+Alt; nothing drawn says so.

### F9. "It gets this right after its current reply"

- Where: `overlay/Overlay.cs:5696`, the bubble when your words wait for a busy session
  (`talk-queued.png`). "Gets this right" reads first as "does this correctly". Meant: it
  receives the words when its reply ends. Proposed: "It reads this when its reply ends".

### F10. Eleven font sizes

- `overlay/Overlay.cs` sets 8, 10.5, 11, 11.5, 12, 12.5, 13, 14, 15, 16 and 19 px; five of them
  between 11 and 13. Half-pixel steps cannot be told apart by eye; they read as unevenness, not
  as levels. Four would do: 10.5 labels, 12 text, 13.5 names and titles, 19 figures. Low harm.

### Words outside the overlay (part 5 of the brief)

Read by a helper and the top ones checked by me in the code; all of them, ranked with
`file:line` and a proposed wording for each, are in `night-notes/wording.md`.

### F11. A session that needs you is not named aloud

- `hub/hub.py:380` and `hooks/notify.sh:9` say "I need your input"; `hub/hub.py:377`
  "Permission needed: …". With `label` at `never` (the default, `hub/base.py:280`;
  `Hub._label_for`, `hub/hub.py:1252`, names a session only with `always`) nothing says which
  session asks. With the overlay the request card names it; by ear, only the voice does, and a
  newcomer has not learned thirteen similar voices yet.
- The author dropped the automatic name on 2026-11-20 ("make it two choices"), for every line.
  Asking is rare and needs an answer in the right place, which summaries do not.
- Out of date because of that change: `README.md:27-28` ("without an overlay the project's name
  is spoken first when more than one session is active") and `docs/dev/features.md:677` say
  the name is still spoken that way; the code never does.

### F12. The usage-limit line does not say when work can go on

- `hub/hub.py:406`: "I hit an error: rate limit" (and "I hit an error: unknown" when Claude Code
  gives no reason). `docs/dev/facts.md` has the reset time in the same event's last message, and
  `usage.clock` already turns such text into "4:20 AM". Proposed: "Usage limit reached. Back at
  4:20 AM." and "My turn failed. The terminal says why." (TODO.md already lists the first as an
  idea beside "The usage limit is said once").

### F13. The end key's question is a sound that means something else

- `hub/talk.py:412` and `:419`: "It has background work. Press the end key again to end it." and
  "It asks in its terminal before it ends." go through `Hub._signal` (`hub/hub.py:1208`), which
  with the default `talk_feedback: sound` plays the "queued" sound and says nothing. Pressing
  the end key twice then ends nothing, and what you hear is the sound that elsewhere means "your
  words wait for a busy session". The banner explains it, for those looking.
- These are questions put to you, not an echo of what you did, which is what `talk_feedback` is
  for (the author kept it to sounds for echoes: "the sound is kind of necessary ... only to
  sound"). Proposed: say them always, short, with the session: "sidetone 6 has background work.
  Press again to end it."

### F14. The first thing a newcomer types answers "hub is not running"

- `bin/sidetone:82` (and 14 more places): a word they were never told, no next step. The hub
  starts by itself with the first Claude Code session, which they cannot guess. Proposed:
  "Sidetone is not running. It starts with your next Claude Code session, or now with:
  sidetone hub start" (or let `status` start it, as `say` and `demo` do).

### F15. `install.sh` asks its questions between long downloads

- `install.sh:44-52` starts a voice download (about 350 MB) without saying what the script will
  do, then stops for the languages (`:68`), downloads again, asks about the graphics card
  (`:101`), then about VS Code (`:177`). Someone who walks away comes back to a question.
  Proposed: one opening screen (what it downloads and changes, a backup is kept), the three
  questions, then the downloads. The last line could add the talk key, `sidetone off`, and
  that sessions already open need a restart.

Smaller, in `night-notes/wording.md`: `bin/sidetone`'s help is 50 commands in one flat list
with `st` never mentioned and `stop` meaning "stop speaking" where elsewhere it stops Claude;
`status` prints `needs_you` and voice ids under no header; the README's key table lacks the mute,
clear, new-session, end and mode keys and says keys change "in the settings file" where there is
a window; the VS Code extension's description is one 90-word sentence, and `CLAUDE.md` says it is
0.8.0 where `vscode/package.json` says 0.9.0.

## 2. Fixed

Nothing: this session changes no code (brief).

## 3. Measured

- Bar, closed (`closed.png`, Size 100 %): 52 by 228 px, lights 26 px, one every 44 px.
- Rows against lights, All Sessions (`open.png`): row centres 160.5, 205, 247.5, 292 against
  light centres 160.5, 204.5, 248.5, 293: within 1 px.
- Selected Session (`focus-only.png`): the row 108 px from its light (F2).
- Twenty sessions in a laptop's room (`many-20.png`, `many-20-open.png`, `many-20-speaking.png`):
  lights 17 px, one every 27.7 px; names, sentences and the bubble 8 px from the top of the
  tallest letter to the baseline (13 px at five sessions). Rows level with lights within 3 px.
- Size 75 % (`size-75-open.png`): names and sentences 9 px tall, the figures' labels 6 px from
  top to baseline (an 8 px font). Size 150 %: 18 px. At its low end the Size slider gives text
  under 9 px.
- Contrast in the opaque pictures (panel `#2E3239`): white 12.9, Dim 8.6, Faint 5.1; session
  names 4.4 (web-app's violet `#B07CFF`) to 7.9; the failed red as a shape 3.7; the microphone
  blue `#006896` 2.1 as a shape (it is a fill, and white bars on it are 6.1).
- On glass over white: F1. Seen on the test card and worked out for a plain white page.
- Scripts: `night-notes/rows.py` (rows of ink in a strip of a picture),
  `night-notes/contrast.py` (WCAG ratios).

## The glance, at 1, 5 and 20 sessions

What a glance must tell in a second: does anyone need me, who, who is speaking.

- **One session.** All three at once: one light; amber, "!" and a pulse when it needs you,
  with the request card and its name; the bubble with name, title and line when it speaks.
- **Five.** Needs you: still at once, by color, shape and the only motion at that tempo, and
  the details come out by themselves with every name. Speaking: the bubble at its own light.
  Weak: a check means "finished at some time today", so the bar cannot say which result is
  new (P2); a light with a badge and a mute mark keeps little of its shape (F4); a speaking
  light and the one you talk to look alike (F6).
- **Twenty.** Every light now fits (the shrinking works: 17 px lights). Needs you still shows:
  amber and "!" read at 17 px. Who and who speaks: 8 px names and an 8 px bubble (F3). The
  rows stay level with their lights.

## Since the review of 2026-11-25

- Better: working turns once in 5 s, so "needs you" is the only thing at a fast tempo
  (problem 3, mended). Twenty sessions fit on any screen, rows level (problem 1, mended for
  the bar and the rows). Ending and clearing show their progress. The island carries each
  session's color under its light.
- Worse: more marks on one 26 px light (waiting badge, its face, the context arc, the mute
  mark): F4. The bubble now shrinks with the count: F3. The settings window grew (Overlay 20
  entries, Speech 9 with two rare cases on top): F7. The colors of Needs You and Failed are
  reused by the mode tags: F5.
- Still open: problem 2, "the closed bar says what, not who" (the tick was judged and turned
  off on 2026-11-26). It hurts less than the review said, because a request brings the
  details out with every name and the bubble names whoever speaks; what is left is "which
  done is new", which P2 answers without a second color. Charm: the characters exist
  (Familiars, Operators, Sketch) but are off for a new install.
- Not yet seen live by the author (from `TODO.md`): the shrinking at twenty, the mode tags.

## 4. For the author to decide

Proposals, ranked by how much they help. Each is a setting with a default, as the project's
rule asks, unless it only mends a fault. Sizes: small is under a day, medium one to three days.

1. **Readable Over Light Windows** (F1). A soft dark halo behind every word of the overlay
   (WPF's `DropShadowEffect`, no offset, blur about 6 px, black at about 70 %), so text reads
   on any background while the glass stays as clear as today. Setting "Shadow Under Words",
   on. Small; its cost in frames to be measured, since every text gets an effect.
   A bigger alternative: the glass darkens itself over light windows (it would have to look at
   what is behind it about once a second, with the overlay hidden from that look). Medium.
   Recommended: the halo; it keeps the look the author chose and needs no screen reading.
2. **Done You Have Not Seen** (glance at 5 and 20). A session that finished since you last had
   it in focus keeps today's full check; once you select it (or after a time), its check
   settles to a thin outline, a step quieter. "Who needs me" then includes "whose result is
   waiting". Setting "Settle Done Once Seen", on; possibly "or After" (Never, 10 Minutes).
   Small in the hub (a flag per session, cleared on focus) and small in the overlay (one more
   look of the done light). Recommended: this answers the review's "who" without a second
   color, which is why the tick failed. Against it: "Mark Lines Not Heard" left the window on
   2026-11-22 as "a white dot nobody would know the meaning of". This adds no mark; it quiets
   the checks already seen, so the new one stands out by being the brightest.
3. **Keep the bubble and the request at full size when crowded** (F3). Only the bar and the
   rows shrink with the count. No setting: it mends the fault, the bubble was never the part
   that needed room. Small.
4. **Selected Session: the row level with its light** (F2). Draw the session's row level with
   its own light and the card on the side where there is room (above or below), as a menu
   flips by a screen edge. Setting "Selected Session Row", Level With Its Light (new default)
   or At the Foot (today). Small to medium.
5. **The waiting number beside the light, in the color of you** (F4). Move the number off the
   disc onto the edge facing the details, and give it the microphone's blue `#006896` (white on
   it 6.1 to 1), the color that already means "you" in the overlay. A line in Colors, "Your
   Waiting Words", default `#006896` (today `#FF3B30` from `config.json`). Small.
6. **Settings that do nothing are drawn faint** (F7). A setting may name the one it depends on
   (`"needs": "overlay.character"`); while that one is off, it is drawn at half strength with
   "With Character on" under it. No setting. Small.
7. **Headings in Overlay, and a clearer order** (F7). Overlay: Look (Layout, Details, Glass
   Effect, Size), Motion (Reduce Motion, Details Closing), Characters (six), Marks (Session
   Color on the Bar, Permission Mode by the Name, Muted Sessions on the Bar), History and
   Usage (five). Speech: Volume, Speed, Language of the Summary, Say the Session Name first,
   the rare cases last. Keys: Switch Permission Mode under Sessions; Mute One Session beside
   Mute. Sections: "Speech" renamed "Hearing" (what you hear), beside "Talking" (what you say).
   No setting. Small.
8. **Mode tags without the alarm colors** (F5). Plan teal and Edits violet stay; Auto takes a
   color no state uses (a soft green-blue, or plain grey); Bypass keeps red only as its
   outline. Setting "Permission Mode Colors", Calm (new) or Bright (today). Tiny.
9. **One way to draw a key** (F8). Caps in the end and clear lines too; the deny key drawn with
   its Ctrl and Alt, or the two answers drawn as `Ctrl Alt + [Y] allow  [N] deny` with the
   shared part once and a thin bracket under both. No setting. Small.
10. **A listening light of its own shape** (F6). The light you talk to keeps its blue and its
    bars but draws them from the bottom, as a level meter, or carries a small microphone above
    them. Setting "Listening Light", Bars (today) or Meter. Small to medium.
11. **Name the session when it asks** (F11). Only lines that need an answer start with the
    name: "api server needs you", "api server asks to run the tests". Setting "Say the Name
    When Asking", on; "Say the Session Name" (every line) stays as it is. Small.
12. **Questions are said, not signalled** (F13), and **the limit says when** (F12). No new
    setting. Tiny each.
13. **Words**: F9's line; F14's message; "Ending with Background Work"; "Say the Session Name"
    as a switch (the author chose two choices for it on 2026-11-20, and switches for two-way
    settings the day after); the README's out-of-date lines. Tiny.
14. **install.sh asks first, then downloads** (F15). Small.
15. **Four font sizes** (F10). Invisible one by one, felt as evenness. Small; only with a
    picture of every view before and after.

## 5. Proposed text for TODO.md / features.md

For `TODO.md`, step 2 (To decide), one item:

```
- [ ] The design review of 2026-12-07 (`NIGHT-REPORT.md` of `night/design`, pictures in
      `~/personal/sidetone-night/design-pictures/`): fifteen proposals, each a setting or a
      mending, for the author to choose from. Most important: words on the glass over a
      white window (one session's name measured invisible), a done you have not seen, the
      bubble kept at full size with twenty sessions, and Selected Session's row level with
      its light.
```

For `docs/dev/features.md`, under the glass slider (`overlay.glass_clear`):

```
  Over a light window the glass at 50 % turns mid-grey: measured on 2026-12-07 over the
  test card, web-app's violet name 2.2 to 1 and sidetone's blue 2.7; worked out for a plain
  white page, the violet 1.0 and the faint figures 1.9 (`night/design`'s report, F1). Over
  a dark editor all text passes.
```

For `docs/dev/features.md:677` (out of date since `auto` was dropped on 2026-11-20), in place of
"spoken only when more than one session was active in the last 15 min and no overlay is on screen":

```
  Label = folder name, spoken before each line only with `label: always` (`never` by default
  since 2026-11-20; the automatic choice, said only with several sessions and no overlay, was
  dropped then).
```

The same change is owed in `README.md:27-28` (not mine to edit).

## 6. Not checked

- Motion: the pictures are stills; nothing was watched moving.
- The acrylic glass picture (`glass/glass-acrylic-open.png`) was taken, not measured: the
  code's own note says it is the same picture as blur on Windows 11.
- The halo's cost in frames (proposal 1) is not measured: nothing was built.
- The settings pages below the first screen were read in the code, not seen: the picture
  tool shows each section's top only.
- The two click checks of the settings window failed in the picture run because the test tool
  left the window maximized on this 2560-wide screen (the overlay is not at fault). Sent to the
  overlay session's inbox.
- Part 5 (the words outside the overlay) was read by a helper; I checked F11 to F14 in the code
  myself. The smaller items in `night-notes/wording.md` are its reading, not re-checked.
