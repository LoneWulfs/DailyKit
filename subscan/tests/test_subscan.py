"""Tests for subscan: parsing, normalization, detection, and the CLI."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from subscan.cli import main
from subscan.csvload import Txn, load_csv, parse_amount, parse_date
from subscan.detect import build_subscriptions, monthly_total
from subscan.normalize import normalize_merchant


# --- parsing -------------------------------------------------------------

def test_parse_amount_handles_common_formats() -> None:
    assert parse_amount("$1,234.56") == 123456
    assert parse_amount("(12.00)") == -1200
    assert parse_amount("-9.99") == -999
    assert parse_amount("15.49") == 1549
    assert parse_amount("") is None


def test_parse_date_handles_common_formats() -> None:
    assert parse_date("2026-01-02") == date(2026, 1, 2)
    assert parse_date("01/02/2026") == date(2026, 1, 2)
    assert parse_date("2026-01-02T10:30:00") == date(2026, 1, 2)
    assert parse_date("nonsense") is None


def test_normalize_strips_noise_and_ids() -> None:
    assert normalize_merchant("NETFLIX.COM") == "netflix"
    assert normalize_merchant("SQ *SPOTIFY 4155551234").startswith("spotify")


# --- detection -----------------------------------------------------------

def _monthly(merchant: str, cents: int, year: int, months: range) -> list[Txn]:
    return [Txn(date(year, m, 1), merchant, -cents) for m in months]


def test_detects_monthly_subscription() -> None:
    txns = _monthly("NETFLIX", 1549, 2026, range(6, 12))  # Jun-Nov
    subs = build_subscriptions(txns)
    assert len(subs) == 1
    s = subs[0]
    assert s.merchant == "Netflix"
    assert s.cadence == "monthly"
    assert s.occurrences == 6
    assert s.active is True
    assert s.monthly_cents == 1549


def test_detects_yearly_and_normalizes_monthly_cost() -> None:
    txns = [Txn(date(2025, 3, 1), "PRIME", -13900),
            Txn(date(2026, 3, 1), "PRIME", -13900),
            # a recent charge so the dataset "ends" in late 2026
            Txn(date(2026, 11, 1), "NETFLIX", -1549),
            Txn(date(2026, 10, 1), "NETFLIX", -1549)]
    subs = {s.merchant: s for s in build_subscriptions(txns)}
    prime = subs["Prime"]
    assert prime.cadence == "yearly"
    assert prime.monthly_cents == round(13900 / 12)
    assert prime.active is True


def test_marks_old_subscription_as_ended() -> None:
    txns = _monthly("OLDMAG", 500, 2025, range(1, 5))  # Jan-Apr 2025
    txns += _monthly("NETFLIX", 1549, 2026, range(9, 12))  # recent -> sets end
    subs = {s.merchant: s for s in build_subscriptions(txns)}
    assert subs["Oldmag"].active is False
    assert subs["Netflix"].active is True


def test_flags_price_change() -> None:
    txns = [Txn(date(2026, m, 1), "SPOTIFY", -(1599 if m < 9 else 1699))
            for m in range(6, 12)]
    s = build_subscriptions(txns)[0]
    assert s.price_changed is True
    assert s.amount_cents == 1699           # latest
    assert s.first_amount_cents == 1599      # original


def test_one_off_purchase_is_not_a_subscription() -> None:
    txns = _monthly("NETFLIX", 1549, 2026, range(6, 12))
    txns.append(Txn(date(2026, 7, 14), "RANDOM STORE", -4237))
    merchants = {s.merchant for s in build_subscriptions(txns)}
    assert merchants == {"Netflix"}


def test_monthly_total_sums_active_only() -> None:
    txns = _monthly("NETFLIX", 1000, 2026, range(6, 12))
    txns += _monthly("OLDMAG", 500, 2024, range(1, 6))
    subs = build_subscriptions(txns)
    assert monthly_total(subs, active_only=True) == 1000


# --- CSV loading ---------------------------------------------------------

def test_autodetects_columns(tmp_path: Path) -> None:
    csv = tmp_path / "txn.csv"
    csv.write_text(
        "Date,Description,Amount\n"
        "2026-06-01,NETFLIX.COM,-15.49\n"
        "2026-07-01,NETFLIX.COM,-15.49\n",
        encoding="utf-8",
    )
    txns, header = load_csv(str(csv))
    assert header == ["Date", "Description", "Amount"]
    assert len(txns) == 2
    assert txns[0].amount_cents == -1549


def test_handles_split_debit_credit(tmp_path: Path) -> None:
    csv = tmp_path / "txn.csv"
    csv.write_text(
        "Date,Description,Debit,Credit\n"
        "2026-06-01,NETFLIX,15.49,\n"
        "2026-06-02,SALARY,,2000.00\n",
        encoding="utf-8",
    )
    txns, _ = load_csv(str(csv))
    # Debit becomes a negative outflow; credit row has no debit so it's skipped.
    netflix = [t for t in txns if t.description == "NETFLIX"][0]
    assert netflix.amount_cents == -1549


# --- CLI end-to-end ------------------------------------------------------

def test_cli_scan_prints_report(tmp_path, capsys) -> None:
    csv = tmp_path / "txn.csv"
    lines = ["Date,Description,Amount"]
    for m in range(6, 12):
        lines.append(f"2026-{m:02d}-01,NETFLIX.COM,-15.49")
    csv.write_text("\n".join(lines) + "\n", encoding="utf-8")

    rc = main(["scan", str(csv)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "ACTIVE SUBSCRIPTIONS" in out
    assert "Netflix" in out
    assert "$15.49" in out
