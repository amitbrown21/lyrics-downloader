---
name: TrueNAS Lyrics Downloader — Console
description: "Mastering job jacket: a ruled manila form sheet, typed in carbon ink, that happens to be live."
colors:
  ground: "#e5d9bd"
  sheet: "#f5efdd"
  sheet-2: "#ede4cd"
  field: "#fbf8ee"
  ink: "#1f1a12"
  ink-2: "#4c4333"
  muted: "#6b614c"
  rule: "rgba(31, 26, 18, 0.24)"
  hair: "rgba(31, 26, 18, 0.12)"
  accent: "#9a2a1f"
  good: "#2f6b3a"
  warn: "#7a4f06"
  bad: "#9a2a1f"
  header-ink: "#211c14"
  on-ink: "#efe7d2"
typography:
  display:
    fontFamily: "Archivo Narrow, Arial Narrow, Helvetica Neue, Arial, sans-serif"
    fontSize: "30px"
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "0.005em"
  headline:
    fontFamily: "Archivo Narrow, Arial Narrow, Helvetica Neue, Arial, sans-serif"
    fontSize: "19px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.01em"
  title:
    fontFamily: "Archivo Narrow, Arial Narrow, Helvetica Neue, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.01em"
  body:
    fontFamily: "Courier Prime, Courier New, Courier, monospace"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Archivo Narrow, Arial Narrow, Helvetica Neue, Arial, sans-serif"
    fontSize: "12.5px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.06em"
  figure:
    fontFamily: "Courier Prime, Courier New, Courier, monospace"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "tnum"
  stamp:
    fontFamily: "Archivo Narrow, Arial Narrow, Helvetica Neue, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.12em"
rounded:
  xs: "1px"
  sm: "2px"
  md: "3px"
spacing:
  base: "4px"
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "20px"
  xl: "24px"
  page-bottom: "56px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.sheet}"
    rounded: "{rounded.md}"
    padding: "10px 16px"
  button-primary-hover:
    backgroundColor: "#352b1d"
  tab:
    backgroundColor: "transparent"
    textColor: "{colors.ink-2}"
    padding: "2px 2px 0"
  tab-current:
    textColor: "{colors.ink}"
  ticket:
    backgroundColor: "{colors.header-ink}"
    textColor: "{colors.on-ink}"
    height: "64px"
  ticket-meta:
    textColor: "rgba(239, 231, 210, 0.82)"
  sheet:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "20px 24px"
  rule-head:
    textColor: "{colors.ink}"
  figure-value:
    textColor: "{colors.ink}"
    typography: "{typography.figure}"
  figure-value-good:
    textColor: "{colors.good}"
  figure-value-bad:
    textColor: "{colors.bad}"
  stamp:
    textColor: "{colors.accent}"
    rounded: "{rounded.sm}"
    padding: "4px 10px"
  step:
    backgroundColor: "{colors.sheet-2}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "9px 10px"
  stampbox:
    backgroundColor: "transparent"
    size: "14px"
  stampbox-done:
    backgroundColor: "{colors.ink}"
  stampbox-active:
    backgroundColor: "{colors.accent}"
  input-field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "8px 10px"
---

# Design System: TrueNAS Lyrics Downloader Console

## Overview

**Creative North Star: "The Mastering Job Jacket"**

The console is a pressing plant's mastering job jacket: a ruled manila form sheet that happens to be live. Content sits on warm paper stock in carbon ink; the only chroma is one oxblood stamp ink plus three state inks held in reserve. Every block of content is a sheet or a ruled row, and every sheet opens under a 3px double rule the way a printed job sheet opens a field group.

The world refuses the dark glassy monitoring dashboard outright: no glow, no hue gradient, no blur, no floating cards, no drop shadows. Depth is drawn with paper, not light — three paper tones stacked on the manila ground and a rule-weight ladder (hairline, rule, stamp border, double rule). Density is operator-grade: hairline-separated rows, tabular figures, verbatim values, and no decoration that does not carry meaning.

Type is a two-hand system. Archivo Narrow (condensed grotesque) names things — wordmark, page title, tabs, section heads, field labels, the stamp. Courier Prime (typewriter mono) carries evidence — every figure, path, timestamp, receipt line, setting value and log row. Motion is limited to brief state feedback: 150–180ms color and border transitions on a single ease curve, a 120ms press scale on the primary button, and nothing at all under `prefers-reduced-motion`.

