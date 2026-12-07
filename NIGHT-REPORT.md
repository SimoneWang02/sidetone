# Night report: design (UI and UX), 2026-12-07

Session `night/design`. It changes no code: a critique and proposals for the author to choose
from in the morning. Pictures are in `~/personal/sidetone-night/design-pictures/` (outside git):
`run1/` is every view of today's overlay (190 pictures, `tests/overlay_check.py`, opaque),
`glass/` the real see-through glass over the tool's white-striped test card (`--glass`).
Pixel and contrast numbers were taken from those pictures with small scripts (PIL); contrast is
the WCAG ratio, where 4.5 to 1 is the floor for text this small and 3 to 1 for shapes.

Status: in progress (last update 00:50).

## 1. Found

Ranked by how much it would hurt a user. None is fixed: this session changes no code.

### F1. Over a light window the glass makes names unreadable (default settings)

- Where: `overlay/Overlay.cs:286` (`Ui.GlassFill`), default `overlay.glass_clear` 50
  (`hub/overlay.py:37`), glass kind `blur` (no tint of Windows' own), no text shadow anywhere.
- What goes wrong: at 50 % the tint over the blur is only 55 % opaque at the top of the panel
  and 65 % at the bottom. Over a white page (a browser, a light editor, a document) the glass
  turns mid-grey and the session colors sink into it.
- Seen: `glass/glass-blur-open.png` (over the test card, which is half white rows). Measured
  there: sidetone's name 2.7 to 1, web-app's violet 2.2 to 1, notes' pink 3.6 to 1, the titles
  and second lines 4.7 to 5.5 to 1.
- Computed for a plain white page behind (from `GlassFill`'s numbers): the top of the panel
  becomes `#93979F`. White titles 2.9 to 1, the second lines (Dim) 2.4, the faint figures and
  times 1.9, web-app's violet **1.0 to 1 (invisible)**, the failed red 1.2, the idle ring 1.4.
  At the bottom of the panel (65 %): white 5.7, faint 2.9, violet 1.9.
- Over VS Code's dark theme everything passes (white 13, faint 5.1, violet 4.5): this is why
  it has not been seen; the author works on dark windows.
- Reproduce: Glass Effect at its default 50 %, open the details over a white web page.
- Who it hurts: every user with a light theme or a browser behind the overlay; the bar sits at
  the screen's edge, where a browser usually is.

### F2. Selected Session puts the name level with another session's light

- Where: the Selected Session view (`overlay.mode` `focus`), `focus-only.png`.
- Measured: api-server's light is the second, centre at y 69.5. Its row (name and sentence) is
  drawn at the foot of the panel, the name at y 172 to 184: 108 px below its own light,
  20 px under data-pipeline's red ✕ (centre 157.5) and 24 px above notes' light (202).
- What goes wrong: at a glance "api-server" reads as the failed session. The review's rule
  "rows level with their lights" holds in All Sessions (measured: within 1 px for every row
  of `open.png`) and breaks here.
- Reproduce: Details = Selected Session, focus on a session near the top of the bar.

### F3. The waiting number and the "many" face cover the state

- Where: `overlay/Overlay.cs:558-580` (the badge), `waiting_size` 9.2 (`hub/overlay.py:162`),
  `waiting_color` `#FF3B30` (`:169`).
- Measured: the badge is an 18 px disc on a 26 px light. In `context-waiting.png` the dismayed
  face (more than nine messages) covers the right half of a failed light's ✕; with a muted
  session the struck-out speaker sits on the opposite corner (`mute-one-list.png`), so a light
  can carry a badge, a mute mark and the context arc at once, and the state shape is what is
  left between them.
- Color: the badge is red, the color of Failed (`#EF5350`): a red mark on a working light reads
  as "something broke" (`talk-queued.png`). The white digit on `#FF3B30` is 3.6 to 1, under the
  4.5 for text this small.

### F4. Permission-mode tags borrow the state colors

- Where: `base.MODE_LABELS` (`hub/base.py:32`) and the tag colors in the overlay; picture
  `mode-open.png`. Claude's choice of colors (2026-11-30), not yet seen live by the author.
- What goes wrong: Auto is amber, the color of Needs You; Bypass is red, the color of Failed.
  In `mode-open.png` an amber "Auto" sits in the row of a done session, and a red "Bypass" beside
  a failed one: the only two colors on the overlay that mean "look at me" now also mean
  something calm.

### F5. "It gets this right after its current reply"

- Where: `overlay/Overlay.cs:5696`, the bubble when your words wait for a busy session
  (`talk-queued.png`).
- What goes wrong: "gets this right" reads first as "does this correctly". Meant: "receives
  this as soon as its reply ends".
- Proposed wording (to agree): "It reads this when its reply ends" or "Sent when its reply ends".

### F6. Keys are drawn three ways

- Caps in requests and questions (`permission.png`, `question.png`), plain grey text in the
  end and clear confirmations (`end-ask.png`: "Ctrl+Alt+Minus to confirm"), and in brackets in
  the settings' sentences ("The mute key (Ctrl+Alt+M)").
- In `permission.png` the deny key is a lone `N` cap after `Ctrl Alt + Y allow`: it reads as
  "press N". The two share Ctrl+Alt, which the drawing does not show.

### F7. Small things in the settings window

- Title case: only "Ending With Background Work" capitalizes a short preposition (every other
  name writes "to", "on", "in", "by" small; checked by script over all 86 entries of
  `settings.SECTIONS`).
- The Keys section's first group, "Speaking", holds Switch Permission Mode, which is not about
  speaking, and puts it between Mute and Mute One Session.
- Speech opens with Mute, Muted Sessions Still Ask and Say the Usage Limit Once: two rare edge
  cases sit above Volume and Speed, which a newcomer looks for first.
- Overlay has 20 settings in one card with no headings (Keys has headings); the six Character
  settings are in the middle of it, between Details Closing and Session Color on the Bar.

(more being added)

## 2. Fixed

Nothing: this session changes no code (brief).

## 3. Measured

- Bar, closed (`closed.png`, 100 %): 52 by 228 px, lights 26 px, one every 44 px.
- Rows against lights, All Sessions (`open.png`): row centres 160.5, 205, 247.5, 292 against
  light centres 160.5, 204.5, 248.5, 293: within 1 px.
- Selected Session (`focus-only.png`): row 108 px from its light (F2).
- Twenty sessions in a laptop's room (`many-20.png`, `many-20-open.png`): lights 17 px, one
  every 27.7 px; names and sentences 8 px from top of the tallest letter to the baseline, about
  an 8 px font. Rows level with their lights within 3 px.
- Contrast in the opaque pictures (panel `#2E3239`): white 12.9, Dim 8.6, Faint 5.1; session
  names 4.4 (web-app violet) to 7.9; failed red as a shape 3.7; the microphone blue `#006896`
  2.1 as a shape (it is a fill under white bars, white on it 6.1).
- Contrast on glass over white: F1.

## 4. For the author to decide

(being written)

## 5. Proposed text for TODO.md / features.md

(being written)

## 6. Not checked

- Motion: pictures are stills; nothing was watched moving.
- The two click checks of the settings window failed in the picture run because the test tool
  left the window maximized on this 2560-wide screen; the overlay itself is not at fault. Sent
  to the overlay session's inbox.
