# subscan

> Find recurring charges and forgotten subscriptions in your bank/card CSV — **entirely offline**.

<p align="center">
  <img src="assets/demo.svg" width="760" alt="subscan listing active subscriptions and the total monthly cost">
</p>

Most people have no idea how much they're quietly paying every month. `subscan`
reads a CSV export from your bank or card, spots the **recurring charges**, adds
up what they cost you per month and year, and flags **price increases** and
subscriptions that look like they've **ended**.

**It never touches the internet.** Your statements are read on your machine and
nothing is uploaded, stored, or sent anywhere. No account, no API, no tracking.

## Install

Requires Python 3.9+. Zero dependencies.

Install straight from GitHub — this gives you a global `subscan` command:

```bash
pip install "git+https://github.com/LoneWulfs/DailyKit.git#subdirectory=subscan"
```

Or from a local clone:

```bash
pip install ./subscan       # from the repo root
```

Or run it without installing:

```bash
python -m subscan scan statements.csv
```

## Usage

Export your transactions as CSV from your bank or card (most offer "Download →
CSV"), then:

```bash
subscan scan statements.csv
```

Try it on the included sample:

```bash
subscan scan examples/sample_transactions.csv
```

### If your columns aren't detected

`subscan` auto-detects the date, description, and amount columns (and a split
Debit/Credit pair). If your bank uses unusual headers, point at them by name or
0-based index:

```bash
subscan scan statements.csv --date-col "Posting Date" --desc-col Details --amount-col 4
subscan scan statements.csv --date-format "%d/%m/%Y"      # non-US dates
subscan scan statements.csv --min-occurrences 3            # stricter
subscan scan statements.csv --outflow positive             # if debits are positive
subscan scan statements.csv --currency "£"
```

## How it decides

- Charges are grouped by a **normalized merchant** name (so `SQ *NETFLIX.COM
  4155...` and `NETFLIX.COM` are the same thing) and by similar amount.
- A group is a **subscription** when it repeats on a regular cadence — weekly,
  monthly, quarterly, yearly, etc. — detected from the median gap between charges.
- Every subscription is normalized to a **monthly-equivalent cost** so the totals
  are comparable (a $139/yr plan shows as ~$11.58/mo).
- **Active** = charged within about 1.5× its usual interval of your latest
  transaction. Otherwise it's listed under *Possibly ended*.
- A **price change** is flagged when the amount drifted across charges.

It's a heuristic, not magic: it reports what *looks* recurring so you can review
it. One-off purchases and single charges are left out.

## Privacy

Everything runs locally with the Python standard library. `subscan` opens only
the CSV file you name and prints to your terminal. It makes no network calls.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](../LICENSE)
