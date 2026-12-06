"""Command-line interface for subscan."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .csvload import load_csv
from .detect import build_subscriptions
from .report import render


def _cmd_scan(args: argparse.Namespace) -> int:
    try:
        txns, _header = load_csv(
            args.csv,
            date_col=args.date_col,
            desc_col=args.desc_col,
            amount_col=args.amount_col,
            date_format=args.date_format,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not txns:
        print("error: no usable transactions were read from the CSV. "
              "Check the column mapping flags.", file=sys.stderr)
        return 1

    subs = build_subscriptions(
        txns, min_occurrences=args.min_occurrences, outflow=args.outflow
    )
    print(render(subs, source=args.csv, symbol=args.currency))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="subscan",
        description="Find recurring charges and forgotten subscriptions in a "
        "bank/card CSV export. Runs entirely on your machine.",
    )
    parser.add_argument("--version", action="version", version=f"subscan {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scan", help="Scan a CSV of transactions for subscriptions")
    p.add_argument("csv", help="Path to the bank/card CSV export")
    p.add_argument("--date-col", help="Date column (header name or 0-based index)")
    p.add_argument("--desc-col", help="Description column (header name or index)")
    p.add_argument("--amount-col", help="Amount column (header name or index)")
    p.add_argument("--date-format", help="strptime format if dates don't auto-parse, e.g. %%d/%%m/%%Y")
    p.add_argument("--min-occurrences", type=int, default=2,
                   help="Minimum repeats to count as a subscription (default 2)")
    p.add_argument("--outflow", choices=["auto", "negative", "positive", "all"],
                   default="auto", help="Which amounts are spending (default auto)")
    p.add_argument("--currency", default="$", help="Currency symbol for display (default $)")
    p.set_defaults(func=_cmd_scan)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
