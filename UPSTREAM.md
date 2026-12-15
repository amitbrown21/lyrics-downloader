# Upstream provenance

This repository vendors the headless core of
[amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(`lyricsdl/` minus `lyricsdl/ui/`).

- Source repo: https://github.com/amitbrown21/synced-lyrics-downloader
- Pinned commit: `ac72ca318e43a264978206395247ca5703f63788`
- Upstream license: MIT (stated in the upstream README)
- Vendored files:
  - `lyricsdl/__init__.py`
  - `lyricsdl/config.py`
  - `lyricsdl/library.py`
  - `lyricsdl/downloader.py`
  - `lyricsdl/providers.py`
  - `tests/upstream/test_library.py`
  - `tests/upstream/test_downloader.py`
- To update: change the pinned commit above, then run `scripts/sync_upstream.sh`.

The vendored code is imported as-is. The service wrapper in `app/` drives it
headlessly: `library.find_missing()` to discover tracks, then
`downloader.download_targets(..., prompt_upgrades=False)` to fetch lyrics.
