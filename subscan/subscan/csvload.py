"""Load transactions from a bank/card CSV with best-effort column detection.

Bank exports differ wildly, so we auto-detect the date, description, and amount
columns from the header, and let the user override any of them. Amounts are
stored as signed integer cents to avoid float drift.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from datetime import date, datetime

DATE_FORMATS = [
    "%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%d/%m/%y",
    "%d-%m-%Y", "%m-%d-%Y", "%b %d, %Y", "%d %b %Y", "%d-%b-%Y",
    "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
]

DATE_KEYS = ["transaction date", "posting date", "date posted", "posted", "trans date", "date"]
DESC_KEYS = ["description", "merchant", "payee", "name", "memo", "details",
             "narrative", "particulars", "reference", "transaction"]
DEBIT_KEYS = ["debit", "withdrawal", "debit amount", "money out", "paid out"]
CREDIT_KEYS = ["credit", "deposit", "credit amount", "money in", "paid in"]
AMOUNT_KEYS = ["amount", "value", "transaction amount"] + DEBIT_KEYS


@dataclass
class Txn:
    """One transaction. ``amount_cents`` keeps the file's sign."""

    when: date
    description: str
    amount_cents: int


def parse_date(raw: str, fmt: str | None = None) -> date | None:
    raw = raw.strip()
    if not raw:
        return None
    for f in ([fmt] if fmt else DATE_FORMATS):
        try:
            return datetime.strptime(raw, f).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(raw).date()
    except ValueError:
        return None


def parse_amount(raw: str) -> int | None:
    """Parse '$1,234.56', '(12.00)', '-9.99' -> signed integer cents."""
    raw = raw.strip()
    if not raw:
        return None
    negative = raw.startswith("(") and raw.endswith(")")
    if negative:
        raw = raw[1:-1]
    cleaned = re.sub(r"[^0-9.\-]", "", raw)
    if cleaned in ("", "-", ".", "-."):
        return None
    try:
        value = float(cleaned)
    except ValueError:
        return None
    if negative:
        value = -abs(value)
    return round(value * 100)


def _find(headers_lower: list[str], keys: list[str]) -> int | None:
    for key in keys:  # exact match first
        if key in headers_lower:
            return headers_lower.index(key)
    for key in keys:  # then substring
        for i, h in enumerate(headers_lower):
            if key in h:
                return i
    return None


def _resolve(spec: str | None, header: list[str], hlower: list[str],
             keys: list[str], what: str) -> int:
    if spec is not None:
        if spec in header:
            return header.index(spec)
        if spec.lower() in hlower:
            return hlower.index(spec.lower())
        try:
            idx = int(spec)
        except ValueError:
            idx = None
        if idx is not None and 0 <= idx < len(header):
            return idx
        raise ValueError(f"Could not find the {what} column {spec!r}. Headers: {header}")
    idx = _find(hlower, keys)
    if idx is None:
        raise ValueError(
            f"Could not auto-detect the {what} column. "
            f"Pass --{what}-col with a header name or 0-based index. Headers: {header}"
        )
    return idx


def load_csv(
    path: str,
    *,
    date_col: str | None = None,
    desc_col: str | None = None,
    amount_col: str | None = None,
    date_format: str | None = None,
) -> tuple[list[Txn], list[str]]:
    """Read a CSV into Txn rows. Returns (transactions, header)."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = [r for r in csv.reader(fh) if any(c.strip() for c in r)]
    if not rows:
        raise ValueError("The CSV is empty.")

    header = [h.strip() for h in rows[0]]
    hlower = [h.lower() for h in header]

    di = _resolve(date_col, header, hlower, DATE_KEYS, "date")
    si = _resolve(desc_col, header, hlower, DESC_KEYS, "desc")

    # A separate debit/credit pair is common; prefer the debit column for spend.
    split_debit = None
    if amount_col is None:
        debit_idx = _find(hlower, DEBIT_KEYS)
        credit_idx = _find(hlower, CREDIT_KEYS)
        if debit_idx is not None and credit_idx is not None:
            split_debit = debit_idx
    ai = split_debit if split_debit is not None else _resolve(
        amount_col, header, hlower, AMOUNT_KEYS, "amount"
    )

    txns: list[Txn] = []
    for row in rows[1:]:
        if len(row) <= max(di, si, ai):
            continue
        when = parse_date(row[di], date_format)
        amount = parse_amount(row[ai])
        if when is None or amount is None:
            continue
        # In a split debit column, debits are positive magnitudes of spend.
        if split_debit is not None and amount > 0:
            amount = -amount
        txns.append(Txn(when=when, description=row[si].strip(), amount_cents=amount))
    return txns, header
