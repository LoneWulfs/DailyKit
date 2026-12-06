"""Undo journal.

Every `tidy run` appends one entry (a stack of moves) to a journal so that
`tidy undo` can reverse the most recent run exactly. The journal lives next to
the config so undo works from any directory.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path


def _journal_path() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / "tidy" / "journal.json"
    base = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return base / "tidy" / "journal.json"


class Journal:
    """A LIFO stack of runs persisted as JSON."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or _journal_path()

    def _read(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    def _write(self, runs: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(runs, indent=2), encoding="utf-8")

    def record(self, folder: str, moves: list[tuple[str, str]]) -> None:
        """Record a completed run. `moves` is a list of (src, dst) absolute paths."""
        if not moves:
            return
        runs = self._read()
        runs.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "folder": folder,
                "moves": [{"src": src, "dst": dst} for src, dst in moves],
            }
        )
        self._write(runs)

    def peek(self) -> dict | None:
        """Return the most recent run without removing it."""
        runs = self._read()
        return runs[-1] if runs else None

    def pop(self) -> dict | None:
        """Remove and return the most recent run."""
        runs = self._read()
        if not runs:
            return None
        last = runs.pop()
        self._write(runs)
        return last
