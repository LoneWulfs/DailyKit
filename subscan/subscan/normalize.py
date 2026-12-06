"""Turn noisy transaction descriptions into a stable merchant key.

e.g. "SQ *NETFLIX.COM 4155551234 CA 11/20" -> key "netflix" -> "Netflix".
"""

from __future__ import annotations

import re

# Payment-processor and bank noise tokens worth dropping.
NOISE = {
    "pos", "debit", "credit", "card", "purchase", "payment", "pmt", "recurring",
    "autopay", "auto", "visa", "mastercard", "amex", "ach", "ppd", "id", "ref",
    "tran", "trans", "transaction", "www", "com", "net", "org", "http", "https",
    "usd", "inc", "llc", "ltd", "co", "the", "sq", "tst", "paypal", " xxxx",
    "xxxx", "online", "bill", "monthly", "subscription", "sub",
}

_non_alnum = re.compile(r"[^a-z0-9 ]+")
_digit_runs = re.compile(r"\b\w*\d\w*\b")  # drop tokens containing any digit


def normalize_merchant(description: str) -> str:
    text = description.lower()
    text = _non_alnum.sub(" ", text)
    text = _digit_runs.sub(" ", text)
    tokens = [t for t in text.split() if len(t) > 1 and t not in NOISE]
    if not tokens:
        fallback = _non_alnum.sub(" ", description.lower()).split()
        tokens = fallback[:3] or ["unknown"]
    return " ".join(tokens[:4])


def display_name(key: str) -> str:
    return " ".join(word.capitalize() for word in key.split()) or "Unknown"
