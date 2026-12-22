# Lyrics Downloader

Scans a music folder and writes synced `.lrc` lyrics next to every `.mp3` and
`.flac` that doesn't have them yet. Runs on a schedule, or once. Has a small
web console for progress, per-track state and manual fetches.

The download engine is vendored from
[amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(MIT) — see [UPSTREAM.md](UPSTREAM.md).

## How it runs

Every `INTERVAL_HOURS` the app walks `MUSIC_DIR`, skips tracks that already
have a sibling `.lrc`, looks the rest up through `syncedlyrics` (Lrclib,
Musixmatch, Megalobiz, NetEase, in that order), writes `Track Name.lrc` beside
the audio file, updates `/tmp/last_run.json`, then sleeps until the next run.
The first run starts right away.

The container starts as root, drops to `PUID:PGID`, then runs the app as that
user. If the container was not started as root, `PUID`/`PGID` are ignored and
files get the container user's ownership.

## Docker

```yaml
services:
  lyrics:
    image: ghcr.io/amitbrown21/lyrics-downloader:latest
    restart: unless-stopped
    environment:
      MUSIC_DIR: /music
      PUID: "1000"
      PGID: "1000"
      INTERVAL_HOURS: "24"
      WEB_UI: "1"
    ports:
      - "8080:8080"
    volumes:
      - /mnt/tank/music:/music
      - /mnt/tank/apps/lyrics-data:/data
```

[docker-compose.example.yml](docker-compose.example.yml) lists every variable
with a comment.

## Environment

| Variable | Default | Description |
|---|---|---|
| `MUSIC_DIR` | `/music` | Music library to scan |
| `INTERVAL_HOURS` | `24` | Hours between cycles (`0.5` = 30 min, `0` = run once) |
| `RUN_ONCE` | `0` | `1` = one cycle, then exit |
| `PUID` / `PGID` | `1000` / `1000` | User/group that writes the `.lrc` files |
| `PROVIDERS` | `Lrclib,Musixmatch,Megalobiz,NetEase` | Comma list, order = priority |
| `ALLOW_PLAIN_FALLBACK` | `0` | `1` = accept untimed lyrics if no synced result exists |
| `UPGRADE_PLAIN` | `0` | `1` = re-check plain `.lrc` files each cycle, replace with synced |
| `LANG` | `en` | Lyrics language code passed to the providers |
| `CONCURRENCY` | `4` | Parallel lookups (1–16) |
| `STRIP_CJK` | `1` | Remove CJK lines from results |
| `REJECT_NON_ASCII` | `1` | Reject results that are mostly non-ASCII |
| `LOG_LEVEL` | `INFO` | `DEBUG` logs every lookup |
| `LAST_RUN_FILE` | `/tmp/last_run.json` | Receipt of the last completed cycle (also read by the healthcheck) |
| `WEB_UI` | `0` | `1` = serve the console on `WEB_UI_PORT` |
| `WEB_UI_PORT` | `8080` | Console port inside the container |
| `WEB_UI_TOKEN` | *(empty)* | Console password (basic auth, any user name) |
| `SETTINGS_FILE` | `/data/settings.json` | Where console-saved settings live |
| `WEB_UI_BROWSE_ROOT` | `/` | Folder the console's folder picker may browse |

CLI overrides after the image name: `--once`, `--interval HOURS`,
`--music-dir PATH`.

## Web console

With `WEB_UI=1` the container serves a console on `http://<host>:<port>/`:

- **Overview** — last cycle receipt, the cycle in flight, next run, version.
- **Library** — every track with its lyric state (`synced`, `plain`,
  `incomplete`, `missing`); fetch buttons per track, album, artist, or all
  missing.
- **Activity** — the recent log lines, refreshed every 2 seconds.
- **Settings** — the ten scan settings as a form. Values saved here go to
  `SETTINGS_FILE` and override the environment from the next cycle. The Music
  folder row has a **Browse…** picker bounded by `WEB_UI_BROWSE_ROOT`.

Set `WEB_UI_TOKEN` if the console is reachable by more than you. Without it,
anyone who can reach the port sees the console.

## TrueNAS SCALE

Use the community app (`Apps → Discover Apps → Custom App` until the catalog
entry is merged), or paste the services block from
[docker-compose.example.yml](docker-compose.example.yml) into **Install via
YAML**. Map a host path to `/music` and, optionally, a dataset to `/data`.
Set the User ID and Group ID to the owner of the music dataset. Open
`http://<nas>:<port>/` in a browser; no TLS.

The app needs outbound internet to reach the lyric providers. No inbound port
is used unless `WEB_UI=1`.

## Limitations

- Only `.mp3` and `.flac` files are scanned.
- Best results need the `Artist/Album/Track.ext` layout.
- Existing `.txt` lyric files are ignored; a `.lrc` is written instead.
- A `.lrc` with fewer than 6 lyric lines counts as incomplete and is skipped.
- Providers are third-party; some tracks simply won't be found.
- Interrupted writes are not rolled back.

## Development

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests --ignore=tests/upstream -v
PYTHONPATH=. python tests/upstream/test_library.py
PYTHONPATH=. python tests/upstream/test_downloader.py
docker build -t lyrics-downloader:dev .
WEB_UI=1 python -m app    # console at http://localhost:8080
```

## Images

`.github/workflows/ci.yml` publishes on every push to `main` and on `v*` tags:

- `ghcr.io/amitbrown21/lyrics-downloader:latest`
- `ghcr.io/amitbrown21/lyrics-downloader:vX.Y.Z`
- `ghcr.io/amitbrown21/lyrics-downloader:sha-<commit>`
