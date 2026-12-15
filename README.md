# TrueNAS Lyrics Downloader

A headless Docker app that periodically scans a music folder and downloads
synced (`.lrc`) lyrics for every track missing them. Built on the headless
core of [amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(vendored — see [UPSTREAM.md](UPSTREAM.md)).

- Saves `Track Name.lrc` next to each audio file (same name, `.lrc` extension)
- Synced lyrics first (Lrclib, Musixmatch, Megalobiz, NetEase)
- Scans only what is missing; tracks that already have lyrics are left alone
- Runs forever on an interval, or once (`RUN_ONCE=1`) for testing/cron
- Optional web console (`WEB_UI=1`): status, library view with per-track lyric states, music-folder picker, live log, settings, fetch missing lyrics on demand
- Writes files as `PUID:PGID` so they stay readable over SMB
- Multi-arch image published to GHCR (amd64 + arm64)

## How it works

Each cycle: walk `MUSIC_DIR` for `.mp3`/`.flac` files → find those with no
sibling `.lrc` → fetch lyrics through `syncedlyrics` (several tracks in
parallel) → write the `.lrc` beside the track → log a summary and update
`/tmp/last_run.json` (used by the healthcheck) → sleep `INTERVAL_HOURS`.

The image starts as root only long enough for the entrypoint to drop to
`PUID:PGID`, then `exec`s the app as that user. The first cycle runs
immediately on start; the healthcheck reports healthy from its first probe
(no receipt yet while the first backfill runs — TrueNAS shows an app as
Deploying while container health is `starting`), and after a cycle has
completed it stays healthy while the last completed cycle is newer than
max(48 hours, 2 × `INTERVAL_HOURS`).

## Environment variables

| Variable             | Default                                  | Description                                            |
|----------------------|------------------------------------------|--------------------------------------------------------|
| `MUSIC_DIR`          | `/music`                                 | Music library to scan (bind-mount your dataset here)   |
| `INTERVAL_HOURS`     | `24`                                     | Hours between cycles (`0.5` = 30 min; `0` = run once)  |
| `RUN_ONCE`           | `0`                                      | `1` = run a single cycle and exit                      |
| `PUID` / `PGID`      | `1000` / `1000`                          | UID/GID used to write files (must own the music dir; `0`/`0` keeps root; ignored if the container is not started as root) |
| `PROVIDERS`          | `Lrclib,Musixmatch,Megalobiz,NetEase`    | Comma list, order = priority (unknown names are dropped) |
| `ALLOW_PLAIN_FALLBACK` | `0`                                    | `1` = allow plain-text lyrics when no synced result exists (provider-dependent) |
| `UPGRADE_PLAIN`      | `0`                                      | `1` = also re-check tracks whose `.lrc` is plain (untimed) and replace it with synced when found |
| `LANG`               | `en`                                     | Preferred lyrics language code                          |
| `CONCURRENCY`        | `4`                                      | Parallel lookups (1–16)                                |
| `STRIP_CJK`          | `1`                                      | Remove CJK lines from results                          |
| `REJECT_NON_ASCII`   | `1`                                      | Reject mostly-non-ASCII results                        |
| `LOG_LEVEL`          | `INFO`                                   | `DEBUG` shows per-lookup chatter                       |
| `LAST_RUN_FILE`      | `/tmp/last_run.json`                     | Last-cycle receipt (healthcheck reads the same path)   |
| `WEB_UI`             | `0`                                      | `1` = serve the operator console on `WEB_UI_PORT`      |
| `WEB_UI_PORT`        | `8080`                                   | Console port inside the container                      |
| `WEB_UI_HOST`        | `0.0.0.0`                                | Console bind address inside the container              |
| `WEB_UI_TOKEN`       | *(empty)*                                | If set, the console asks for this password (Basic auth, any user name) |
| `SETTINGS_FILE`      | `/data/settings.json`                    | Where console-saved settings persist                   |
| `WEB_UI_BROWSE_ROOT` | `/`                                      | Folder the console's folder picker may browse          |

CLI overrides (pass them after the image name: `docker run … image -m app --once`):
`--once`, `--interval HOURS`, `--music-dir PATH`.

## Web console (opt-in)

Set `WEB_UI=1` and publish the container port (e.g. `-p 8080:8080`, or in
TrueNAS: a port forward 8080 → 8080 on the app) to get an operator console
served by the same container at `http://<nas>:8080/`:

- **Overview** — the last cycle's receipt (finished time, succeeded, failed,
  examined, artists), the route strip for the cycle in flight (Scan, Search,
  Stamp, Filed), next run, music folder, providers, uptime, version, and a
  **Run scan now** button.
- **Library** — every detected track under `MUSIC_DIR`, grouped Artist →
  Album, with its lyric state (`synced`, `plain`, `incomplete`, `missing`)
  and counts (Tracks, Synced, Plain or incomplete, Missing). **Fetch missing**
  buttons at artist, album and track level — or **Fetch all missing** — queue
  a targeted fetch that runs before the next cycle without replacing the
  last-cycle receipt; the view reloads when the work finishes.
- **Activity** — the most recent log lines this process wrote (Level, Source,
  Message), updated every 2 seconds.
- **Settings** — the ten editable settings as a form. Each row shows whether
  the value is **saved in console** or **from environment**; saving writes
  `SETTINGS_FILE` and the change applies from the next cycle (no restart).
  Saved values win over environment variables; the environment stays the
  install-time default. The Music folder row has a **Browse…** inline folder
  picker (bounded by `WEB_UI_BROWSE_ROOT`) that fills the path for you. Only
  the fields you touched are saved. `PUID`/`PGID`, the port and the token are
  not editable here.
