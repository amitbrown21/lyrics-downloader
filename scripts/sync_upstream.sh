#!/bin/sh
# Refresh the vendored lyricsdl core from the upstream repo at the pinned SHA.
set -eu

UPSTREAM_REPO="amitbrown21/synced-lyrics-downloader"
UPSTREAM_SHA="${UPSTREAM_SHA:-$(sed -n 's/^- Pinned commit: `\(.*\)`$/\1/p' UPSTREAM.md)}"
BASE="https://raw.githubusercontent.com/$UPSTREAM_REPO/$UPSTREAM_SHA"

mkdir -p lyricsdl tests/upstream
for f in __init__.py config.py library.py downloader.py providers.py; do
  curl -fsSL "$BASE/lyricsdl/$f" -o "lyricsdl/$f"
done
for f in test_library.py test_downloader.py; do
  curl -fsSL "$BASE/tests/$f" -o "tests/upstream/$f"
done
echo "Vendored lyricsdl core + upstream self-checks at $UPSTREAM_SHA"
