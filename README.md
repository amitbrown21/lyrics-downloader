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

TrueNAS SCALE runs Docker; **CORE** (FreeBSD jails) cannot run this image.
The whole install is one Custom App compose block (24.10+ **Install via
YAML**).

### 1. Find paths and owner (TrueNAS Shell)

```bash
ls /mnt                                   # pool name, e.g. TruMedia
ls /mnt/TruMedia                          # datasets, e.g. Media
stat -c '%u:%g' /mnt/TruMedia/Media/Music # prints PUID:PGID, e.g. 3000:3000
```

Set `PUID`/`PGID` to the printed numbers so written `.lrc` files stay readable
and writable over SMB. The entrypoint drops supplementary groups, so `PGID`
must be the dataset's owning group.

Create one small dataset for the console's saved settings (for example
`lyrics-data` in the same pool) and give it to the same uid/gid:

```bash
chown 3000:3000 /mnt/TruMedia/lyrics-data
```

Without this `chown`, **Settings → Save changes** fails with
`[Errno 13] Permission denied: '/data/settings.json.tmp'`. The scan and `.lrc`
writing are unaffected — `/data` only holds console-saved settings.

### 2. Install via YAML

**Apps → Discover Apps → Custom App**. Application Name: `truenas-lyrics`.
Choose **Install via YAML** and paste the block below, replacing the two
`/mnt/TruMedia/...` paths and `PUID`/`PGID` with your values from step 1
(commented variant: [docker-compose.example.yml](docker-compose.example.yml)):

```yaml
x-portals:
  - host: 0.0.0.0
    name: Web UI
    path: /
    port: 8080
    scheme: http

services:
  lyrics:
    image: ghcr.io/amitbrown21/truenas-lyrics-downloader:latest
    restart: unless-stopped
    stop_grace_period: 30s
    environment:
      MUSIC_DIR: /music
      INTERVAL_HOURS: "24"
      PUID: "3000"
      PGID: "3000"
      CONCURRENCY: "1"            # 1 = one lookup at a time; 4 = default (faster)
      WEB_UI: "1"
      WEB_UI_BROWSE_ROOT: /music  # bounds the folder picker in Settings
      WEB_UI_TOKEN: ""            # optional console password
    ports:
      - "8080:8080"               # host:container; change the left number only
    volumes:
      - /mnt/TruMedia/Media/Music:/music
      - /mnt/TruMedia/lyrics-data:/data
```

Click **Save / Install**. Do not set `container_name`: TrueNAS names containers
itself (`ix-<app>-<service>-1`). The app starts **Running** within seconds
(v0.3.1+ healthcheck) and begins the first scan immediately; the log (app →
Workloads → container → Logs) shows `Downloading... N/M` and per-track
`saved [Lrclib/synced]` / `failed (not found)` lines.

### 3. Open the console

The app card shows a **Web UI** button (from `x-portals`). Without the button,
open `http://<NAS-IP>:<host-port>/` directly — for the YAML above,
`http://10.100.102.10:8080/`.

- Use `http://`, never `https://`. The console is plain HTTP; a browser that
  upgrades to HTTPS shows `SSL_ERROR_RX_RECORD_TOO_LONG`.
- Set `WEB_UI_TOKEN` to require a login (any user name, the token as password).
- First visit: the **Library** tab lists every track with its lyric state
  (`synced`, `plain`, `incomplete`, `missing`) while the scan fills it in.
  **Settings → Music folder → Browse…** picks a folder inside
  `WEB_UI_BROWSE_ROOT`.

### Web UI button (`x-portals`)

`x-portals` is a TrueNAS-only metadata block; Docker Compose ignores `x-` keys,
so it is safe in any compose file. TrueNAS parses it from the app's compose
file, stores the result as `portals` in its app metadata, and renders the card
button from that.

| Field | Value |
|---|---|
| `host` | `0.0.0.0` — TrueNAS swaps in the NAS IP when the app is queried |
| `name` | Button label (e.g. `Web UI`) |
| `path` | Appended after the port (`/` is fine) |
| `port` | The **host** port — the left half of `"8080:8080"` |
| `scheme` | `http` — the console does not speak TLS |

`name`, `scheme`, `host` and `port` are required by the schema; `path` is
optional.

