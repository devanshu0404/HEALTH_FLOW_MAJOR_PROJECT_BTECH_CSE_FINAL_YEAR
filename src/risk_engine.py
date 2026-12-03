
"""
HealthFlow - Demonstration Risk Scoring Engine

Calculates a synthetic demonstration score from
heart rate, SpO2, and body temperature.

This is NOT a clinical or diagnostic tool.
"""


def calculate_risk_score(record):
    """
    Calculate a demonstration score between 0 and 100.

    Higher scores represent greater deviation from
    the example reference values used in this project.
    """

    heart_rate = record["heart_rate"]
    spo2 = record["spo2"]
    temperature = record["temperature"]

    # Component 1: Heart rate deviation
    # Example reference value: 75
    heart_rate_score = min(
        abs(heart_rate - 75) / 75 * 100,
        100
    )

    # Component 2: SpO2 deficit
    # Example reference value: 100
    spo2_score = min(
        max(100 - spo2, 0) / 20 * 100,
        100
    )

    # Component 3: Temperature deviation
    # Example reference value: 37 Celsius
    temperature_score = min(
        abs(temperature - 37) / 3 * 100,
        100
    )

    # Combine component scores using demonstration weights
    final_score = (
        heart_rate_score * 0.30
        + spo2_score * 0.40
        + temperature_score * 0.30
    )

    # Keep score within 0-100
    final_score = round(
        max(0, min(final_score, 100)),
        2
    )

    return final_score


def classify_risk(score):
    """
    Assign a demonstration category to the score.
    These categories are not medical risk classifications.
    """

    if not isinstance(score, (int, float)):
        raise TypeError("Score must be numeric.")

    if not 0 <= score <= 100:
        raise ValueError("Score must be between 0 and 100.")

    if score < 30:
        return "LOW"

    elif score < 60:
        return "MODERATE"

    else:
        return "HIGH"


def enrich_with_risk(record):
    """
    Add demonstration score and category to a record.
    Returns a new dictionary without changing the original.
    """

    enriched_record = record.copy()

    score = calculate_risk_score(enriched_record)

    enriched_record["risk_score"] = score
    enriched_record["risk_category"] = classify_risk(score)

    return enriched_record
