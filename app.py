from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from cleaning import load_cleaned_records


app = FastAPI(title="Service Usage Dashboard")
STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _mean(values: list[float | int]) -> float | None:
    return sum(values) / len(values) if values else None


def build_summary(
    records: list[dict[str, Any]],
    fixes: list[dict[str, Any]],
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    service: str | None = None,
) -> dict[str, Any]:
    all_dates = [date.fromisoformat(row["date"]) for row in records]
    latest = max(all_dates)
    latest_start = latest - timedelta(days=6)
    previous_end = latest_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=6)

    compare_groups: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: {"latest": [], "previous": []}
    )
    period_records = []
    for row in records:
        row_date = date.fromisoformat(row["date"])
        if row_date >= latest_start:
            compare_groups[row["service"]]["latest"].append(row)
        elif previous_start <= row_date <= previous_end:
            compare_groups[row["service"]]["previous"].append(row)

        if start_date and row_date < start_date:
            continue
        if end_date and row_date > end_date:
            continue
        if service and row["service"] != service:
            continue
        period_records.append(row)

    comparison = []
    for name in sorted(compare_groups):
        if service and name != service:
            continue
        groups = compare_groups[name]
        item: dict[str, Any] = {"service": name}
        for metric, key in (("error_rate", "error_rate"), ("p95_ms", "p95_ms")):
            values: dict[str, float | None] = {}
            for window in ("latest", "previous"):
                rows = groups[window]
                if key == "error_rate":
                    requests = sum(row["requests"] for row in rows)
                    values[window] = sum(row["errors"] for row in rows) / requests if requests else None
                else:
                    values[window] = _mean([row["p95_ms"] for row in rows if row["p95_ms"] is not None])
            current, prior = values["latest"], values["previous"]
            worsening = current is not None and prior is not None and prior > 0 and current > prior * 1.5
            item[metric] = {"latest_7_days": current, "previous_7_days": prior, "worsened_over_50_percent": worsening}
        item["alert"] = item["error_rate"]["worsened_over_50_percent"] or item["p95_ms"]["worsened_over_50_percent"]
        comparison.append(item)

    costs: dict[str, float] = defaultdict(float)
    for row in period_records:
        if row["cost_usd"] is not None:
            costs[row["service"]] += row["cost_usd"]

    return {
        "comparison_window": {
            "latest_start": latest_start.isoformat(), "latest_end": latest.isoformat(),
            "previous_start": previous_start.isoformat(), "previous_end": previous_end.isoformat(),
        },
        "cost_period": {
            "start": start_date.isoformat() if start_date else min(all_dates).isoformat(),
            "end": end_date.isoformat() if end_date else latest.isoformat(),
        },
        "comparison": comparison,
        "cost_by_service": [{"service": name, "total_cost_usd": round(total, 2)} for name, total in sorted(costs.items())],
        "records": period_records,
        "fixes": fixes,
    }


@app.get("/")
def dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/summary")
def summary(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    service: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")
    records, fixes = load_cleaned_records()
    return build_summary(records, fixes, start_date, end_date, service)
