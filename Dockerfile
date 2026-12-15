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

# Healthy while the last completed cycle is newer than 48 hours (2x the
# default interval). Raise this window if you set INTERVAL_HOURS > 48.
HEALTHCHECK --interval=10m --timeout=10s --start-period=5m \
    CMD python -c "import os,time; p='/tmp/last_run.json'; exit(0 if os.path.exists(p) and time.time()-os.path.getmtime(p)<172800 else 1)"

ENTRYPOINT ["python", "/app/app/entrypoint.py"]
CMD ["-m", "app"]