**Key Characteristics:**
- Manila board ground, warm job-sheet stock and carbon ink; one oxblood stamp ink plus inspection green, caution ochre and void red held strictly to state.
- Two self-hosted OFL typefaces: Archivo Narrow names things, Courier Prime carries values.
- Flat stock: no outer shadows, gradients, glow or glass; depth is tonal paper plus rule weight.
- Paper corners only (1–3px radii); the single rotated element in the build is the stamp (-4deg).
- Ruled, not carded: sheets sit directly on the board, rows are hairline-separated, section heads carry a 3px double rule.
- Signature move: the Route traveler — four stamp-box steps (Scan, Search, Stamp, Filed) — plus the rotated VOID stamp.
- Library ledger: every artist, album and track printed as a hairline-separated inventory where the same 14px stamp-box marks synced tracks and fully synced groups.
- One filled button per view; every other action is a quiet (field-fill, rule-border) button, and the folder picker is an inline shaded-sheet panel that pushes rows down rather than a dialog.
- Live but printed: a 2s poll rewrites the sheet in place; only state colors and stamp-boxes change.

**Evidence rasters & finish record.** The console ships no raster images (the favicon answers 204); the only binary assets in `app/web/static/` are the four woff2 fonts. The shipped state is recorded in `.impeccable/review/` as PNGs captured with playwright-cli against the running console — the v0.3.0 set is thirteen captures: `desktop.png` (1440×900), `library.png` (1440×900, ledger collapsed to artist rows), `library-open.png` (1440×900, album expanded to track rows), `library-fetching.png` (1440×900, fetch queued, buttons disabled), `library-after.png` (1440×900, after the fetch, Missing at zero in ink), `activity.png` (1440×900), `settings.png` (1440×1063, saved Music folder), `picker-empty.png` (1440×1180, picker at the empty folder with Up disabled at the browse root), `picker-up.png` (1440×1260, picker after Up), `picker-chosen.png` (1440×1063, folder chosen, form dirty), `mobile.png` (390×1049), `mobile-library.png` (390×844) and `mobile-settings.png` (390×1631) — plus `desktop-live.png` (1440×900, scan in flight) carried over from the v0.2 round, with the session snapshots under `.impeccable/review/.playwright-cli/`. That directory sits outside the served static root and is never shipped. At finish, `impeccable detect` on `index.html`, `style.css` and `app.js` returns four advisory-only findings and exits 0: em-dash overuse from the `—` placeholder glyphs in `index.html`, the 5px scrollbar thumb radius, and the 11px mobile ticket meta and 26px mobile h1 font sizes. The last three are described in this document's prose but are not in the frontmatter ramp.

## Colors

A four-tone paper stack under carbon ink, one oxblood stamp ink that also serves as the VOID state, and three state inks kept strictly to state marks. Token names below are the CSS custom properties on `:root`; the frontmatter is normative for values.

### Primary
- **Oxblood Stamp** (`accent`): the only chroma allowed on the sheet. Marks where a stamp would land or where the operator's attention must go: the current tab's underline, the active route step's border and stamp-box, the VOID stamp, the "saved in console" source line, the Library ledger's `missing` state word, the focus ring, text selection and the caret. Never a fill for large areas, never decorative.

### Tertiary
- **Inspection Green** (`good`): success state only — a nonzero Succeeded figure and the "Saved. Applies from the next cycle." form note.
- **Caution Ochre** (`warn`): the WARNING log level only.
- **Void Red** (`bad`): failure state only — a nonzero Failed figure, a nonzero Missing figure in the library strip, error form notes, the connection-loss note, folder-picker error lines, and ERROR/CRITICAL log levels. It shares its value with Oxblood Stamp by design: the brand ink is the VOID ink, which is why the ledger's `missing` state word reads as both.

### Neutral
- **Manila Board** (`ground`): the page background, the board every sheet lies on. Never a text color, never a sheet fill.
- **Job Sheet** (`sheet`): the paper of every sheet, and the text color of the primary button (ink fill, sheet text) and of selected text.
- **Shaded Sheet** (`sheet-2`): the fill of Route traveler steps, the inline folder picker and the inner gap of the active stamp-box; one step darker than a sheet, never a page background.
- **Field Paper** (`field`): the fill of editable controls (text, number, select) in the settings form and of quiet buttons; the lightest paper in the stack.
- **Carbon Ink** (`ink`): primary text, the primary button fill, double-rule heads, filled stamp-boxes, table body text.
- **Carbon Secondary** (`ink-2`): resting tab labels, helper and status notes, INFO log level, secondary lines inside sheets; the AA-safe secondary on the manila ground.
- **Pencil Grey** (`muted`): micro-labels, field help, timestamps, log Source column, DEBUG level, table head text, ledger counts and state words, picker meta and subfolder counts. Reserved for paper surfaces (sheet, shaded sheet, field), where it passes AA (≈4.8–5.3:1); on the manila ground it falls to ≈4.4:1.
- **Rule** (`rule`): 1px sheet outlines, input borders, quiet-button and folder-picker outlines, the index-row underline, the frames of the figures strip, the log table-head underline.
- **Hairline** (`hair`): row separators inside sheets — fact rows, settings rows, log rows, ledger rows and album summaries, picker subfolder rows, figure dividers, the 2×2 mobile figure grid.
- **Header Carbon** (`header-ink`): the full-bleed job-ticket strip; the one dark surface in the world.
- **Ink Paper** (`on-ink`): text on the ticket strip (82% alpha for the ticket meta).

