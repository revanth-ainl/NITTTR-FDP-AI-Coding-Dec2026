"""Load .env from the project root. Same rules as `docker run --env-file`:
KEY=VALUE per line, no quotes, lines starting with # ignored.
Variables already set in the environment win."""

import os

from app.db import PROJECT_ROOT


def load_env() -> None:
    path = PROJECT_ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value)
