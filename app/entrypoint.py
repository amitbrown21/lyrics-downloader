"""Container entrypoint: drop to PUID:PGID (when root), then exec the app."""

from __future__ import annotations

import os
import sys


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


def drop_privileges() -> None:
    """If running as root, setgid/setuid to PUID:PGID (default 1000)."""
    if not hasattr(os, "getuid") or os.getuid() != 0:
        return
    uid = _env_int("PUID", 1000)
    gid = _env_int("PGID", 1000)
    if uid == 0 and gid == 0:
        return
    if hasattr(os, "setgroups"):
        try:
            os.setgroups([])
        except OSError:
            print(
                "warning: could not clear supplementary groups; "
                "the process may keep elevated group access",
                file=sys.stderr,
            )
    os.setgid(gid)
    os.setuid(uid)


def main() -> None:
    drop_privileges()
    argv = [sys.executable] + (sys.argv[1:] or ["-m", "app"])
    os.execv(argv[0], argv)


if __name__ == "__main__":
    main()