### Named Rules
**The One Stamp Rule.** Oxblood is the only chroma on the sheet, and it appears only where a stamp, a focus ring or a VOID state would land: current tab, active route step, VOID stamp, the ledger's `missing` state word, selection, caret, saved-source line. It marks; it never fills, never tints a sheet, never decorates. Library stamp-boxes fill with Carbon Ink, never oxblood.

**The State-Ink Reservation Rule.** Green, ochre and red mark state only — nonzero counts, log levels, form notes, connection loss. They never fill a surface, never mark a merely informational row, and never act as a second accent.

**The Paper-Only Muted Rule.** Pencil Grey lives inside paper (sheet, shaded sheet, field). On the manila ground secondary text uses Carbon Secondary; muted on the ground is below AA and is a defect.

## Typography

**Display & Label Font:** Archivo Narrow (with "Arial Narrow", "Helvetica Neue", Arial, sans-serif)
**Body & Mono Font:** Courier Prime (with "Courier New", Courier, monospace)

**Character:** A condensed grotesque for naming and a typewriter mono for evidence. Archivo Narrow sets the wordmark, page title, tabs, section heads, field labels and the stamp; Courier Prime sets body copy, every figure, path, timestamp, receipt line, setting value and log row. The pairing reads like a printed job jacket that was typed, not typeset: labels are stamped headings, values are carbon entries.

### Hierarchy
- **Display** (600, 30px/1.1, letter-spacing 0.005em): page h1; 26px under 640px.
- **Headline** (600, 19px/1, letter-spacing 0.01em): the wordmark in the ticket strip; 15px under 640px.
- **Title** (600, 13–14px, line-height 1.2–1.35, letter-spacing 0.01em): route-step names (13.5px), setting labels and library artist summaries (14px/1.35), library album summaries (13px/1.35, Carbon Secondary); button labels are the same family at 600 14px/1 with 0.02em, quiet buttons at 600 13px/1 (12.5px small).
- **Body** (400, 14px/1.55, Courier Prime): base body copy. Variants in use: setting values and inputs 14px/1.3; service fact values 14px/1.45; the receipt "Finished" value 700 18px/1.3; log rows 13px/1.5; empty states 13.5px; sheet note 13px; help text 12px/1.4; status notes 12.5px/1.3; ticket meta 12.5px/1 (11px under 640px); source lines 11.5px/1; step notes 11.5px/1.3; library ledger track names 13px/1.45, state words 12px/1.45 and group counts 12px/1.35; folder-picker path 13px/1.4, subfolder rows 13.5px/1.35, meta 12px/1.35 and error lines 12.5px/1.4.
- **Label** (600, 12.5px/1, letter-spacing 0.06em, uppercase): the double-rule section heads. Table heads are 600 12px/1 at 0.05em; muted field micro-labels are 500 12.5px/1 (figure and route labels) or 500 13px/1.4 (finished-at dt).
- **Figure** (700, 30px/1, tabular numerals, letter-spacing -0.02em): the four receipt counts in the figures strip.
- **Stamp** (600, 15px/1, letter-spacing 0.12em, uppercase, rotated -4deg): the VOID stamp.

### Named Rules
**The Two-Hand Rule.** Archivo Narrow names things; Courier Prime carries values. No number, path, timestamp, log line or machine string is ever set in Archivo, and no label, tab or section head is ever set in Courier.

**The Uppercase Ceiling Rule.** Uppercase is reserved for the double-rule section heads, the log table header and the stamp. Body copy, messages, buttons, tabs and empty states are sentence case.

**The Tabular Figure Rule.** Every changing number is Courier Prime 700 with tabular numerals, so figures do not jitter when the 2s poll updates them.

**Font provenance.** Four woff2 files ship in `app/web/static/fonts/`: `ArchivoNarrow-500.woff2` and `ArchivoNarrow-600.woff2` (Archivo Narrow — Copyright 2019 The Archivo Narrow Project Authors, Omnibus-Type; SIL Open Font License 1.1, full text in `OFL-ArchivoNarrow.txt`) and `CourierPrime-400.woff2` and `CourierPrime-700.woff2` (Courier Prime — Copyright 2015 The Courier Prime Project Authors, quoteunquoteapps; SIL OFL 1.1, full text in `OFL-CourierPrime.txt`). Each weight has its own `@font-face` with `font-display: swap`; the document head preloads ArchivoNarrow-600 and CourierPrime-400. The stdlib server serves `/fonts/*.woff2` as `font/woff2` from the static root, and the page CSP is `default-src 'self'`, so hosted fonts are not an option. A new weight means a new woff2 plus its license text beside it.

