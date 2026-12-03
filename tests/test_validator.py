
import sys
from pathlib import Path

# Add the src folder to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_FOLDER = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_FOLDER))

from validator import validate_record


def valid_record():
    """Return one valid synthetic healthcare record."""
    return {
        "event_id": "EVT001",
        "patient_id": "PAT001",
        "timestamp": "2026-11-25T10:30:00+00:00",
        "heart_rate": 78,
        "spo2": 98,
        "systolic_bp": 120,
        "diastolic_bp": 80,
        "temperature": 36.8,
        "source": "simulator"
    }


def test_valid_record():
    result = validate_record(valid_record())
    assert result["is_valid"] is True


def test_missing_required_field():
    record = valid_record()
    del record["patient_id"]

    result = validate_record(record)
    assert result["is_valid"] is False


def test_invalid_heart_rate_type():
    record = valid_record()
    record["heart_rate"] = "seventy"

    result = validate_record(record)
    assert result["is_valid"] is False


def test_spo2_out_of_bounds():
    record = valid_record()
    record["spo2"] = 150

    result = validate_record(record)
    assert result["is_valid"] is False


def test_invalid_timestamp():
    record = valid_record()
    record["timestamp"] = "not-a-timestamp"

    result = validate_record(record)
    assert result["is_valid"] is False


def test_invalid_blood_pressure_relationship():
    record = valid_record()
    record["systolic_bp"] = 70
    record["diastolic_bp"] = 90

    result = validate_record(record)
    assert result["is_valid"] is False


def test_boolean_not_allowed_as_heart_rate():
    record = valid_record()
    record["heart_rate"] = True

    result = validate_record(record)
    assert result["is_valid"] is False


def test_blank_patient_id():
    record = valid_record()
    record["patient_id"] = "   "

    result = validate_record(record)
    assert result["is_valid"] is False
