# Product

<!-- impeccable:product-schema 1 -->

> Evidence rule for this file: facts marked `[inferred]` come from the owner's
> brief ("web ui to change settings, see logs and other options") and from this
> repository. The owner said "do it" when asked to proceed, so no interview
> round was run; confirm or correct the inferred lines when convenient.

## Platform

web

## Stack

delegated: the existing Python service; the web console is served by the same
container using the standard library HTTP server, server-rendered HTML and
vanilla JavaScript, with no new runtime web framework and no build step.
[inferred — the owner said "do it" without choosing a stack]

## Users

[inferred] The owner-admin of a TrueNAS SCALE NAS that runs this app, and
occasionally a household member with access to the same LAN. They installed
the container once from environment variables and now open the console on a
laptop or phone to answer three questions in seconds: is the service working,
what did the last scan do, and what will it do next — and to change a setting
without editing the app's environment variables and redeploying.

## Product Purpose

[inferred] The product is a headless Docker app that periodically adds synced
(`.lrc`) lyrics to every track in a music library that is missing them. The
web console is its operator surface inside the same container: status, recent
activity, and settings. Success means the owner can confirm the service is
healthy and adjust how it runs without leaving the browser or reading raw
container logs.

## Positioning

[inferred] It runs next to the music library on the NAS itself, with no
external service, no account and no database; the engine stays
environment-configured and the console is an opt-in surface on the same single
container image. A neighbouring product could not truthfully copy "installs as
one container from env vars and later exposes its own small console".

## Operating Context

- [inferred] Opened occasionally on the NAS LAN (laptop, or phone over the
  same network), often right after adding new albums or after an update.
- [inferred] The service loops on its own schedule; the console is opened
  between cycles or while one is running.
- [inferred] Settings are changed in the console and take effect on the next
  cycle; environment variables remain the install-time defaults.
- [inferred] The console is opt-in (`WEB_UI=1`) and binds an explicitly
  published port; it is never required for the service to work.
- [inferred] Log output lives in a small in-memory ring buffer fed by the same
  logger that writes container logs; the receipt of the last cycle is the
  source of truth for "last run".

## Capabilities and Constraints

- [inferred] Status: last completed cycle (time, succeeded, failed, total,
  cancelled, artists), next scheduled run, current cycle phase and progress,
  service uptime and version.
- [inferred] Activity: the most recent log lines, including severity and which
  logger emitted them.
- [inferred] Settings: view the effective settings with where each value comes
  from (saved in console vs environment default), edit them, validate, save;
  a saved value persists in a small JSON file and survives container restarts
  when that file sits on a mounted path.
- [inferred] Library: every detected track grouped Artist → Album with its
  lyric state (synced, plain, incomplete, missing) and counts, plus actions
  to fetch missing lyrics for an artist, an album, a single track or the
  whole library (queued on the worker, run before the next cycle).
- [inferred] Folder picker: browse folders under a configurable root to
  pick the music folder from the console instead of typing its path.
- [inferred] Actions: trigger a scan now, without waiting for the schedule;
  queue lyric fetches for missing tracks from the Library view.
- [inferred] Security: binding is opt-in; an optional access token can protect
  every page and API call; no secret is ever rendered back to the page.
- Constraint: only two audio formats (`.mp3`, `.flac`) and an
  `Artist/Album/Track` layout are understood by the engine; the UI must not
  imply other formats are scanned.
- Constraint: the console adds no external network requests, no hosted fonts
  or scripts, and no build toolchain.
- Constraint: the console is read-mostly; the only mutating actions are
  saving settings, starting a scan, and fetching lyrics for selected tracks
  (which writes `.lrc` files into the music folder).
- Undecided: multi-user accounts, theme switching, editing `PUID`/`PGID` or
  the listen address from the console.

## Brand Commitments

[inferred] Keep the existing repository/product name "TrueNAS Lyrics
Downloader". No logo file, brand color or typeface exists; the upstream
project's visual theme ("The Crate") belongs to the desktop app that is not
shipped here and is not binding on the console.

## Evidence on Hand

Real material the console can show verbatim: the last-run receipt written by
`app/runner.py` (`finished_at_utc`, `succeeded`, `failed`, `total`,
`cancelled`, `artists`), the engine's own log lines (search, provider attempts,
per-track outcomes), the music folder itself (the Library view reports each
track's `.lrc` state as analyzed by the engine; the folder picker lists
subfolders with direct audio counts), and the environment variable reference
in `README.md`. There are no users, testimonials, benchmarks or pricing;
future work must not fabricate any.

## Product Principles

1. Answer "is it working, what did it just do, what happens next" at a glance
   before anything else on the screen.
2. Every value shown is real: verbatim from the receipt, the logger, or the
   effective settings — never invented or rounded for looks.
3. Settings show their true source (saved vs environment default) and saving
   never silently drops a value.
4. The console is an operator tool on a home LAN: quiet, dense, readable on a
   phone, with no marketing voice and no decoration for its own sake.
5. Opt-in and safe by default: nothing listens unless enabled, a token can
   guard everything, and a mutating action says what it will do.

## Accessibility & Inclusion

[inferred] Baseline for an operator tool: keyboard-operable controls with a
visible focus ring, WCAG AA text contrast on both text roles, and a layout
that works from a 390px phone to a desktop browser.