## Layout

A single centered column on a full-bleed manila ground. The ticket strip spans the viewport; its inner row and the main wrap share a 1200px max width with 24px side gutters (16px at ≤900px), and the wrap closes with 56px of bottom padding. Top to bottom, every page is: 64px job-ticket header strip (56px at ≤640px) → ruled index row (46px tall, 1px bottom rule, four tabs — Overview, Library, Activity, Settings — with 28px gap, 20px margin below) → panel head (h1 left, actions and status note right, 4px top / 16px bottom margin) → the view's sheets. A panel head carries one primary action at most; Library sets a quiet "Rescan" beside it.

- **Overview:** a two-column grid, 2fr receipt sheet and 1fr service sheet (`minmax(0, …)` on both), 20px gap, top-aligned; it collapses to one column at ≤900px. The receipt sheet stacks the "Finished" row, the 4-column figures strip (framed top and bottom by 1px rules, hairline column dividers, no divider after the last), then the Route traveler. The service sheet is a five-item fact list. At ≤640px the figures become a 2×2 grid with recomputed dividers and the traveler becomes 2 columns.
- **Library:** one full-width "Detected" sheet: the double-rule head, a mono sheet-note line `<music_dir> · scanned HH:MM`, the shared four-slot figures strip (Tracks, Synced, Plain or incomplete, Missing) and the ledger. The ledger is a three-level list of native `<details>`: artist summaries sit flush with the sheet (hairline top, first artist unruled), albums indent 20px and every album summary carries a hairline top, and track rows indent a further 20px in a 4-column grid `14px minmax(0, 1fr) auto 68px` with an 8px column gap and 7px vertical padding. At ≤640px the panel head wraps and the figures go 2×2 through the shared strip; the ledger keeps its columns.
- **Activity:** one full-width sheet with zero padding and clipped corners; the log scrolls inside `min(70vh, 640px)`. Columns: Time, Level, Source, Message. The Source column is hidden at ≤640px; messages wrap (`pre-wrap`, breaking anywhere).
- **Settings:** one sheet with a mono sheet-note line and one ruled row per field. Each row is a two-column grid, label block 1fr and control 1.1fr, 24px column gap, 13px vertical padding, hairline top separators (first row unruled); rows stack into a single column at ≤640px. Controls are at least 36px tall; checkboxes are 18px; long paths break anywhere. The Music folder control pairs the input (flex 1 1 auto, min-width 0) with a quiet "Browse…" button and, when opened, an inline folder picker that spans the whole row (`grid-column: 1 / -1`, 4px top margin).
- **Sheets:** 20px/24px internal padding (16px at ≤640px), 1px rule border, 3px radius. Panel heads put the h1 at the left and a mono 12.5px status note plus up to one primary button at the right (Library places a quiet "Rescan" before "Fetch all missing"); the head wraps at ≤640px.
- **Spacing rhythm:** 4px base; observed steps 7, 8, 10, 12, 14, 16, 20, 24 and 56px, plus the fixed 68px ledger action gutter. Vertical rhythm inside sheets comes from the section head's 14px bottom margin and 13px row padding rather than a uniform stack.
- **Breakpoints:** 900px — overview collapses, gutters tighten to 16px. 640px — ticket drops to 56px and its type shrinks, h1 drops to 26px, sheet padding drops to 16px, figures and traveler go 2-up, settings rows stack, the folder-picker head wraps, figure dividers recompute, log Source column hides. The layout floor is a 390px phone, where all four tabs still fit on one row; the ceiling is the 1200px column.
- **Scrollbars:** thin, ink-tinted (10px, translucent ink thumb on a transparent track).

### Named Rules
**The Sheet-on-Board Rule.** Every block of content is a sheet (or the ticket strip, or the index row) sitting directly on the manila ground. Sheets never nest inside sheets and never float. Inside a sheet, rows are separated by hairlines — not by cards, gaps or boxes; the only ruled insets inside a sheet are the Route steps and the inline folder picker, both shaded-sheet rectangles that push content rather than overlay it.

**The Ruled Row Rule.** Like things are separated by 1px hairlines, with the first row unruled — the Library ledger's album summaries are the deliberate exception, each sitting one level in under its own hairline top; the heavier rule weight belongs to the sheet outline, input borders, the index-row underline and the frames of the figures strip.

## Elevation & Depth

The system is flat: no outer shadows, no gradients, no blur, no glow, no glass. Depth is tonal paper layering — manila ground (page), job sheet (content), shaded sheet (route steps), field paper (editable controls) — plus a rule-weight ladder for hierarchy: hairline row separators, 1px sheet and input borders, 2px stamp border and current-tab underline, 3px double rule at every section head. The only `box-shadow` in the build is an inset technique, not a lift: the active route stamp-box fills itself with accent ink via two inset shadows that leave a 2px gap of step paper, drawing a printed check-box. Overlap exists in two places — the sticky log table head and the ticket strip at the page edge — and both use opaque paper color so content slides under cleanly. The folder picker adds no third overlap: it is an in-flow Shaded Sheet panel inside the Settings row that pushes the rows beneath it down rather than floating over them.

