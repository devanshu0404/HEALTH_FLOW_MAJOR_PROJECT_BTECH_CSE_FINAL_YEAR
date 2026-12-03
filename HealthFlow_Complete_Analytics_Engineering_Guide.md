# HEALTHFLOW — Complete Data Analytics + Data Engineering Build Guide
## Beginner-friendly, step-by-step setup, code, testing, team workflow and cloud roadmap

> **Project data boundary:** use synthetic data only. This educational project is not a clinical system and must not be used for clinical decisions, diagnosis or treatment.

---

# A. Project outcome and architecture

HealthFlow is a combined **Data Engineering + Data Analytics** student project.

### Architecture

```text
Synthetic Patient Registration (Streamlit)
              |
              v
          SQLite DB
   patients + vitals + audit
              |
              v
       Synthetic Generator
              |
              v
       Local Event Stream
              |
              v
       Validate + Process
    /        |          \
 Bronze   Silver      Quarantine
 (raw)   (accepted)   (invalid)
              |
              v
       SQL Analytics / Gold
              |
              v
       Streamlit Analytics
              |
       Later: Power BI
```

**Cloud upgrade after the local prototype:**

```text
Python generator -> Pub/Sub -> Beam/Dataflow
                          |
                  +-------+-------+
                  |               |
                 GCS          BigQuery
                Bronze      Silver + Gold
                                  |
                               Power BI
```

Local equivalents let the team develop first without cloud charges:
- SQLite for relational storage
- JSON Lines (JSONL) for simple local event files
- Python processor for local processing
- SQL for exploration and KPI calculations
- Streamlit for registration and local analytics

## B. What the project analyses

Define questions before making charts:
1. How many synthetic patients are registered, and how are they distributed by department and age group?
2. How many observations are generated per patient and per time period?
3. How do synthetic measurements vary over time?
4. How do observation volumes differ by department?
5. What is the accepted/rejected data quality rate?
6. What are the rejection reasons?
7. How do summary statistics differ between selected groups in this synthetic dataset?

These are descriptive analyses of synthetic data, not clinical conclusions.

---

# 1. Install software (Week 0)

Install:
1. Python 3.11 or 3.12
2. VS Code
3. Git
4. GitHub account

Check in terminal:

**Windows**
```bash
py --version
git --version
```

**macOS/Linux**
```bash
python3 --version
git --version
```

Create a shared GitHub repository named `healthflow`. Clone it:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd healthflow
```

## 1.1 Create the folder structure

Create folders and files:

```text
healthflow/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── analytics.sql
├── data/
│   └── .gitkeep
├── output/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   ├── db.py
│   ├── simulator.py
│   ├── validator.py
│   ├── stream.py
│   ├── processor.py
│   └── analytics.py
└── tests/
    ├── __init__.py
    ├── test_validator.py
    └── test_db.py
