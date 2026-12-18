# Service Usage Dashboard

A small operations dashboard for 30 days of service usage. It shows per-service error rate and p95 latency for the latest seven days compared with the previous seven, plus total cost for a selected date range. It highlights services where either rate/latency is more than 50% higher than the previous week.

The page has Overview, Trends and Cost tabs. The Trends and Cost tabs use Chart.js 4.6.3 (MIT), saved in `static/`.

Requires Python 3.9+

## Run it

From the project directory:

```bash
./run.sh
```

The script creates `.venv`, installs `requirements.txt`, and starts the app at <http://127.0.0.1:8000>. The API documentation is at <http://127.0.0.1:8000/docs>.

## Data handling

`cleaning.py` returns cleaned records and an audit list. The audit list is available in the dashboard and the `/api/summary` response.

- One exact duplicate (`payments-api`, 2026-10-12) is dropped.
- Any negative cost is set to `null`; the record remains and its cost is excluded from totals.
- The `Payments-API` row on 2026-10-19 is relabeled `web-gateway`, because its numbers match web-gateway's and web-gateway has no other row that day. This runs before service names are lowercased.
- Service names are lowercased.
- Missing `p95_ms` values remain `null` and are skipped in latency averages.
- Records are sorted by date.

The comparisons use sums of errors divided by sums of requests for each seven-day window. Latency is the mean of available daily p95 values in each window. Cost totals ignore missing values. The comparison window is based on the latest date in the data; the date controls apply to cost totals.

## How I used Codex

Details are in [NOTES.md](NOTES.md).

## Tests

After running `./run.sh` once, run:

```bash
.venv/bin/python -m pytest -q
```

## One thing to improve

I'd add a check for missing days and unknown service names. Web-gateway's missing 19 October was found by counting rows by hand; the code never noticed. A missing day silently turns a 7-day figure into six days, and a typo like "paymnts-api" would appear as a ninth service. I'd flag these on the page, not guess, so the lead knows what to trust.