### Shadow Vocabulary
- **Active stamp-box fill** (`box-shadow: inset 0 0 0 2px var(--sheet-2), inset 0 0 0 16px var(--accent)`): draws the active-state mark inside the 14px stamp-box on the Route traveler. Never used as elevation.

### Named Rules
**The Flat-Stock Rule.** No element carries an outer shadow. If two surfaces need separating, lighten the paper or add a rule — never lift the sheet.

## Shapes

Paper corners: 1px on the 14px stamp-box, 2px on route steps, the stamp and the focus ring, 3px on sheets, buttons and inputs. The 5px scrollbar thumb is the only larger radius and is a browser affordance, not a surface. Nothing is pill-shaped and nothing is sharp-cornered at sheet scale. Borders are straight and axis-aligned; the only rotation in the build is the VOID stamp at -4deg, which is what makes it read as stamped rather than boxed. The recurring silhouette is the rectangle under a top rule: a sheet opens with a 3px double rule over an uppercase head; a route step is a small ruled rectangle fronted by a 14px square stamp-box; a library ledger row is that same stamp-box ahead of a mono filename and a state word; the ticket is a full-bleed 64px bar. Form language: printed form stock, not UI chrome.

### Named Rules
**The Paper-Corner Rule.** Radii stay between 1px and 3px on every surface and control (the scrollbar thumb excepted). Pills, circles and radii above 4px are off-world.

**The One Tilt Rule.** Only the stamp mark rotates (-4deg). Steps, tabs, heads, figures and sheets remain axis-aligned.

## Components

**Global states.** `:focus-visible` is a 2px oxblood outline with 2px offset and 2px radius (fields use 1px offset plus an oxblood border). Selection is oxblood fill with sheet-colored text; the caret is oxblood.

### Buttons
- **Shape:** 3px radius, sentence case. Primary: 1px ink border, 10px 16px padding, Archivo Narrow 600 14px/1 with 0.02em tracking. Quiet: 1px rule border, Field Paper fill, 7px 10px padding, Archivo Narrow 600 13px/1 with 0.02em tracking (small variant 4px 8px at 12.5px).
- **Primary:** ink fill with sheet-colored text; the only filled control on the screen, one per view. "Run scan now" on Overview, "Fetch all missing" on Library, "Save changes" on Settings.
- **Quiet (secondary):** Field Paper fill, 1px rule border, Carbon Ink text; hover fills Shaded Sheet and deepens the border to Carbon Secondary over 150ms; focus uses the global outline; disabled drops to 50% opacity with a default cursor. Carries every secondary action: "Rescan" in the Library panel head, "Fetch missing" on artist and album summaries, "Fetch" in the track action gutter, "Browse…" in the Music folder row, and "Up" / "Use this folder" in the folder picker.
- **Hover / Focus:** primary hover deepens the fill one step (`button-primary-hover`), 150ms; focus uses the global outline. No shadow, no gradient.
- **Active / Disabled:** primary presses to `scale(0.98)` over 120ms; disabled drops to 50% opacity with a default cursor. The label changes in place to describe state ("Scan running", "Scan queued"), while a mono 12.5px status note beside the button (role `status`) reports outcomes and errors. Library's note and buttons follow the busy state (see Library ledger).

### Tabs (Navigation)
- **Style:** flat text buttons on the 46px ruled index row — background none, 2px transparent bottom border, Archivo Narrow 500 15px, Carbon Secondary at rest, 28px gap. No fill, no pill, no tab box.
- **Order:** four tabs — Overview, Library, Activity, Settings — sharing the same ruled row and 28px gap; all four fit at 390px without wrapping, and the current view is echoed in `location.hash`.
- **Current:** `aria-current="page"` gets Carbon Ink text, 600 weight, and a 2px oxblood underline overlapping the row rule.
- **Hover / Focus:** color deepens from Carbon Secondary to Carbon Ink over 150ms; focus uses the global outline.
- **Connection note:** the right end of the row holds a mono 12px Void Red "Reconnecting to the service…" that appears when the status poll fails.

### Job-ticket header
- **Shape:** full-bleed 64px strip (56px at ≤640px) in Header Carbon with Ink Paper text; no border.
- **Contents:** wordmark left (Archivo Narrow 600 19px/1), meta right in Courier Prime 12.5px at 82% Ink Paper — `lyrics-sync · TRL-<version>`, rewritten by the status poll; the shipped fallback reads `lyrics-sync · TRL-0.3.1`.
- **Behavior:** static, and the one dark surface in the world.

