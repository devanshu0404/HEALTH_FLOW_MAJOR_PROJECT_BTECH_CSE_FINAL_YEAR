
-- =====================================================
-- HEALTHFLOW
-- BigQuery Analytics Queries
-- =====================================================

-- Query 1: Total number of patient readings
SELECT
    COUNT(*) AS total_readings
FROM `YOUR_PROJECT_ID.healthflow.silver_patient_readings`;


-- Query 2: Patient-wise average vital measurements
SELECT
    patient_id,

    COUNT(*) AS total_readings,

    ROUND(AVG(heart_rate), 2)
        AS average_heart_rate,

    ROUND(AVG(spo2), 2)
        AS average_spo2,

    ROUND(AVG(temperature), 2)
        AS average_temperature

FROM `YOUR_PROJECT_ID.healthflow.silver_patient_readings`

GROUP BY patient_id

ORDER BY patient_id;


-- Query 3: Demonstration risk category counts
SELECT
    risk_category,

    COUNT(*) AS total_records

FROM `YOUR_PROJECT_ID.healthflow.silver_patient_readings`

GROUP BY risk_category

ORDER BY total_records DESC;


-- Query 4: Patient-wise average demonstration risk score
SELECT
    patient_id,

    ROUND(AVG(risk_score), 2)
        AS average_risk_score,

    MAX(risk_score)
        AS maximum_risk_score

FROM `YOUR_PROJECT_ID.healthflow.silver_patient_readings`

GROUP BY patient_id

ORDER BY average_risk_score DESC;


-- Query 5: Gold patient summary
CREATE OR REPLACE TABLE
    `YOUR_PROJECT_ID.healthflow.gold_patient_summary`
AS

SELECT
    patient_id,

    COUNT(*) AS total_readings,

    ROUND(AVG(heart_rate), 2)
        AS average_heart_rate,

    ROUND(AVG(spo2), 2)
        AS average_spo2,

    ROUND(AVG(temperature), 2)
        AS average_temperature,

    ROUND(AVG(risk_score), 2)
        AS average_risk_score,

    MAX(timestamp) AS latest_reading_timestamp

FROM `YOUR_PROJECT_ID.healthflow.silver_patient_readings`

GROUP BY patient_id;
