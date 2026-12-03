
"""
HealthFlow - Data Validator

Checks incoming synthetic healthcare records for
missing fields, incorrect data types, and invalid values.
"""

import math
from datetime import datetime

try:
    from .schema import (REQUIRED_FIELDS, FIELD_TYPES, FIELD_BOUNDS, ALLOWED_SOURCES)
except ImportError:  # Support direct execution from the src folder in legacy tests
    from schema import (REQUIRED_FIELDS, FIELD_TYPES, FIELD_BOUNDS, ALLOWED_SOURCES)


def validate_timestamp(value):
    """Check that timestamp is valid ISO 8601 with timezone."""

    if not isinstance(value, str):
        return False

    try:
        # Support timestamps ending with Z
        normalized_value = value.replace("Z", "+00:00")
        parsed_time = datetime.fromisoformat(normalized_value)

        # A timezone must be present
        return (
            parsed_time.tzinfo is not None
            and parsed_time.utcoffset() is not None
        )

    except ValueError:
        return False


def validate_record(record):
    """
    Validate one healthcare record.

    Returns:
        A dictionary containing validity, errors,
        warnings, and the original record.
    """

    errors = []
    warnings = []

    # 1. Check whether input is a dictionary
    if not isinstance(record, dict):
        return {
            "is_valid": False,
            "errors": ["Record must be a dictionary."],
            "warnings": [],
            "validated_record": None,
            "raw_record": record
        }

    # 2. Check for missing or null required fields
    missing_fields = [
        field for field in REQUIRED_FIELDS
        if field not in record or record[field] is None
    ]

    if missing_fields:
        errors.append(
            f"Missing or null required fields: {missing_fields}"
        )

        return {
            "is_valid": False,
            "errors": errors,
            "warnings": warnings,
            "validated_record": None,
            "raw_record": record
        }

    # 3. Check empty text fields
    for field in ["event_id", "patient_id", "source"]:
        if isinstance(record[field], str) and not record[field].strip():
            errors.append(f"{field} cannot be empty.")

    # 4. Check data types
    for field, expected_type in FIELD_TYPES.items():

        value = record[field]

        # Boolean values should not be accepted as numbers
        if isinstance(value, bool):
            errors.append(f"{field} cannot be a boolean.")
            continue

        if not isinstance(value, expected_type):
            errors.append(
                f"{field} must have type "
                f"{expected_type}, but got {type(value).__name__}."
            )
            continue

        # 5. Check that numeric values are finite
        if isinstance(value, (int, float)):
            if not math.isfinite(value):
                errors.append(f"{field} must be a finite number.")
                continue

            # 6. Check configured data-quality bounds
            if field in FIELD_BOUNDS:
                minimum, maximum = FIELD_BOUNDS[field]

                if not minimum <= value <= maximum:
                    errors.append(
                        f"{field} must be between "
                        f"{minimum} and {maximum}."
                    )

    # 7. Validate timestamp
    if not validate_timestamp(record["timestamp"]):
        errors.append(
            "timestamp must be a valid ISO 8601 timestamp "
            "with timezone."
        )

    # 8. Check blood pressure relationship
    systolic = record["systolic_bp"]
    diastolic = record["diastolic_bp"]

    if (
        isinstance(systolic, (int, float))
        and not isinstance(systolic, bool)
        and isinstance(diastolic, (int, float))
        and not isinstance(diastolic, bool)
    ):
        if systolic <= diastolic:
            errors.append(
                "systolic_bp must be greater than diastolic_bp."
            )

    # 9. Check allowed source
    if record["source"] not in ALLOWED_SOURCES:
        errors.append(
            f"Invalid source. Allowed sources: {ALLOWED_SOURCES}"
        )

    # 10. Identify unexpected fields
    unexpected_fields = [
        field for field in record
        if field not in REQUIRED_FIELDS
    ]

    if unexpected_fields:
        warnings.append(
            f"Unexpected fields found: {unexpected_fields}"
        )

    # 11. Prepare result
    is_valid = len(errors) == 0

    return {
        "is_valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "validated_record": record if is_valid else None,
        "raw_record": record
    }