### Sheets & section heads
- **Corner Style:** 3px.
- **Background:** Job Sheet on the manila ground, 1px rule border, no shadow.
- **Section head:** an `<h2>` whose top edge is a 3px double ink rule, 8px padding above; Archivo Narrow 600 12.5px, 0.06em tracking, uppercase, Carbon Ink; 14px bottom margin.
- **Internal padding:** 20px/24px (16px at ≤640px); the log sheet uses zero padding and clips its scroll area.

### Route traveler (signature)
- **Shape:** a muted "Route" micro-label over a 4-column grid of steps, 8px gap (2 columns at ≤640px).
- **Step:** shaded-sheet rectangle, 1px rule border, 2px radius, 9px 10px padding; a 14×14px stamp-box at the left (1.5px ink border, 1px radius) with the Archivo Narrow 600 13.5px step name beside it; a mono 11.5px note spans the row beneath (minimum height 15px).
- **States:** waiting — empty stamp-box, note "waiting"; done — ink-filled stamp-box; active — oxblood border and a stamp-box drawn as accent ink with a 2px paper gap (inset-shadow technique); border and background transition over 180ms. Notes carry the only live text: "scanning the library", "N/M tracks" during download, and the receipt's finish time on Filed when done.
- **Behavior:** driven by the 2s status poll; the four steps never change names or order (Scan, Search, Stamp, Filed); nothing spins — the fill of the box and the mono note are the movement.

### Stamp marks
- **VOID stamp:** oxblood 2px border, 2px radius, 4px 10px padding, Archivo Narrow 600 15px uppercase at 0.12em, rotated -4deg, 12px top margin; appears under the traveler only when the last receipt was cancelled. It is the only tilted and only stamped-border element.
- **Stamp-box:** the 14px square repeated across the traveler and the Library ledger; it reads as a printed check-box, not an icon. In the ledger it fills with Carbon Ink for a synced track or a fully synced group and stays hollow otherwise.

### Receipt figures
- **Shape:** a four-column strip framed by 1px rules top and bottom, 12px vertical padding, hairline dividers between columns and none after the last.
- **Figure:** Courier Prime 700 30px/1 tabular numerals, -0.02em, Carbon Ink; label beneath in Archivo Narrow 500 12.5px, Pencil Grey. Four fixed slots: Succeeded, Failed, Examined, Artists.
- **Tone:** a nonzero Succeeded turns Inspection Green, a nonzero Failed turns Void Red; zero values stay ink. At ≤640px the strip becomes 2×2 with recomputed dividers.
- **Reuse:** the same strip carries the Library ledger's four counts — Tracks, Synced, Plain or incomplete, Missing — with a 4px top margin inside the Detected sheet. Tone follows the same rule: Synced turns Inspection Green when nonzero, Missing turns Void Red when nonzero, Tracks and Plain or incomplete stay ink, and every zero stays ink.

### Library ledger (Library)
- **Sheet:** the "Detected" sheet reuses the double-rule head, then a mono 13px sheet-note line `<music_dir> · scanned HH:MM`, the shared figures strip, and the ledger.
- **Artist row:** `<details class="lib-artist">` with a hairline top (first artist unruled). The summary holds a 14px stamp-box (8px right margin, aligned to the 14px name line), the artist name in Archivo Narrow 600 14px/1.35 Carbon Ink, the counts in Courier Prime 12px/1.35 Pencil Grey ("N tracks · M missing", dropping the missing clause when M is 0), and, only when M > 0, a small quiet "Fetch missing" button 12px after the counts.
- **Album row:** nested `<details class="lib-album">` indented 20px; its summary carries a hairline top and the album name in Archivo Narrow 600 13px/1.35 Carbon Secondary, with the same stamp-box, counts and optional "Fetch missing".
- **Track row:** `<ul class="lib-tracks">` indented 20px; each row is a 4-column grid `14px minmax(0, 1fr) auto 68px`, 8px column gap, 7px vertical padding, hairline top between rows — stamp-box, Courier Prime 13px/1.45 filename (breaks anywhere), right-aligned Courier Prime 12px/1.45 state word ("synced", "plain", "incomplete", "missing"; "missing" in oxblood), and a 68px right-aligned action gutter holding a small quiet "Fetch" button on missing rows only.
- **Stamp-box grammar:** filled Carbon Ink = synced (a track) or all tracks synced (an artist or album group); hollow otherwise. Oxblood never fills a ledger box.
- **Empty states:** a missing folder writes `Music folder not found: <path>. Pick a folder in Settings.` under the path note and hides the figures and ledger; zero tracks writes `No .mp3 or .flac tracks found under <path>.`; an unreachable service writes `Could not read the library from the service.` and resets the path note to "—". All three use the 13.5px Carbon Secondary empty style.
- **Busy behavior:** opening the tab or pressing "Rescan" sets the note to "Scanning the library…"; a queued fetch writes "Fetch requested (N tracks)" and an error writes the service message or "Could not queue the fetch". While any scan or fetch is running the note reads "A scan or fetch is running…" (when no request receipt is showing), "Rescan", "Fetch all missing", every "Fetch missing" and every "Fetch" disable to 50% opacity, and "Fetch all missing" also stays disabled when Missing is zero. When the work finishes the note clears and the library reloads itself.

