# Service Usage Dashboard

A small operations dashboard for 30 days of service usage. It shows per-service error rate and p95 latency for the latest seven days compared with the previous seven, plus total cost for a selected date range. It highlights services where either rate/latency is more than 50% higher than the previous week.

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
- The anomalous `Payments-API` row on 2026-10-19 is relabeled `web-gateway`, matching its metrics and filling that service's missing day.
- The negative search cost on 2026-10-09 is set to `null`; the record remains and its cost is excluded from totals.
- Missing `p95_ms` values remain `null` and are skipped in latency averages.
- Records are sorted by date.

The comparisons use sums of errors divided by sums of requests for each seven-day window. Latency is the mean of available daily p95 values in each window. Cost totals ignore missing values. The comparison window is based on the latest date in the data; the date controls apply to cost totals.

## Tests

After installing dependencies, run:

```bash
python -m pytest -q
```

## One thing to improve

The latency comparison averages daily p95 values. If raw request-level latency histograms were available, aggregating those would produce a more representative weekly p95.
