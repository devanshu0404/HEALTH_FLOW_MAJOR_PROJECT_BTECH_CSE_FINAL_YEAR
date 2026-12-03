
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_FOLDER = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_FOLDER))

from risk_engine import (
    calculate_risk_score,
    classify_risk,
    enrich_with_risk
)


def sample_record():
    return {
        "event_id": "EVT001",
        "patient_id": "PAT001",
        "heart_rate": 75,
        "spo2": 100,
        "temperature": 37.0
    }


def test_score_is_zero_at_reference_values():
    score = calculate_risk_score(sample_record())
    assert score == 0.0


def test_score_is_between_zero_and_hundred():
    score = calculate_risk_score(sample_record())
    assert 0 <= score <= 100


def test_low_category():
    assert classify_risk(20) == "LOW"


def test_moderate_category():
    assert classify_risk(45) == "MODERATE"


def test_high_category():
    assert classify_risk(75) == "HIGH"


def test_invalid_score():
    try:
        classify_risk(120)
    except ValueError:
        return

    assert False, "Expected ValueError"


def test_enrichment_adds_risk_fields():
    record = sample_record()

    enriched = enrich_with_risk(record)

    assert "risk_score" in enriched
    assert "risk_category" in enriched
    assert "risk_score" not in record
