"""Command-line interface for tidy."""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

from . import __version__
from .config import Config
from .journal import Journal
from .organizer import Move, apply, plan, undo


def _print_plan(folder: Path, moves: list[Move]) -> None:
    if not moves:
        print(f"Nothing to tidy in {folder} - it's already clean.")
        return

    by_category: dict[str, list[Move]] = defaultdict(list)
    for move in moves:
        by_category[move.category].append(move)

    for category in sorted(by_category):
        items = by_category[category]
        print(f"\n  {category}/  ({len(items)})")
        for move in items:
            note = ""
            if move.dst.name != move.src.name:
                note = f"  -> renamed to {move.dst.name} (name clash)"
            print(f"    {move.src.name}{note}")
    print(f"\n  {len(moves)} file(s) across {len(by_category)} folder(s).")


def _cmd_preview(args: argparse.Namespace) -> int:
    config = Config.load()
    folder = Path(args.folder)
    try:
        moves = plan(folder, config)
    except (NotADirectoryError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("Preview - nothing will be moved:")
    _print_plan(folder.expanduser().resolve(), moves)
    if moves:
        print("\nRun `tidy run` on this folder to apply, or `tidy undo` afterwards to revert.")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    config = Config.load()
    folder = Path(args.folder)
    try:
        moves = plan(folder, config)
    except (NotADirectoryError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    resolved = folder.expanduser().resolve()
    if not moves:
        _print_plan(resolved, moves)
        return 0

    _print_plan(resolved, moves)
    if not args.yes:
        reply = input("\nApply these moves? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("Cancelled. Nothing was moved.")
            return 0

    performed = apply(moves, Journal(), resolved)
    print(f"\nTidied {len(performed)} file(s). Undo anytime with `tidy undo`.")
    return 0


def _cmd_undo(_: argparse.Namespace) -> int:
    journal = Journal()
    last = journal.peek()
    if last is None:
        print("Nothing to undo.")
        return 0

    restored = undo(last)
    journal.pop()
    folder = last.get("folder", "?")
    print(f"Undid the last tidy of {folder}: restored {len(restored)} file(s).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Safely organize a messy folder by file type. "
        "Dry-run by default, with one-command undo.",
    )
    parser.add_argument("--version", action="version", version=f"tidy {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_preview = sub.add_parser("preview", help="Show what would move, without touching anything")
    p_preview.add_argument("folder", help="Folder to organize")
    p_preview.set_defaults(func=_cmd_preview)

    p_run = sub.add_parser("run", help="Organize the folder (asks for confirmation)")
    p_run.add_argument("folder", help="Folder to organize")
    p_run.add_argument("-y", "--yes", action="store_true", help="Skip the confirmation prompt")
    p_run.set_defaults(func=_cmd_run)

    p_undo = sub.add_parser("undo", help="Reverse the most recent tidy run")
    p_undo.set_defaults(func=_cmd_undo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
