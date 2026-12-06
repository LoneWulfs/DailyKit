"""The organizer: plan moves, apply them safely, and undo them.

Design principles:
  * Never overwrite. Name collisions get a " (1)", " (2)" ... suffix.
  * Planning (dry run) and applying are separate steps, so `preview` and `run`
    share identical logic.
  * Two grouping modes: by file *type* (default) or by *date* modified
    (e.g. ``2026/December``).
  * Non-recursive by default (only top-level files). ``recursive=True`` also
    pulls files out of nested subfolders into the top-level category folders.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import INTERNAL_PREFIXES, Config

VALID_MODES = ("type", "date")


@dataclass(frozen=True)
class Move:
    """A single planned file move. ``category`` is the destination label."""

    src: Path
    dst: Path
    category: str


def _is_hidden(path: Path) -> bool:
    return path.name.startswith(".")


def _is_internal(path: Path) -> bool:
    return any(path.name.startswith(prefix) for prefix in INTERNAL_PREFIXES)


def _unique_destination(dst: Path, planned: set[Path]) -> Path:
    """Return a path that collides with neither the disk nor a planned move."""
    if not dst.exists() and dst not in planned:
        return dst
    stem, suffix = dst.stem, dst.suffix
    counter = 1
    while True:
        candidate = dst.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists() and candidate not in planned:
            return candidate
        counter += 1


def _label_for(entry: Path, config: Config, by: str) -> str | None:
    """Return the destination label for a file, or None to skip it.

    * ``by="type"`` -> a category name from config (may be the catch-all).
    * ``by="date"`` -> ``"<year>/<Month>"`` from the file's modified time.
    """
    if by == "date":
        when = datetime.fromtimestamp(entry.stat().st_mtime)
        return f"{when.year}/{when.strftime('%B')}"
    return config.category_for(entry.name)


def _iter_files(folder: Path, config: Config, recursive: bool):
    """Yield the files to consider, top-level only or walking the whole tree."""
    if not recursive:
        for entry in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
            if entry.is_file():
                yield entry
        return

    for root, dirs, files in os.walk(folder):
        # Prune hidden and internal directories in place so os.walk skips them.
        dirs[:] = sorted(
            d
            for d in dirs
            if not any(d.startswith(p) for p in INTERNAL_PREFIXES)
            and not (config.skip_hidden and d.startswith("."))
        )
        root_path = Path(root)
        for name in sorted(files, key=str.lower):
            yield root_path / name


def plan(
    folder: Path,
    config: Config,
    *,
    by: str = "type",
    recursive: bool = False,
) -> list[Move]:
    """Compute the list of moves for a folder without touching anything."""
    if by not in VALID_MODES:
        raise ValueError(f"Unknown mode: {by!r}. Choose one of {VALID_MODES}.")

    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    moves: list[Move] = []
    planned_destinations: set[Path] = set()

    for entry in _iter_files(folder, config, recursive):
        if _is_internal(entry):
            continue
        if config.skip_hidden and _is_hidden(entry):
            continue

        label = _label_for(entry, config, by)
        if label is None:
            continue

        target_dir = folder.joinpath(*label.split("/"))
        # Already sitting in its destination folder? Nothing to do. This is what
        # makes recursive runs idempotent and skips already-sorted files.
        if entry.parent == target_dir:
            continue

        dst = _unique_destination(target_dir / entry.name, planned_destinations)
        planned_destinations.add(dst)
        moves.append(Move(src=entry, dst=dst, category=label))

    return moves


def apply(moves: list[Move], journal, folder: Path) -> list[Move]:
    """Execute moves, creating destination folders as needed, and record undo.

    Returns the moves that were actually performed.
    """
    performed: list[Move] = []
    for move in moves:
        move.dst.parent.mkdir(parents=True, exist_ok=True)
        final_dst = move.dst
        if final_dst.exists():  # guard against a race since planning
            final_dst = _unique_destination(final_dst, set())
        shutil.move(str(move.src), str(final_dst))
        performed.append(Move(src=move.src, dst=final_dst, category=move.category))

    if journal is not None and performed:
        journal.record(
            folder=str(folder.expanduser().resolve()),
            moves=[(str(m.src), str(m.dst)) for m in performed],
        )
    return performed


def _prune_empty_dirs(start: Path, root: Path | None) -> None:
    """Remove ``start`` and its empty parents, stopping before ``root``."""
    current = start
    while current.is_dir():
        if root is not None and current == root:
            break
        try:
            next(current.iterdir())
            break  # not empty
        except StopIteration:
            pass
        except OSError:
            break
        parent = current.parent
        try:
            current.rmdir()
        except OSError:
            break
        current = parent


def undo(run: dict) -> list[tuple[Path, Path]]:
    """Reverse a recorded run. Returns the (from, to) pairs restored."""
    restored: list[tuple[Path, Path]] = []
    touched_dirs: set[Path] = set()

    for entry in reversed(run.get("moves", [])):
        current = Path(entry["dst"])
        original = Path(entry["src"])
        if not current.exists():
            continue
        original.parent.mkdir(parents=True, exist_ok=True)
        target = original
        if target.exists():
            target = _unique_destination(target, set())
        shutil.move(str(current), str(target))
        restored.append((current, target))
        touched_dirs.add(current.parent)

    root = Path(run["folder"]) if run.get("folder") else None
    # Deepest first, so nested date folders (2026/December) unwind cleanly.
    for directory in sorted(touched_dirs, key=lambda p: len(p.parts), reverse=True):
        _prune_empty_dirs(directory, root)

    return restored
