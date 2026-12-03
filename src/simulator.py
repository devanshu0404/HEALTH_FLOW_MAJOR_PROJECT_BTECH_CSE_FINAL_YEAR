
"""
HealthFlow - Synthetic Healthcare Data Simulator

Generates fake patient vital readings for project testing.
No real patient data is used.
"""

import random
import uuid
import time

from datetime import datetime, timezone


# Synthetic patient IDs
PATIENT_IDS = [
    "PAT001",
    "PAT002",
    "PAT003",
    "PAT004",
    "PAT005"
]


def generate_reading(patient_id):
    """
    Generate one synthetic healthcare reading
    for the specified patient.
    """

    reading = {
        "event_id": str(uuid.uuid4()),
        "patient_id": patient_id,

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "heart_rate": random.randint(60, 110),

        "spo2": random.randint(92, 100),

        "systolic_bp": random.randint(105, 145),

        "diastolic_bp": random.randint(65, 95),

        "temperature": round(
            random.uniform(36.0, 38.0), 1
        ),

        "source": "simulator"
    }

    return reading


def generate_all_patients():
    """
    Generate one reading for every synthetic patient.
    """

    readings = []

    for patient_id in PATIENT_IDS:
        reading = generate_reading(patient_id)
        readings.append(reading)

    return readings


def run_simulator(interval_seconds=2):
    """
    Continuously generate readings every 2 seconds.
    Press Ctrl+C to stop the simulator.
    """

    print("HealthFlow simulator started.")
    print("Generating synthetic healthcare readings...")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:

            readings = generate_all_patients()

            for reading in readings:
                print(reading)

            print("-" * 60)

            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        print("\nHealthFlow simulator stopped.")


if __name__ == "__main__":
    run_simulator()