**TrueNAS 25.04 quirk:** portal metadata is computed on app **install** and on
**catalog** app edits; custom-app edits skip it (`plugins/apps/crud.py`:
`if app['custom_app'] is False: update_app_metadata_for_portals(...)`). A
custom app installed *without* `x-portals` never gains the button from a later
YAML edit, and validation failures are swallowed silently. Fix: delete and
reinstall the app with `x-portals` present, or patch the two metadata files:

```bash
python3 - <<'PY'
import yaml
p = '/mnt/.ix-apps/app_configs/truenas-lyrics/metadata.yaml'
d = yaml.safe_load(open(p)); d['portals'] = {'Web UI': 'http://0.0.0.0:8080/'}
open(p, 'w').write(yaml.safe_dump(d))
c = '/mnt/.ix-apps/metadata.yaml'
m = yaml.safe_load(open(c)) or {}; m['truenas-lyrics'] = d
open(c, 'w').write(yaml.safe_dump(m))
PY
```

The portal value is `scheme://host[:port][path]`; keep `0.0.0.0` so TrueNAS
substitutes the NAS IP (port 80/443 are dropped from the URL by the
normalizer). Verify with:

```bash
midclt call app.query '[["name","=","truenas-lyrics"]]' | python3 -c "import sys,json; print(json.load(sys.stdin)[0]['portals'])"
```

The patch survives later edits (`app.metadata.generate` copies from the
per-app file) and survives a reinstall (portals are recomputed from the YAML).
### Changing ports

The console listens on container port 8080. To publish it on another host
port, change **two** places and keep the container side at 8080:

```yaml
    ports:
      - "8090:8080"      # host:container
...
x-portals:
  - host: 0.0.0.0
    name: Web UI
    path: /
    port: 8090           # must equal the host port above
    scheme: http
```

The console then lives at `http://<NAS-IP>:8090/`, and the **Web UI** button
follows. If TrueNAS says the port is already in use, pick another (`8099`,
`8123`, ...) in both places. `WEB_UI_PORT` changes only the port inside the
container and does not need to move. Editing an existing app on TrueNAS 25.04
does not refresh the button's port — re-apply the metadata patch above with
the new port, or reinstall.

### App status and the healthcheck

The card reads **Running** once Docker reports the container healthy. Since
v0.3.1 the probe passes from its first run, including while the first backfill
is in flight. On older images the card can sit on **Deploying** for the whole
first scan: Docker health stays `starting` until `/tmp/last_run.json` exists,
and TrueNAS maps that to Deploying. Use `:latest` or `v0.3.1`+.

`CONCURRENCY: "1"` is the slow, polite setting: about 1 second per track, so
roughly 1.5 hours for a 5,500-track first backfill. The default `4` finishes
the same pass in ~25 minutes. Later cycles only check new tracks, so they stay
fast either way.

### Networking

The app needs **outbound internet** to reach the lyric providers. No inbound
port is used unless `WEB_UI=1`. The image is public on GHCR; a
`denied`/`unauthorized` pull means the package is not public (repo → Packages →
package settings).

### Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Card stuck on **Deploying** | Pre-v0.3.1 image; Docker health `starting` until the first cycle ends | Use `:latest` or `v0.3.1`+ |
| `http://<nas>:<port>` unreachable | `WEB_UI` not `1`, or port not published | `WEB_UI: "1"` + a `ports` mapping |
| `SSL_ERROR_RX_RECORD_TOO_LONG` | Browser tried `https://` on a plain-HTTP console | Open `http://<nas>:<port>/` |
| Settings: `[Errno 13] Permission denied: '/data/settings.json.tmp'` | `/data` dataset owned by root, container runs as `PUID` | `chown <PUID>:<PGID> <data path>` |
| Library shows 0 tracks, picker empty | Music dataset not mounted at `/music` | Fix the `volumes:` line (only `.mp3`/`.flac` are scanned) |
| No **Web UI** button | `x-portals` absent at install, or the 25.04 edit quirk | See **Web UI button (`x-portals`)** |

### Tuning and one-shot runs

To change scan frequency, edit `INTERVAL_HOURS` and save the app (or use the
console's Settings, which persist in `/data/settings.json` and win over the
environment from the next cycle). `RUN_ONCE=1` is for one-shot runs (CLI or
external cron): the container exits 0 after one cycle and under a restart
policy would restart and re-scan. `docker stop`/TrueNAS stop ends the container
within seconds while it sleeps between cycles; an in-flight provider lookup
delays exit until it completes (up to the 120 s provider timeout) unless the
30 s stop grace period kills the container first.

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
