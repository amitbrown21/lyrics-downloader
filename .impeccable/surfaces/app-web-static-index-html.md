---
version: 1
slug: "app-web-static-index-html"
primary_target: "app/web/static/index.html"
related_targets: []
---

# Console surface brief - web operator console (v0.2)

- Scope: the `/` console of the truenas-lyrics-downloader container (Overview, Activity, Settings).
- Visitor mode: Operate - the owner-admin checks health, reads the last cycle, tails logs, edits settings.
- Audience and job: NAS owner-admin on the home LAN; answer "is it working, what did it do, what happens next" in seconds; change a setting without editing env vars.
- Content and proof: last-run receipt (finished_at_utc, succeeded, failed, total, cancelled, artists), live log lines, effective settings with their source (saved vs environment default), uptime, version, current cycle phase and progress.
- Constraints: stdlib server only, no external network requests from the page, no hosted fonts or scripts, no build step, runs as PUID:PGID, opt-in via WEB_UI, optional token; claims limited to .mp3/.flac and Artist/Album layout.

## Direction contract

THESIS: The console is a pressing plant's mastering job jacket - ruled manila stock, carbon-ink type, stamped state marks. It refuses the dark glassy monitoring dashboard: no glow, no hue gradient, no floating cards; a working form sheet that happens to be live.

OWN-WORLD: Warm manila board ground with carbon-black ink and one oxblood stamp-ink accent, plus state inks (inspection green, VOID red). Hairline rules, double-rule section heads, fixed-field rows like a printed job sheet. Type: condensed grotesque (Archivo Narrow) for headings and field labels; Courier Prime for figures, receipts, timestamps and log lines. Radii 0 to 4px: paper corners, not pills.

STORY: The owner opens one sheet and reads the jacket: the last cycle stamped and filed, the route traveler showing where the run stands, then the activity log and the settings sheet as ruled forms.

FIRST VIEWPORT: A 64px job-ticket header strip with the product wordmark left and the service identity plus matrix code (version) right. Below it a ruled index row with the standard tabs (Overview, Activity, Settings). The Overview sheet: left two thirds is the Last cycle receipt block with tabular figures and the Route traveler strip (Scan, Search, Stamp, Filed) as the signature move with ink stamps and times; right third is Service facts (music folder, next run, uptime, providers). An ink-filled "Run scan now" primary button sits at the top right of the sheet.

FORM: Mastering job jacket - candidate 4 of 7 on the grounded list; seed key 5cce4987.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