### Service facts list
- **Style:** a `<dl>` of five facts (Music folder, Next run, Scan interval, Providers, Uptime), each a hairline-top row with 10px vertical padding; dt Archivo Narrow 500 12.5px Pencil Grey, dd Courier Prime 400 14px/1.45 Carbon Ink. Long paths break anywhere; "Next run" reads "after this scan" while a scan is busy or queued.

### Settings form (fields)
- **Rows:** hairline-separated rows, label block left and control right (1fr / 1.1fr, 24px column gap); label Archivo Narrow 600 14px, help Courier Prime 12px Pencil Grey, source Courier Prime 11.5px. Stacks to one column at ≤640px.
- **Source line:** "saved in console" in Oxblood versus "from environment" in Pencil Grey — color is the only difference.
- **Fields:** Field Paper fill, 1px rule border, 3px radius, 8px 10px padding, Courier Prime 14px/1.3; hover border deepens to Carbon Secondary; focus-visible adds a 2px oxblood outline at 1px offset and an oxblood border; checkboxes are 18px with `accent-color` oxblood; selects share the text-field shell.
- **Save behavior:** "Save changes" starts disabled and enables on first input; saving posts only the fields the operator touched, so untouched rows stay "from environment" after the server re-renders the rows. A successful save writes a mono status note ("Saved. Applies from the next cycle." in green; errors in red) and re-renders the rows from the server, marking a saved Music folder "saved in console" in oxblood.

### Folder picker (Settings · Music folder)
- **Trigger:** a quiet "Browse…" button beside the Music folder input toggles an inline, non-modal panel that spans the whole row (`grid-column: 1 / -1`, 4px top margin); it opens at the path currently in the input and lists that folder from the service. It is a ruled inset panel, not a dialog: Shaded Sheet fill, 1px rule border, 3px radius, 12px padding, no shadow, no overlay, no focus trap.
- **Head row:** the current path in Courier Prime 13px/1.4 (flexes, minimum 180px, breaks anywhere) with two small quiet buttons — "Up" (disabled at the browse root) and "Use this folder".
- **Meta line:** Courier Prime 12px/1.35 Pencil Grey — "N audio file(s) here" or "No audio files here", with " · list truncated" appended when the listing is cut.
- **Subfolder rows:** a hairline-separated list (first row unruled); each row is a full-width button — Courier Prime 13.5px/1.35 Carbon Ink name at the left, Courier Prime 12px Pencil Grey count at the right ("N tracks · M folders", either clause dropped at zero, or "empty"), 8px 4px padding, Shaded Sheet to Job Sheet hover over 150ms. "No subfolders" stands in when the list is empty.
- **Errors:** a single Void Red mono line (12.5px/1.4) replaces the panel contents ("Could not read this folder", the service message, or "Could not reach the service").
- **Choosing:** "Use this folder" writes the path into the input, closes the picker, marks the form dirty, enables "Save changes" and sets the mono form note "Folder chosen — save changes to apply." At ≤640px the panel follows the stacked row and keeps its full width.

### Activity log
- **Style:** full-width sheet with zero padding and clipped corners; the scroll area is capped at `min(70vh, 640px)` and focusable (`tabindex="0"`, labelled).
- **Header:** sticky `thead` in Job Sheet color; Archivo Narrow 600 12px uppercase at 0.05em, Pencil Grey, 1px rule underline; columns Time, Level, Source, Message.
- **Rows:** Courier Prime 13px/1.5, 8px 12px padding, hairline separators; timestamp and source in Pencil Grey; message pre-wrapped and anywhere-breaking. The Level column is bold and colored: DEBUG Pencil Grey (weight 400), INFO Carbon Secondary, WARNING Caution Ochre, ERROR/CRITICAL Void Red.
- **Behavior:** appends from `/api/logs?after=N` every 2s while Activity is visible, caps at 400 rows, and auto-scrolls only when the reader is within 48px of the bottom.

### Named Rules
**The Double-Rule Head Rule.** Every sheet opens with an `<h2>` section head whose top edge is a 3px double ink rule; no other rule in the system doubles.

**The Stamp-Box Rule.** Neither the Route traveler nor the Library ledger uses an icon, spinner or progress bar. A 14px stamp-box carries the state — empty for waiting or unsynced, ink-filled for done or synced, ringed and filled with oxblood for active — and the mono line beside or beneath it carries the only numbers.