```

## 1.2 Create virtual environment

**Windows**
```bash
py -3.11 -m venv .venv
.venv\Scripts\activate
```

**macOS/Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

If activation worked, the terminal usually shows `(.venv)`.

## 1.3 Dependencies

Create `requirements.txt`:

```text
streamlit
pandas
pytest
```

Install:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

We add Beam and cloud libraries later, after the local core works.

## 1.4 Git ignore

Create `.gitignore`:

```gitignore
.venv/
__pycache__/
*.pyc
data/*.db
output/*
!output/.gitkeep
!data/.gitkeep
.env
```

Never commit credentials, real patient data, or cloud key files.

---

# 2. Create the database

SQLite is a local relational database. It stores data in a file and supports SQL.

Create `src/__init__.py` as an empty file.

Create `src/db.py`:

```python
from pathlib import Path
import sqlite3

DB_PATH = Path("data/healthflow.db")
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                patient_id TEXT PRIMARY KEY,
                patient_name TEXT NOT NULL,
                age INTEGER NOT NULL CHECK(age BETWEEN 0 AND 120),
                department TEXT NOT NULL,
                registration_timestamp TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS vitals (
                event_id TEXT PRIMARY KEY,
                patient_id TEXT NOT NULL,
                event_timestamp TEXT NOT NULL,
                heart_rate REAL,
                spo2 REAL,
                systolic_bp REAL,
                diastolic_bp REAL,
                temperature REAL,
                FOREIGN KEY(patient_id) REFERENCES patients(patient_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS processing_log (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT,
                status TEXT NOT NULL,
                reason TEXT,
                processed_timestamp TEXT NOT NULL
            )
        """)
        conn.commit()

def add_patient(patient_id, patient_name, age, department, registered_at):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO patients
            (patient_id, patient_name, age, department, registration_timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (patient_id, patient_name, age, department, registered_at))
        conn.commit()

def get_patients():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM patients ORDER BY registration_timestamp DESC"
        ).fetchall()

def get_patient_ids():
    with get_connection() as conn:
        rows = conn.execute("SELECT patient_id FROM patients").fetchall()
        return [row["patient_id"] for row in rows]

def patient_exists(patient_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM patients WHERE patient_id = ?",
            (patient_id,)
        ).fetchone()
        return row is not None

def save_vital(event):
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO vitals
            (event_id, patient_id, event_timestamp, heart_rate, spo2,
             systolic_bp, diastolic_bp, temperature)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event["event_id"], event["patient_id"], event["event_timestamp"],
            event["heart_rate"], event["spo2"], event["systolic_bp"],
            event["diastolic_bp"], event["temperature"]
        ))
        conn.commit()

def get_vitals_for_patient(patient_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM vitals
            WHERE patient_id = ?
            ORDER BY event_timestamp DESC
        """, (patient_id,)).fetchall()

def log_processing(event_id, status, reason, processed_at):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO processing_log
            (event_id, status, reason, processed_timestamp)
            VALUES (?, ?, ?, ?)
        """, (event_id, status, reason, processed_at))
        conn.commit()
```

Initialize:

```bash
python -c "from src.db import init_db; init_db(); print('Database initialized')"
```

Expected output: `Database initialized`.

## 2.1 Understand the table relationship

- `patients` contains one registration record per patient ID.
- `vitals` contains many events per patient ID.
- `patient_id` links the two tables.
- `processing_log` records the processing outcome.

---

# 3. Build patient registration form

The form simulates how patient master details might enter an information system. A real hospital would use its authorized registration/EHR system.

Create `app.py`:

```python
from datetime import datetime, timezone
import uuid
import streamlit as st

from src.db import init_db, add_patient, get_patients

init_db()

st.set_page_config(page_title="HealthFlow", page_icon="💙")
st.title("HealthFlow")
st.caption("Synthetic healthcare data analytics demo")

st.header("Register a synthetic patient")

with st.form("registration"):
    name = st.text_input("Synthetic patient name")
    age = st.number_input("Age", min_value=0, max_value=120, value=25)
    department = st.selectbox(
        "Department",
        ["General Medicine", "Cardiology", "Neurology",
         "Respiratory", "Other"]
    )
    submit = st.form_submit_button("Register")

if submit:
    if not name.strip():
        st.error("Name is required.")
    else:
        patient_id = "HF-" + uuid.uuid4().hex[:8].upper()
        registered_at = datetime.now(timezone.utc).isoformat()
        try:
            add_patient(
                patient_id, name.strip(), int(age), department, registered_at
            )
            st.success(f"Registered successfully. Patient ID: {patient_id}")
        except Exception as exc:
            st.error(f"Registration error: {exc}")

st.header("Registered synthetic patients")
patients = get_patients()
if patients:
    st.dataframe([dict(row) for row in patients], use_container_width=True)
else:
    st.info("No patients registered.")
```

Run:

```bash
python -m streamlit run app.py
```

Register 3–5 fictional people. Verify their IDs and records appear.

---

# 4. Create the synthetic vitals generator

Create `src/simulator.py`:

```python
from datetime import datetime, timezone
import random
import uuid

def generate_vital(patient_id):
    return {
        "event_id": str(uuid.uuid4()),
        "patient_id": patient_id,
        "event_timestamp": datetime.now(timezone.utc).isoformat(),
        "heart_rate": round(random.uniform(55, 125), 1),
        "spo2": round(random.uniform(90, 100), 1),
        "systolic_bp": round(random.uniform(95, 165), 1),
        "diastolic_bp": round(random.uniform(55, 105), 1),
        "temperature": round(random.uniform(36, 39), 1)
    }
```

The numbers are random demonstration values, not medically calibrated.

---

# 5. Build data validation

Create `src/validator.py`:

```python
REQUIRED_FIELDS = [
    "event_id", "patient_id", "event_timestamp",
    "heart_rate", "spo2", "systolic_bp",
    "diastolic_bp", "temperature"
]

# Broad technical checks for demonstration only.
DEMO_LIMITS = {
    "heart_rate": (20, 250),
    "spo2": (0, 100),
    "systolic_bp": (40, 300),
    "diastolic_bp": (20, 200),
    "temperature": (25, 45)
}

def validate_event(event):
    for field in REQUIRED_FIELDS:
        if field not in event or event[field] is None:
            return False, f"Missing field: {field}"

    for field, (low, high) in DEMO_LIMITS.items():
        try:
            value = float(event[field])
        except (TypeError, ValueError):
            return False, f"Non-numeric value: {field}"

        if not low <= value <= high:
            return False, f"Demo range violation: {field}"

    return True, "valid"
```

This validator checks structure and broad numeric bounds. It is not a clinical rule engine.

---

# 6. Create a local event stream

JSONL is our simple local substitute for a message broker during learning.

Create `src/stream.py`:

```python
import json
from pathlib import Path

STREAM_PATH = Path("output/events.jsonl")
STREAM_PATH.parent.mkdir(parents=True, exist_ok=True)

def publish_local(event):
    with STREAM_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event) + "\n")

def read_events():
    if not STREAM_PATH.exists():
        return []
    result = []
    with STREAM_PATH.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                result.append(json.loads(line))
    return result

def clear_stream():
    STREAM_PATH.write_text("", encoding="utf-8")
```

---

# 7. Build processing and Medallion files

Create `src/processor.py`:

```python
from pathlib import Path
import json
from datetime import datetime, timezone

from src.db import get_patient_ids, patient_exists, save_vital, log_processing
from src.simulator import generate_vital
from src.validator import validate_event
from src.stream import publish_local

OUT = Path("output")
OUT.mkdir(exist_ok=True)

BRONZE = OUT / "bronze.jsonl"
SILVER = OUT / "silver.jsonl"
QUARANTINE = OUT / "quarantine.jsonl"

def append_jsonl(path, record):
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")

def process_event(event):
    # Bronze: retain the raw event first.
    append_jsonl(BRONZE, event)

    valid, reason = validate_event(event)
    if valid and not patient_exists(event["patient_id"]):
        valid, reason = False, "Unknown patient_id"

    processed_at = datetime.now(timezone.utc).isoformat()

    if valid:
        save_vital(event)
        append_jsonl(SILVER, event)
        log_processing(event["event_id"], "accepted", None, processed_at)
    else:
        append_jsonl(QUARANTINE, {
            "event": event,
            "reason": reason,
            "processed_timestamp": processed_at
        })
        log_processing(event.get("event_id"), "rejected", reason, processed_at)

    return valid, reason

def generate_and_process(count_per_patient=3):
    patient_ids = get_patient_ids()
    accepted = rejected = 0

    for patient_id in patient_ids:
        for _ in range(count_per_patient):
            event = generate_vital(patient_id)
            publish_local(event)
            valid, _ = process_event(event)
            if valid:
                accepted += 1
            else:
                rejected += 1

    return accepted, rejected
```

### Medallion meaning
- **Bronze:** raw event copy.
- **Silver:** accepted, validated events.
- **Quarantine:** invalid or unknown-patient events.
- **Gold:** analytical aggregates and KPI tables/queries.

This local implementation is a learning prototype, not a durable, fault-tolerant production stream.

---

# 8. Connect the simulator to the app

In `app.py`, add imports:

```python
from src.processor import generate_and_process
```

Add at the bottom:

```python
st.header("Generate synthetic vital events")

events_per_patient = st.slider(
    "Events per registered patient", 1, 20, 3
)

if st.button("Generate and process"):
    accepted, rejected = generate_and_process(events_per_patient)
    st.success(f"Accepted: {accepted} | Rejected: {rejected}")
```

Restart Streamlit if needed. Register patients, then click the event-generation button.

Expected files:
- `output/events.jsonl`
- `output/bronze.jsonl`
- `output/silver.jsonl`
- `output/quarantine.jsonl`

---

# 9. Create the analytics SQL functions

Create `src/analytics.py`:

```python
from src.db import get_connection

def patient_summary():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                p.patient_id,
                p.patient_name,
                p.age,
                p.department,
                COUNT(v.event_id) AS reading_count,
                ROUND(AVG(v.heart_rate), 2) AS avg_heart_rate,
                ROUND(AVG(v.spo2), 2) AS avg_spo2,
                ROUND(AVG(v.systolic_bp), 2) AS avg_systolic_bp,
                ROUND(AVG(v.diastolic_bp), 2) AS avg_diastolic_bp,
                ROUND(AVG(v.temperature), 2) AS avg_temperature
            FROM patients p
            LEFT JOIN vitals v
              ON p.patient_id = v.patient_id
            GROUP BY p.patient_id, p.patient_name, p.age, p.department
            ORDER BY reading_count DESC
        """).fetchall()
        return [dict(row) for row in rows]

def department_summary():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                p.department,
                COUNT(DISTINCT p.patient_id) AS patient_count,
                COUNT(v.event_id) AS reading_count,
                ROUND(AVG(v.heart_rate), 2) AS avg_heart_rate,
                ROUND(AVG(v.spo2), 2) AS avg_spo2
            FROM patients p
            LEFT JOIN vitals v ON p.patient_id = v.patient_id
            GROUP BY p.department
            ORDER BY reading_count DESC
        """).fetchall()
        return [dict(row) for row in rows]

def daily_summary():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                substr(event_timestamp, 1, 10) AS observation_day,
                COUNT(*) AS observation_count,
                ROUND(AVG(heart_rate), 2) AS avg_heart_rate,
                ROUND(AVG(spo2), 2) AS avg_spo2,
                ROUND(AVG(temperature), 2) AS avg_temperature
            FROM vitals
            GROUP BY observation_day
            ORDER BY observation_day
        """).fetchall()
        return [dict(row) for row in rows]

def recent_vitals():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT p.patient_name, p.department, v.*
            FROM vitals v
            JOIN patients p ON p.patient_id = v.patient_id
            ORDER BY v.event_timestamp DESC
        """).fetchall()
        return [dict(row) for row in rows]

def data_quality_summary():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT status, COUNT(*) AS record_count
            FROM processing_log
            GROUP BY status
        """).fetchall()
        return [dict(row) for row in rows]
```

---

# 10. Create your analytics queries

Create `analytics.sql`:

```sql
-- 1. Patient count by department
SELECT department, COUNT(*) AS patient_count
FROM patients
GROUP BY department
ORDER BY patient_count DESC;

-- 2. Patient age distribution
SELECT
    CASE
        WHEN age < 18 THEN 'Under 18'
        WHEN age BETWEEN 18 AND 29 THEN '18-29'
        WHEN age BETWEEN 30 AND 44 THEN '30-44'
        WHEN age BETWEEN 45 AND 59 THEN '45-59'
        ELSE '60+'
    END AS age_group,
    COUNT(*) AS patient_count
FROM patients
GROUP BY age_group
ORDER BY patient_count DESC;

-- 3. Observation frequency by patient
SELECT patient_id, COUNT(*) AS reading_count
FROM vitals
GROUP BY patient_id
ORDER BY reading_count DESC;

-- 4. Measurement averages by department
SELECT
    p.department,
    COUNT(v.event_id) AS observations,
    AVG(v.heart_rate) AS avg_heart_rate,
    AVG(v.spo2) AS avg_spo2
FROM patients p
JOIN vitals v USING (patient_id)
GROUP BY p.department;

-- 5. Daily trend
SELECT
    substr(event_timestamp, 1, 10) AS observation_day,
    COUNT(*) AS observations,
    AVG(heart_rate) AS avg_heart_rate,
    AVG(spo2) AS avg_spo2
FROM vitals
GROUP BY observation_day
ORDER BY observation_day;

-- 6. Data-quality outcomes
SELECT status, COUNT(*) AS event_count
FROM processing_log
GROUP BY status;
```

## 10.1 Understand the SQL keywords
- `SELECT`: choose columns.
- `FROM`: choose table.
- `JOIN`: combine tables.
- `ON` / `USING`: specify matching key.
- `WHERE`: filter rows.
- `GROUP BY`: group rows for calculations.
- `COUNT`: count.
- `AVG`: calculate mean.
- `ORDER BY`: sort.

---

# 11. Add analytics to the Streamlit application

Add these imports in `app.py`:

```python
import pandas as pd
from src.analytics import (
    patient_summary, department_summary, daily_summary,
    recent_vitals, data_quality_summary
)
from src.db import get_vitals_for_patient
```

At the bottom of `app.py` add:

```python
st.header("Analytics")

summary = patient_summary()
if summary:
    df_summary = pd.DataFrame(summary)
    st.subheader("Patient-level summary")
    st.dataframe(df_summary, use_container_width=True)

    st.subheader("Average simulated heart rate per patient")
    st.bar_chart(df_summary.set_index("patient_id")["avg_heart_rate"])

dept = department_summary()
if dept:
    df_dept = pd.DataFrame(dept)
    st.subheader("Department observation comparison")
    st.dataframe(df_dept, use_container_width=True)
    st.bar_chart(df_dept.set_index("department")["reading_count"])

daily = daily_summary()
if daily:
    df_daily = pd.DataFrame(daily)
    st.subheader("Daily trends")
    st.line_chart(df_daily.set_index("observation_day")[
        ["avg_heart_rate", "avg_spo2"]
    ])

recent = recent_vitals()
if recent:
    st.subheader("Recent observations")
    st.dataframe(recent, use_container_width=True)

quality = data_quality_summary()
if quality:
    st.subheader("Processing quality outcomes")
    st.dataframe(quality, use_container_width=True)

patients = get_patients()
if patients:
    patient_ids = [p["patient_id"] for p in patients]
    chosen_id = st.selectbox("Select synthetic patient for detail", patient_ids)
    chosen_events = [dict(row) for row in get_vitals_for_patient(chosen_id)]
    if chosen_events:
        df_patient = pd.DataFrame(chosen_events)
        st.subheader("Selected patient's event trend")
        st.line_chart(df_patient.set_index("event_timestamp")[
            ["heart_rate", "spo2"]
        ])
```

If a chart has no data, register patients and generate observations first.

---

# 12. Testing

Create `tests/__init__.py` as empty.

Create `tests/test_validator.py`:

```python
from src.validator import validate_event

def sample_event():
    return {
        "event_id": "e1",
        "patient_id": "HF-TEST",
        "event_timestamp": "2026-01-01T00:00:00+00:00",
        "heart_rate": 80,
        "spo2": 98,
        "systolic_bp": 120,
        "diastolic_bp": 80,
        "temperature": 37
    }

def test_valid_event():
    assert validate_event(sample_event())[0] is True

def test_missing_field():
    event = sample_event()
    del event["spo2"]
    valid, reason = validate_event(event)
    assert not valid
    assert "Missing field" in reason

def test_bad_numeric():
    event = sample_event()
    event["heart_rate"] = "not a number"
    valid, reason = validate_event(event)
    assert not valid
    assert "Non-numeric" in reason

def test_out_of_range():
    event = sample_event()
    event["spo2"] = 150
    valid, reason = validate_event(event)
    assert not valid
    assert "range violation" in reason
```

Create `tests/test_db.py`:

```python
def test_database_tables_exist():
    from src.db import init_db, get_connection
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        names = {row["name"] for row in rows}
        assert "patients" in names
        assert "vitals" in names
        assert "processing_log" in names
```

Run:

```bash
python -m pytest -q
```

---

# 13. Local milestone / 30–40% checkpoint

Complete these before cloud deployment:

- [ ] Python, VS Code and Git installed.
- [ ] Virtual environment works.
- [ ] Dependencies installed.
- [ ] SQLite tables created.
- [ ] Streamlit registration form works.
- [ ] Several synthetic patients registered.
- [ ] Simulator generates events tied to registered IDs.
- [ ] Local stream writes JSONL.
- [ ] Validator rejects invalid events.
- [ ] Bronze file receives raw events.
- [ ] Silver contains accepted events.
- [ ] Quarantine contains rejected events.
- [ ] SQL JOIN works.
- [ ] SQL groupings and averages work.
- [ ] Analytics charts render.
- [ ] Tests pass.
- [ ] README updated.
- [ ] Git commits and branches work.

### Local demo
1. Launch the app.
2. Register 3 fictional patients.
3. Generate observations.
4. Show Bronze and Silver files.
5. Show SQLite patient and vitals relationship.
6. Show SQL patient summary and department summary.
7. Show data-quality metrics.
8. Show Streamlit charts.

---

# 14. Git collaboration for three team members

Use one repository, not three separate project repositories.

Suggested branches:
- `member1-registration-simulator`
- `member2-streaming-pipeline`
- `member3-analytics-dashboard`

Initial commit:

```bash
git add .
git commit -m "Create HealthFlow starter project"
git push
```

Branch example:

```bash
git checkout -b member1-registration-simulator
git add .
git commit -m "Add registration and synthetic simulator"
git push -u origin member1-registration-simulator
```

Create a Pull Request on GitHub and review before merging.

### Responsibilities
**Member 1**
- Registration form and schema.
- Simulator.
- Validation.
- Tests for generated events.

**Member 2**
- Local stream and pipeline.
- Beam.
- Pub/Sub.
- Dataflow and GCS.

**Member 3**
- SQL analytics.
- Gold analytical tables.
- BigQuery.
- Power BI.

All team members should be able to explain the full architecture.

---

# 15. Cloud deployment (begin only after local checkpoint)

Cloud configuration and billing settings can change. Follow current official GCP documentation for console instructions.

## 15.1 Safety setup
1. Create or select a Google Cloud project.
2. Review billing.
3. Set budget alerts (alerts are not spending caps).
4. Use least-privilege IAM.
5. Never commit credentials.
6. Delete unused resources.

## 15.2 Enable services
Enable services required for:
- Pub/Sub
- Cloud Storage
- BigQuery
- Dataflow

## 15.3 Create cloud resources
1. Create a GCS bucket for Bronze.
2. Create Pub/Sub topic `healthflow-vitals`.
3. Create a subscription for the topic.
4. Create BigQuery datasets:
   - `healthflow_silver`
   - `healthflow_gold`
5. Create service accounts and grant only needed permissions.

---

# 16. Publish synthetic events to Pub/Sub

Cloud phase only.

Install:

```bash
pip install google-cloud-pubsub
```

Create `src/gcp_publish.py`:

```python
import json
from google.cloud import pubsub_v1

PROJECT_ID = "REPLACE_PROJECT_ID"
TOPIC_ID = "healthflow-vitals"

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

def publish_event(event):
    message = json.dumps(event).encode("utf-8")
    future = publisher.publish(topic_path, message)
    return future.result()
```

Authenticate using the approved Google Cloud authentication method. Do not store keys in your repository.

This is a publisher fragment; integrate it into the generator only after verifying topic and credentials.

---

# 17. Apache Beam/Dataflow

Install in the cloud/Beam learning phase:

```bash
pip install apache-beam[gcp]
```

Start with DirectRunner and Beam's official examples. A production-like streaming pipeline needs:
- Pub/Sub source
- Parsing/serialization
- Validation
- Event timestamps and windowing as appropriate
- Error handling
- Bronze sink
- Silver sink
- Quarantine sink
- Dataflow runner configuration
- GCS staging and temp paths
- Project and region configuration
- IAM and monitoring

**Do not treat a tiny `beam.Create()` sample as a deployed streaming system.** The full pipeline is a separate implementation milestone.

---

# 18. BigQuery schemas

## Patient registry table

```sql
CREATE TABLE `PROJECT_ID.healthflow_silver.patients` (
  patient_id STRING,
  patient_name STRING,
  age INT64,
  department STRING,
  registration_timestamp TIMESTAMP
);
```

## Vitals table

```sql
CREATE TABLE `PROJECT_ID.healthflow_silver.vitals` (
  event_id STRING,
  patient_id STRING,
  event_timestamp TIMESTAMP,
  heart_rate FLOAT64,
  spo2 FLOAT64,
  systolic_bp FLOAT64,
  diastolic_bp FLOAT64,
  temperature FLOAT64
);
```

Replace `PROJECT_ID` with your project identifier. Use synthetic values only.

---

# 19. Gold analytics in BigQuery

Example patient-level Gold table:

```sql
CREATE OR REPLACE TABLE `PROJECT_ID.healthflow_gold.patient_summary` AS
SELECT
  p.patient_id,
  p.department,
  COUNT(v.event_id) AS total_readings,
  AVG(v.heart_rate) AS avg_heart_rate,
  AVG(v.spo2) AS avg_spo2,
  AVG(v.temperature) AS avg_temperature
FROM `PROJECT_ID.healthflow_silver.patients` p
LEFT JOIN `PROJECT_ID.healthflow_silver.vitals` v
  USING (patient_id)
GROUP BY p.patient_id, p.department;
```

Example department-level Gold table:

```sql
CREATE OR REPLACE TABLE `PROJECT_ID.healthflow_gold.department_summary` AS
SELECT
  p.department,
  COUNT(DISTINCT p.patient_id) AS patient_count,
  COUNT(v.event_id) AS observation_count,
  AVG(v.heart_rate) AS avg_heart_rate,
  AVG(v.spo2) AS avg_spo2
FROM `PROJECT_ID.healthflow_silver.patients` p
LEFT JOIN `PROJECT_ID.healthflow_silver.vitals` v
  USING (patient_id)
GROUP BY p.department;
```

Example daily trend:

```sql
CREATE OR REPLACE TABLE `PROJECT_ID.healthflow_gold.daily_summary` AS
SELECT
  DATE(event_timestamp) AS observation_date,
  COUNT(*) AS observation_count,
  AVG(heart_rate) AS avg_heart_rate,
  AVG(spo2) AS avg_spo2,
  AVG(temperature) AS avg_temperature
FROM `PROJECT_ID.healthflow_silver.vitals`
GROUP BY observation_date;
```

These are descriptive summaries of simulated data.

---

# 20. Power BI dashboard

Connect Power BI to BigQuery using its supported connector. During early prototyping, CSV exports are acceptable.

## Page 1 — Overview
- Registered patient count
- Observation count
- Accepted/rejected event count
- Observation trend

## Page 2 — Patient & Demographic Analytics
- Patient count by department
- Age distribution
- Patient selection/filter

## Page 3 — Vitals Trends
- Time-series charts
- Selected patient trend
- Measurement distribution

## Page 4 — Department & Observation Analytics
- Observation volume by department
- Average values in synthetic data
- Observation count per patient

## Page 5 — Data Quality
- Validation rate
- Rejection counts
- Rejection reasons
- Missing and duplicate event metrics

All report labels should clearly identify data as synthetic and not clinical.

---

# 21. End-to-end testing checklist

- [ ] Register a patient and verify database row.
- [ ] Register another patient and verify unique ID.
- [ ] Generate events and verify patient ID linkage.
- [ ] Test missing fields.
- [ ] Test out-of-demo-range values.
- [ ] Test unknown patient ID.
- [ ] Test duplicate event behavior.
- [ ] Verify Bronze, Silver and quarantine.
- [ ] Verify SQL JOIN.
- [ ] Verify SQL aggregates.
- [ ] Verify analytics charts match SQL results.
- [ ] Verify cloud publisher (cloud phase).
- [ ] Verify Dataflow job (cloud phase).
- [ ] Verify GCS Bronze output (cloud phase).
- [ ] Verify BigQuery Silver/Gold data (cloud phase).
- [ ] Verify Power BI refresh.
- [ ] Ensure repository contains no secrets or real patient information.

---

# 22. Final 14-week schedule

| Week | Tasks |
|---|---|
| 0 | Install tools, Git, folders, environment |
| 1 | SQLite + patient registration |
| 2 | Simulator + validation |
| 3 | Local stream + processing + Bronze/Silver/quarantine |
| 4 | SQL, analytics, tests and local demo |
| 5 | GCP project, billing safeguards and Pub/Sub |
| 6 | Publisher and Pub/Sub tests |
| 7 | Beam/Dataflow pipeline |
| 8 | GCS Bronze + BigQuery Silver |
| 9 | BigQuery Gold analytics |
| 10 | Power BI overview and demographics |
| 11 | Trend, department and data-quality reports |
| 12 | Integration and end-to-end testing |
| 13 | Report and slides |
| 14 | Rehearsal and final demo |

---

# 23. Troubleshooting

### `ModuleNotFoundError: src`
Run commands from the root folder; make sure `src/__init__.py` exists.

### Streamlit is not found
```bash
python -m streamlit run app.py
```

### Database file missing
```bash
python -c "from src.db import init_db; init_db()"
```

### No vitals in dashboard
Register patients and click Generate and process.

### Tests do not run
```bash
python -m pytest -q
```

### Git does not show files
Check `git status` and `.gitignore`.

### Registration IDs duplicate
The form generates random IDs. If a duplicate is reported, retry and inspect the database; don't silently overwrite a registration.

---

# 24. Project explanation for supervisor

"HealthFlow is a combined healthcare data engineering and analytics student project using synthetic data. We built a registration module to simulate patient master-data entry, and a synthetic generator produces observation events linked through patient IDs. Our pipeline validates and processes these events into raw, accepted and quarantined data layers. We use SQL to join, aggregate and analyze patient and observation data, build Gold analytics tables, and visualize the results through Power BI. We first develop and test locally, then extend the architecture with Pub/Sub, Dataflow, GCS and BigQuery. The analysis is descriptive and uses synthetic data only; it is not a clinical system."
