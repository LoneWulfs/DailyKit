"""Command-line interface for tidy."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from . import __version__
from .config import Config, config_path, default_config_dict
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


def _plan_or_exit(args: argparse.Namespace) -> tuple[Path, list[Move]] | None:
    config = Config.load()
    folder = Path(args.folder)
    try:
        moves = plan(folder, config, by=args.by, recursive=args.recursive)
    except (NotADirectoryError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return None
    return folder.expanduser().resolve(), moves


def _cmd_preview(args: argparse.Namespace) -> int:
    result = _plan_or_exit(args)
    if result is None:
        return 1
    resolved, moves = result
    print("Preview - nothing will be moved:")
    _print_plan(resolved, moves)
    if moves:
        print("\nRun `tidy run` on this folder to apply, or `tidy undo` afterwards to revert.")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    result = _plan_or_exit(args)
    if result is None:
        return 1
    resolved, moves = result

    _print_plan(resolved, moves)
    if not moves:
        return 0

    if args.recursive:
        print("\nNote: --recursive also moves files out of subfolders.")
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


def _cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.path) if args.path else config_path()
    if path.exists() and not args.force:
        print(f"Config already exists at {path}")
        print("Use --force to overwrite it.")
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(default_config_dict(), indent=2), encoding="utf-8")
    print(f"Wrote a starter config to {path}")
    print("Edit the categories to taste, then run tidy as usual.")
    return 0


def _add_organize_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", help="Folder to organize")
    parser.add_argument(
        "--by",
        choices=["type", "date"],
        default="type",
        help="Group by file type (default) or by date modified (YYYY/Month).",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Also pull files out of nested subfolders.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tidy",
        description="Safely organize a messy folder. "
        "Dry-run by default, with one-command undo.",
    )
    parser.add_argument("--version", action="version", version=f"tidy {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_preview = sub.add_parser("preview", help="Show what would move, without touching anything")
    _add_organize_args(p_preview)
    p_preview.set_defaults(func=_cmd_preview)

    p_run = sub.add_parser("run", help="Organize the folder (asks for confirmation)")
    _add_organize_args(p_run)
    p_run.add_argument("-y", "--yes", action="store_true", help="Skip the confirmation prompt")
    p_run.set_defaults(func=_cmd_run)

    p_undo = sub.add_parser("undo", help="Reverse the most recent tidy run")
    p_undo.set_defaults(func=_cmd_undo)

    p_init = sub.add_parser("init", help="Write a starter config file you can customize")
    p_init.add_argument("--path", help="Where to write the config (default: the standard location)")
    p_init.add_argument("-f", "--force", action="store_true", help="Overwrite an existing config")
    p_init.set_defaults(func=_cmd_init)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
