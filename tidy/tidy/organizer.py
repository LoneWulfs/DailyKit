"""The organizer: plan moves, apply them safely, and undo them.

Design principles:
  * Never overwrite. Name collisions get a " (1)", " (2)" ... suffix.
  * Only top-level files are touched. Subfolders are left alone.
  * Planning (dry run) and applying are separate steps, so `preview` and `run`
    share identical logic.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import Config, INTERNAL_PREFIXES
from .journal import Journal


@dataclass(frozen=True)
class Move:
    """A single planned file move."""

    src: Path
    dst: Path
    category: str


def _is_hidden(path: Path) -> bool:
    return path.name.startswith(".")


def _is_internal(path: Path) -> bool:
    return any(path.name.startswith(prefix) for prefix in INTERNAL_PREFIXES)


def _unique_destination(dst: Path, planned: set[Path]) -> Path:
    """Return a path that collides with neither the disk nor already-planned moves."""
    if not dst.exists() and dst not in planned:
        return dst
    stem, suffix = dst.stem, dst.suffix
    counter = 1
    while True:
        candidate = dst.with_name(f"{stem} ({counter}){suffix}")
        if not candidate.exists() and candidate not in planned:
            return candidate
        counter += 1


def plan(folder: Path, config: Config) -> list[Move]:
    """Compute the list of moves for a folder without touching anything."""
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a folder: {folder}")

    moves: list[Move] = []
    planned_destinations: set[Path] = set()

    for entry in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_dir():
            continue
        if _is_internal(entry):
            continue
        if config.skip_hidden and _is_hidden(entry):
            continue

        category = config.category_for(entry.name)
        if category is None:
            continue

        target_dir = folder / category
        # Already sitting in its destination folder? Nothing to do.
        if entry.parent == target_dir:
            continue

        dst = _unique_destination(target_dir / entry.name, planned_destinations)
        planned_destinations.add(dst)
        moves.append(Move(src=entry, dst=dst, category=category))

    return moves


def apply(moves: list[Move], journal: Journal | None, folder: Path) -> list[Move]:
    """Execute moves, creating category folders as needed, and record for undo.

    Returns the moves that were actually performed.
    """
    performed: list[Move] = []
    for move in moves:
        move.dst.parent.mkdir(parents=True, exist_ok=True)
        # Guard once more against a race: re-resolve a unique name if needed.
        final_dst = move.dst
        if final_dst.exists():
            final_dst = _unique_destination(final_dst, set())
        shutil.move(str(move.src), str(final_dst))
        performed.append(Move(src=move.src, dst=final_dst, category=move.category))

    if journal is not None and performed:
        journal.record(
            folder=str(folder.expanduser().resolve()),
            moves=[(str(m.src), str(m.dst)) for m in performed],
        )
    return performed


def undo(run: dict) -> list[tuple[Path, Path]]:
    """Reverse a recorded run. Returns the (from, to) pairs restored."""
    restored: list[tuple[Path, Path]] = []
    touched_dirs: set[Path] = set()

    # Reverse order so later collisions unwind cleanly.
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

    # Remove category folders left empty by the undo.
    for directory in touched_dirs:
        try:
            if directory.is_dir() and not any(directory.iterdir()):
                directory.rmdir()
        except OSError:
            pass

    return restored
