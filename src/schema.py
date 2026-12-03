
"""
HealthFlow - Healthcare Data Engineering and Analytics Platform

This file defines the structure and basic rules for our
simulated healthcare monitoring data.
"""

# 1. Fields that every healthcare record must contain
REQUIRED_FIELDS = [
    "event_id",
    "patient_id",
    "timestamp",
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "temperature",
    "source"
]


# 2. Expected Python data types for each field
FIELD_TYPES = {
    "event_id": str,
    "patient_id": str,
    "timestamp": str,
    "heart_rate": int,
    "spo2": int,
    "systolic_bp": int,
    "diastolic_bp": int,
    "temperature": (int, float),
    "source": str
}


# 3. Basic software validation limits
# These are broad data-quality checks, NOT medical thresholds.
FIELD_BOUNDS = {
    "heart_rate": (0, 300),
    "spo2": (0, 100),
    "systolic_bp": (0, 300),
    "diastolic_bp": (0, 200),
    "temperature": (25, 45)
}


# 4. Allowed data sources
ALLOWED_SOURCES = [
    "simulator"
]


# 5. Version of our data schema
SCHEMA_VERSION = "1.0"