- **Access control** — with `WEB_UI_TOKEN` set, every page and API call asks
  for the password (any user name; the password is the token). Without it the
  console is open to whoever can reach the port — keep it on your LAN.
- **Persistence** — saved settings live in `/data/settings.json` inside the
  container. Mount a host path to `/data` to keep them across app updates;
  otherwise they are lost when the container is recreated.
- The console makes no external network requests (fonts are bundled, CSP is
  `default-src 'self'`) and listens only when `WEB_UI=1`.

## Deploying on TrueNAS SCALE

Requires TrueNAS SCALE (Docker/containers). TrueNAS **CORE** (FreeBSD jails)
cannot run Docker images.

1. **Find the music dataset owner.** In the TrueNAS shell run
   `stat -c '%u:%g' /mnt/tank/music` (replace `tank` with your pool name) —
   it prints the numeric `uid:gid` that owns the dataset. You will set
   `PUID`/`PGID` to these values so written `.lrc` files stay readable over
   SMB. The entrypoint drops supplementary groups, so `PGID` must be the
   dataset's owning group.
2. **Apps → Discover Apps → Custom App** (24.10+; older SCALE: "Launch Docker
   Image"). Set:
   - **Image repository:** `ghcr.io/amitbrown21/truenas-lyrics-downloader`
   - **Image tag:** `latest` (if your version has a single image field, enter
     `ghcr.io/amitbrown21/truenas-lyrics-downloader:latest`)
   - **Container Environment Variables:** add the variables from the table
     above. (24.10+'s "Custom App" screen also accepts compose YAML — see
     [docker-compose.example.yml](docker-compose.example.yml).) For the web
     console add `WEB_UI=1` and publish port 8080 (see **Web console**).
   - **Storage:** add a **Host Path** volume: host `/mnt/tank/music` →
     container `/music` (replace `tank` with your pool name). The dataset
     must be writable by `PUID`.
   - **Resources:** limit memory to 256 MB (don't go lower); 1 CPU is plenty.
   - Enable **Auto-start** once verified.
3. **First run:** start the app with the normal periodic settings
   (`RUN_ONCE=0`, `INTERVAL_HOURS=24`) — the first scan runs immediately.
   Open the app's **Logs** (app → Workloads → container → Logs on 24.10+, or
   `docker logs <container-name>`). You should see
   `scan found N track(s) missing lyrics` and per-track results. Check that
   `.lrc` files appear next to the tracks and are owned by your SMB user.
4. **Tuning:** to change the scan frequency, edit `INTERVAL_HOURS` and restart
   the app. `RUN_ONCE=1` is for one-shot runs (CLI or external cron): the
   container exits with code 0 after one cycle — under a restart policy it
   would restart and re-scan. `docker stop`/TrueNAS stop ends the container
   within seconds while it is sleeping between cycles; if a provider lookup is
   in flight the exit waits for it (up to the 120 s provider timeout) unless
   Docker's stop grace period kills the container sooner.

The app needs **outbound internet** to reach the lyric providers — no
inbound ports are used unless you enable the optional web console
(`WEB_UI=1`, port `WEB_UI_PORT`). The image is public on GHCR; a
`denied`/`unauthorized` pull means the package is not public
(repo → Packages → package settings).

## Updating

Images published by the [GitHub Actions workflow](.github/workflows/ci.yml):

- `ghcr.io/amitbrown21/truenas-lyrics-downloader:latest` — rebuilt on every push to `main`
- `ghcr.io/amitbrown21/truenas-lyrics-downloader:vX.Y.Z` — immutable release tags
- `ghcr.io/amitbrown21/truenas-lyrics-downloader:sha-<commit>` — per-commit builds

In TrueNAS: edit the app, update the image tag, Save. Pin to a `vX.Y.Z` tag
if you prefer updates you control. To update a running app to the newest
`:latest`, re-pull (`docker compose pull` or TrueNAS's image update action).

## Limitations (inherited from the upstream engine)

- Only `.mp3` and `.flac` files are scanned.
- Artist/album detection assumes the `Artist/Album/Track.ext` layout; a flat
  folder still works for *finding* tracks, but artist-based queries degrade.
- Plain `.txt` lyric files are not treated as existing lyrics — such tracks
  are re-fetched (saved as `.lrc`).
- A `.lrc` classified as incomplete (fewer than 6 lyric lines) is skipped, not re-fetched.
- With `UPGRADE_PLAIN=1`, plain-lyric tracks are re-queried every cycle.
- Providers are third-party services; some tracks will simply not be found.
  Genius returns plain text only, so the engine's synced-provider probe drops
  it (`Providers not answering: Genius` — only if you add `Genius` to
  `PROVIDERS`). `ALLOW_PLAIN_FALLBACK` therefore rarely changes anything.
- Interrupted writes are not rolled back: a `.lrc` left half-written is
  treated as present on later runs.

## Development

Requires Python 3.10+ and Docker.

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests --ignore=tests/upstream -v     # unit tests
PYTHONPATH=. python tests/upstream/test_library.py     # upstream self-check (prints ok)
PYTHONPATH=. python tests/upstream/test_downloader.py  # upstream self-check (prints ok)
docker build -t truenas-lyrics-downloader:dev .
WEB_UI=1 python -m app   # console at http://localhost:8080
```

The vendored upstream self-checks are plain scripts (not pytest modules) and
must be run from the repo root with the repo root on `PYTHONPATH`.

## Attribution

Lyrics engine vendored from
[amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(MIT) at commit `ac72ca318e43a264978206395247ca5703f63788` — see
[UPSTREAM.md](UPSTREAM.md).
