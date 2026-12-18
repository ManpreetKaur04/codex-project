"""Data cleaning for the service usage dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DATA_PATH = Path(__file__).parent / "data" / "service-usage.json"


def clean_records(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return cleaned copies of records and an audit list describing each fix."""
    cleaned: list[dict[str, Any]] = []
    fixes: list[dict[str, Any]] = []
    seen: set[str] = set()

    for source in records:
        row = dict(source)
        fingerprint = json.dumps(row, sort_keys=True, separators=(",", ":"))
        if fingerprint in seen:
            fixes.append({
                "action": "drop_exact_duplicate",
                "date": row.get("date"),
                "service": row.get("service"),
                "details": "Kept the first identical record.",
            })
            continue
        seen.add(fingerprint)

        if row.get("date") == "2026-10-19" and row.get("service") == "Payments-API":
            row["service"] = "web-gateway"
            fixes.append({
                "action": "relabel_service",
                "date": row["date"],
                "service": "Payments-API",
                "new_service": "web-gateway",
                "details": "Relabeled based on its metrics and the missing web-gateway record for this date.",
            })

        if isinstance(row.get("service"), str) and row["service"] != row["service"].lower():
            old_service = row["service"]
            row["service"] = old_service.lower()
            fixes.append({
                "action": "lowercase_service",
                "date": row.get("date"),
                "service": old_service,
                "new_service": row["service"],
                "details": f"Lowercased service name {old_service!r}.",
            })

        if isinstance(row.get("cost_usd"), (int, float)) and row["cost_usd"] < 0:
            old_cost = row["cost_usd"]
            row["cost_usd"] = None
            fixes.append({
                "action": "mark_negative_cost_missing",
                "date": row["date"],
                "service": row["service"],
                "old_value": old_cost,
                "details": "Kept the record and excluded its negative cost from cost totals.",
            })

        cleaned.append(row)

    cleaned.sort(key=lambda row: row["date"])
    fixes.append({
        "action": "sort_by_date",
        "details": "Sorted cleaned records by date.",
    })
    return cleaned, fixes


def load_cleaned_records(path: Path = DATA_PATH) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    with path.open(encoding="utf-8") as data_file:
        source = json.load(data_file)
    return clean_records(source)
