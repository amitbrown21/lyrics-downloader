"""Allow ``python -m app`` to run the service."""

from .main import main

if __name__ == "__main__":
    raise SystemExit(main())
