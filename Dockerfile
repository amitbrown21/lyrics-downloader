# syntax=docker/dockerfile:1
FROM python:3.12-slim

LABEL org.opencontainers.image.title="truenas-lyrics-downloader" \
      org.opencontainers.image.description="Periodically adds synced .lrc lyrics to a music library (headless, TrueNAS-friendly)"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    MUSIC_DIR=/music \
    INTERVAL_HOURS=24 \
    PUID=1000 \
    PGID=1000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY lyricsdl/ lyricsdl/
COPY app/ app/

RUN mkdir -p /music

# Console port (only listens when WEB_UI=1).
EXPOSE 8080

# Healthy from the first probe, so the container (and the TrueNAS app card,
# which shows "Deploying" while container health is "starting") reports a
# running app while the first backfill is still in flight: no receipt yet
# means healthy. Once a cycle has completed, healthy means the receipt is
# newer than max(48h, 2x the configured interval). Reads the same
# LAST_RUN_FILE/INTERVAL_HOURS the app itself uses (see app/main.py
# DEFAULT_LAST_RUN_FILE).
HEALTHCHECK --interval=10m --timeout=10s --start-period=20s --start-interval=5s \
    CMD python -c "import os,time; p=os.environ.get('LAST_RUN_FILE') or '/tmp/last_run.json'; v=os.environ.get('INTERVAL_HOURS') or '24'; h=float(v) if v.replace('.','',1).isdigit() else 24.0; w=max(172800, 2*max(h,1.0)*3600); exit(0 if not os.path.exists(p) or time.time()-os.path.getmtime(p)<w else 1)"

ENTRYPOINT ["python", "/app/app/entrypoint.py"]
CMD ["-m", "app"]
