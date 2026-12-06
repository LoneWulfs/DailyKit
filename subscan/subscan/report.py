"""Format detected subscriptions into a readable report."""

from __future__ import annotations

from .detect import Subscription, monthly_total

_CADENCE_SHORT = {
    "weekly": "wk", "biweekly": "2wk", "monthly": "mo", "bimonthly": "2mo",
    "quarterly": "qtr", "semiannual": "6mo", "yearly": "yr", "irregular": "~",
}


def money(cents: int, symbol: str = "$") -> str:
    return f"{symbol}{cents / 100:,.2f}"


def _line(sub: Subscription, symbol: str, name_width: int) -> str:
    charge = f"{money(sub.amount_cents, symbol)}/{_CADENCE_SHORT[sub.cadence]}"
    parts = [f"  {sub.merchant.ljust(name_width)}  {charge.ljust(12)}"
             f"x{sub.occurrences:<3} last {sub.last.isoformat()}"]
    extras = []
    if sub.cadence != "monthly":
        extras.append(f"= {money(sub.monthly_cents, symbol)}/mo")
    if sub.price_changed:
        extras.append(
            f"price {money(sub.first_amount_cents, symbol)} -> {money(sub.amount_cents, symbol)}"
        )
    if extras:
        parts.append("  (" + ", ".join(extras) + ")")
    return "".join(parts)


def render(subs: list[Subscription], source: str, symbol: str = "$") -> str:
    if not subs:
        return (
            f"subscan - no recurring charges found in {source}.\n"
            "Nothing matched a regular cadence. Try --min-occurrences 2, or map "
            "columns with --date-col / --desc-col / --amount-col."
        )

    active = [s for s in subs if s.active]
    ended = [s for s in subs if not s.active]
    name_width = min(max((len(s.merchant) for s in subs), default=8), 28)

    out: list[str] = []
    out.append(f"subscan - {len(subs)} recurring charge(s) in {source}")
    out.append("(all local - nothing left your computer)\n")

    monthly = monthly_total(active)
    out.append(
        f"ACTIVE SUBSCRIPTIONS  -  {money(monthly, symbol)}/month"
        f"  (~{money(monthly * 12, symbol)}/year)"
    )
    if active:
        for sub in active:
            out.append(_line(sub, symbol, name_width))
    else:
        out.append("  (none currently active)")

    if ended:
        out.append("\nPOSSIBLY ENDED  (no charge recently - cancelled or lapsed)")
        for sub in ended:
            out.append(_line(sub, symbol, name_width))

    flagged = [s for s in active if s.price_changed]
    out.append("")
    out.append(f"You're paying about {money(monthly, symbol)} every month across "
               f"{len(active)} active subscription(s).")
    if flagged:
        out.append(f"{len(flagged)} had a price change - worth a look (marked above).")
    out.append("Review anything you don't recognize or no longer use.")
    return "\n".join(out)
