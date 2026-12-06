"""Find recurring charges (subscriptions) among transactions.

A subscription is a cluster of similar-amount charges from the same merchant
that recur on a regular cadence. We classify the cadence from the median gap
between charges, normalize every subscription to a monthly cost so totals are
comparable, and mark whether it still looks active.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

from .csvload import Txn
from .normalize import display_name, normalize_merchant

# Median-gap (days) -> cadence label.
_CADENCE_RANGES = [
    ("weekly", 5, 9),
    ("biweekly", 12, 16),
    ("monthly", 25, 35),
    ("bimonthly", 55, 65),
    ("quarterly", 80, 100),
    ("semiannual", 160, 200),
    ("yearly", 330, 400),
]

# Cadence -> how many of these periods fit in a month (for monthly-cost normalizing).
_MONTHLY_FACTOR = {
    "weekly": 52 / 12,
    "biweekly": 26 / 12,
    "monthly": 1.0,
    "bimonthly": 0.5,
    "quarterly": 1 / 3,
    "semiannual": 1 / 6,
    "yearly": 1 / 12,
}

# Typical day-length of each cadence, used for the "still active?" window.
_CADENCE_DAYS = {
    "weekly": 7, "biweekly": 14, "monthly": 30, "bimonthly": 60,
    "quarterly": 91, "semiannual": 182, "yearly": 365, "irregular": 45,
}


@dataclass
class Subscription:
    merchant: str
    amount_cents: int          # most recent charge amount
    cadence: str               # weekly/monthly/.../irregular
    occurrences: int
    first: date
    last: date
    monthly_cents: int         # normalized monthly-equivalent cost
    active: bool
    price_changed: bool
    first_amount_cents: int = 0
    amounts_cents: list[int] = field(default_factory=list)


def _classify(median_gap: float) -> str:
    for label, lo, hi in _CADENCE_RANGES:
        if lo <= median_gap <= hi:
            return label
    return "irregular"


def _outflow_rows(txns: list[Txn], outflow: str) -> list[tuple[date, str, int]]:
    """Return (date, merchant_key, amount_cents>0) for spending rows only."""
    negatives = [t for t in txns if t.amount_cents < 0]
    positives = [t for t in txns if t.amount_cents > 0]
    if outflow == "negative":
        kept = negatives
    elif outflow == "positive":
        kept = positives
    elif outflow == "all":
        kept = negatives + positives
    else:  # auto: debits are usually negative; fall back to positives if none
        kept = negatives if len(negatives) >= max(1, len(positives)) else positives
    return [(t.when, normalize_merchant(t.description), abs(t.amount_cents)) for t in kept]


def _cluster_by_amount(items: list[tuple[date, int]]) -> list[list[tuple[date, int]]]:
    """Group a merchant's charges into clusters of similar amount."""
    clusters: list[list[tuple[date, int]]] = []
    for when, cents in sorted(items, key=lambda x: x[1]):
        for cluster in clusters:
            rep = cluster[-1][1]
            if abs(cents - rep) <= max(200, 0.15 * rep):  # within $2 or 15%
                cluster.append((when, cents))
                break
        else:
            clusters.append([(when, cents)])
    return clusters


def _gaps_days(dates: list[date]) -> list[int]:
    ordered = sorted(set(dates))
    return [(ordered[i + 1] - ordered[i]).days for i in range(len(ordered) - 1)]


def _monthly_cost(cadence: str, amount_cents: int, amounts: list[int],
                  first: date, last: date) -> int:
    if cadence in _MONTHLY_FACTOR:
        return round(amount_cents * _MONTHLY_FACTOR[cadence])
    span_days = max((last - first).days, 1)
    span_months = max(span_days / 30.44, 1.0)
    return round(sum(amounts) / span_months)


def build_subscriptions(
    txns: list[Txn],
    *,
    min_occurrences: int = 2,
    outflow: str = "auto",
) -> list[Subscription]:
    rows = _outflow_rows(txns, outflow)
    if not rows:
        return []
    dataset_end = max(when for when, _, _ in rows)

    by_merchant: dict[str, list[tuple[date, int]]] = defaultdict(list)
    for when, key, cents in rows:
        by_merchant[key].append((when, cents))

    subs: list[Subscription] = []
    for key, items in by_merchant.items():
        for cluster in _cluster_by_amount(items):
            dates = [when for when, _ in cluster]
            if len(set(dates)) < max(2, min_occurrences):
                continue
            gaps = [g for g in _gaps_days(dates) if g > 0]
            if not gaps:
                continue
            median_gap = statistics.median(gaps)
            cadence = _classify(median_gap)

            # Consistency: at least half the gaps near the median, else irregular.
            near = sum(1 for g in gaps if abs(g - median_gap) <= 0.4 * median_gap)
            if near < len(gaps) / 2:
                cadence = "irregular"
            if cadence == "irregular" and len(set(dates)) < 3:
                continue  # too noisy to call a subscription

            ordered = sorted(cluster, key=lambda x: x[0])
            amounts = [c for _, c in ordered]
            first, last = ordered[0][0], ordered[-1][0]
            latest_amount = ordered[-1][1]
            active = (dataset_end - last).days <= 1.5 * _CADENCE_DAYS[cadence]

            subs.append(
                Subscription(
                    merchant=display_name(key),
                    amount_cents=latest_amount,
                    cadence=cadence,
                    occurrences=len(cluster),
                    first=first,
                    last=last,
                    monthly_cents=_monthly_cost(cadence, latest_amount, amounts, first, last),
                    active=active,
                    price_changed=(max(amounts) - min(amounts) > 1),
                    first_amount_cents=ordered[0][1],
                    amounts_cents=amounts,
                )
            )

    subs.sort(key=lambda s: (not s.active, -s.monthly_cents, s.merchant))
    return subs


def monthly_total(subs: list[Subscription], active_only: bool = True) -> int:
    return sum(s.monthly_cents for s in subs if s.active or not active_only)
