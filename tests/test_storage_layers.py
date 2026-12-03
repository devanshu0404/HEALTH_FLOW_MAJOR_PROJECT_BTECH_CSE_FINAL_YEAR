
"""
HealthFlow - Medallion Storage Tests

Checks whether Bronze, Silver and Gold files
exist and contain valid JSON records.
"""

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

BRONZE_FILE = (
    PROJECT_ROOT / "data" / "bronze" / "raw_records.jsonl"
)

SILVER_FILE = (
    PROJECT_ROOT / "data" / "silver" / "processed_records.jsonl"
)

GOLD_FILE = (
    PROJECT_ROOT / "data" / "gold" / "patient_summary.jsonl"
)


def read_jsonl(file_path):
    """Read all non-empty JSON lines from a file."""

    records = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def test_bronze_file_exists():
    assert BRONZE_FILE.exists()


def test_bronze_contains_raw_records():
    records = read_jsonl(BRONZE_FILE)

    assert len(records) > 0
    assert "event_id" in records[0]
    assert "patient_id" in records[0]


def test_silver_contains_processed_records():
    records = read_jsonl(SILVER_FILE)

    assert len(records) > 0
    assert "risk_score" in records[0]
    assert "risk_category" in records[0]


def test_gold_contains_patient_summaries():
    records = read_jsonl(GOLD_FILE)

    assert len(records) > 0
    assert "patient_id" in records[0]
    assert "total_readings" in records[0]
    assert "average_heart_rate" in records[0]