**The Real-Figure Rule.** Receipt figures are verbatim counts from the last receipt, set in Courier Prime 700 30px tabular numerals; tone (green for nonzero succeeded, red for nonzero failed) applies only when the count is nonzero, and zero stays ink. The Library strip follows the same rule for Synced and Missing.

**The One Filled Button Rule.** Each view carries exactly one ink-filled primary button — Run scan now, Fetch all missing, Save changes. Every other action is a quiet button: Field Paper fill, 1px rule border, ink text. A second filled button on a view is a defect.

**The Ledger Rule.** The Library ledger prints one row per artist, album and track, and the state word owns the right-hand column: each track row is `14px / minmax(0, 1fr) / auto / 68px` — stamp-box, filename, state word justified to the end, action gutter — so state words stack in a clean right-aligned column ahead of the 68px gutter and only missing rows ever hold a button. Artist rows are hairline-separated with the first unruled; every album summary keeps its own hairline top because albums sit one level in at a 20px indent; track rows indent a further 20px. A filled stamp-box means synced (the track, or every track in the group); oxblood appears in the ledger only as the word "missing".

## Do's and Don'ts

### Do:
- **Do** keep every surface flat: tonal paper layers plus hairline/rule/double-rule separation, no outer shadows.
- **Do** open every sheet with an `<h2>` section head carrying the 3px double ink top rule, Archivo Narrow 600 12.5px uppercase at 0.06em, 14px bottom margin.
- **Do** run the two-hand type split — Archivo Narrow for names, Courier Prime for values, figures, timestamps and logs — with tabular numerals on every changing figure.
- **Do** keep oxblood to stamp-scale marks (current tab, active step, stamp, focus, selection, saved-source, the ledger's "missing" state word) and state inks to state only.
- **Do** keep radii at 1–3px and rotate nothing but the stamp (-4deg).
- **Do** separate rows inside sheets with 1px hairlines and leave the first row unruled; keep sheets directly on the manila ground with the 20px overview gap.
- **Do** encode traveler state in the stamp-box and a short mono note, and keep the four step names fixed: Scan, Search, Stamp, Filed.
- **Do** keep one ink-filled primary button per view and make every other action quiet — Field Paper fill, 1px rule border, 7px 10px padding (4px 8px small), Carbon Ink text; hover fills Shaded Sheet and deepens the border to Carbon Secondary.
- **Do** print the Library ledger with the 14px stamp-box first, a mono filename, the state word right-aligned, and a 68px action gutter; hairline-top every album summary and track row and leave the first artist unruled; fill the box with Carbon Ink for synced and leave it hollow otherwise, with "missing" in oxblood.
- **Do** keep the folder picker inline and non-modal inside the Settings row (Shaded Sheet inset, 1px rule, 3px radius, 12px padding, no shadow or overlay); show errors in void red mono, write "Folder chosen — save changes to apply." on choice, and post only the fields the operator touched so untouched rows stay "from environment".
- **Do** keep motion to 150–180ms color and border transitions on `cubic-bezier(0.22, 1, 0.36, 1)` plus the 120ms press scale, and disable all transitions under `prefers-reduced-motion`.
- **Do** keep the focus ring 2px oxblood at 2px offset (1px offset plus oxblood border on fields) and hold AA contrast: ink and ink-2 on any surface, muted only on sheet, shaded sheet or field.
- **Do** self-host any new font weight in `app/web/static/fonts/` with its woff2 and OFL text beside it; the CSP allows same-origin assets only.

### Don't:
- **Don't** add glow, gradients, blur, glass, drop shadows or floating cards — the dark glassy dashboard is the refused reference.
- **Don't** introduce a new hue; the palette is manila, paper and ink plus oxblood and the three state inks.
- **Don't** set figures, paths, timestamps or log lines in Archivo Narrow, or labels, tabs and heads in Courier Prime.
- **Don't** uppercase body copy, messages, buttons, tabs or empty states; uppercase belongs to section heads, the table head and the stamp.
- **Don't** put Pencil Grey directly on the manila ground; use Carbon Secondary there.
- **Don't** nest sheets or card-ify rows: rows are hairline-separated, never individually boxed or gapped.
- **Don't** use pills, circles, icon glyphs, spinners or progress bars; state lives in the stamp-box, the mono note or the stamp.
- **Don't** tint large areas with the accent or use state inks for decoration.
- **Don't** add a second filled primary button to a view, fill a ledger stamp-box with oxblood, or tint a ledger row.
- **Don't** turn the folder picker into a modal, overlay, focus trap or floating panel; it pushes the rows below it down.
- **Don't** add external requests, hosted fonts or raster assets; console assets are self-hosted and the page runs under `default-src 'self'`.







