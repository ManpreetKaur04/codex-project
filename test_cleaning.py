from cleaning import clean_records, load_cleaned_records
from app import build_summary


def test_exact_duplicate_keeps_one_and_reports_fix():
    row = {"date": "2026-10-12", "service": "payments-api", "requests": 10}
    cleaned, fixes = clean_records([row, dict(row)])

    assert cleaned == [row]
    assert any(fix["action"] == "drop_exact_duplicate" for fix in fixes)


def test_mislabeled_payments_row_becomes_web_gateway_and_is_reported():
    row = {
        "date": "2026-10-19", "service": "Payments-API", "region": "ap-south-1",
        "requests": 588035, "errors": 737, "p95_ms": 46, "cost_usd": 147.03,
    }
    cleaned, fixes = clean_records([row])

    assert cleaned[0]["service"] == "web-gateway"
    assert any(fix["action"] == "relabel_service" for fix in fixes)
    assert row["service"] == "Payments-API"  # input is not mutated


def test_negative_search_cost_is_missing_but_record_is_kept():
    row = {
        "date": "2026-10-09", "service": "search", "requests": 10,
        "errors": 1, "p95_ms": 20, "cost_usd": -130.28,
    }
    cleaned, fixes = clean_records([row])

    assert len(cleaned) == 1
    assert cleaned[0]["cost_usd"] is None
    assert any(fix["action"] == "mark_negative_cost_missing" for fix in fixes)


def test_negative_cost_on_any_date_is_missing_and_reported():
    row = {"date": "2026-10-03", "service": "ledger", "cost_usd": -4.5}
    cleaned, fixes = clean_records([row])

    assert cleaned[0]["cost_usd"] is None
    assert any(fix["action"] == "mark_negative_cost_missing" for fix in fixes)


def test_capitalized_service_is_lowercased_and_reported():
    row = {"date": "2026-10-03", "service": "Search", "cost_usd": 1.25}
    cleaned, fixes = clean_records([row])

    assert cleaned[0]["service"] == "search"
    assert any(
        fix["action"] == "lowercase_service"
        and fix["service"] == "Search"
        and fix["new_service"] == "search"
        for fix in fixes
    )


def test_missing_latency_stays_missing():
    row = {"date": "2026-10-05", "service": "media-resize", "p95_ms": None}
    cleaned, _ = clean_records([row])

    assert cleaned[0]["p95_ms"] is None


def test_error_rate_alert_flags_worsening_but_not_flat_service():
    records = []
    for day in range(1, 15):
        latest = day >= 8
        records.extend([
            {
                "date": f"2026-10-{day:02d}", "service": "worsening",
                "requests": 100, "errors": 16 if latest else 10,
                "p95_ms": 100, "cost_usd": 1,
            },
            {
                "date": f"2026-10-{day:02d}", "service": "flat",
                "requests": 100, "errors": 10, "p95_ms": 100, "cost_usd": 1,
            },
        ])

    result = build_summary(records, [])
    alerts = {item["service"]: item["alert"] for item in result["comparison"]}
    worsening = next(item for item in result["comparison"] if item["service"] == "worsening")

    assert alerts == {"flat": False, "worsening": True}
    assert worsening["error_rate"]["worsened_over_50_percent"] is True


def test_cleaned_dataset_rules_and_fix_audit():
    cleaned, fixes = load_cleaned_records()

    assert len(cleaned) == 240
    assert [row["date"] for row in cleaned] == sorted(row["date"] for row in cleaned)
    assert sum(row["date"] == "2026-10-12" and row["service"] == "payments-api" for row in cleaned) == 1
    assert sum(row["date"] == "2026-10-19" and row["service"] == "web-gateway" for row in cleaned) == 1
    assert sum(row["p95_ms"] is None for row in cleaned) == 2
    search_cost = next(row["cost_usd"] for row in cleaned if row["date"] == "2026-10-09" and row["service"] == "search")
    assert search_cost is None
    assert {fix["action"] for fix in fixes} == {
        "drop_exact_duplicate", "relabel_service", "mark_negative_cost_missing", "sort_by_date"
    }
