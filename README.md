# HealthFlow — Healthcare Data Engineering & Analytics

A browser-based student demonstration using **synthetic data only**. It is not a diagnostic, treatment or clinical decision system.
Help the doctor to analysis the live patince record .
## Run on Windows
1. Install Python 3.11+ from https://www.python.org/downloads/ and enable **Add Python to PATH**.
2. Extract this ZIP.
3. Open the extracted `Health Flow` folder in VS Code or File Explorer.
4. Double-click `run_windows.bat`, or run these commands in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py -m streamlit run app.py
```

5. Streamlit opens the application in your browser, usually at **http://localhost:8501**. If it does not, copy that address into Chrome.

## Features
- Overview dashboard and latest observations
- Synthetic patient vitals generator
- Bronze raw storage, Silver validated/enriched storage
- Quarantine for invalid records
- Demonstration risk score and LOW/MODERATE/HIGH categories
- Gold patient-level summary
- Patient analytics, trend charts and data-quality page

## Data layers
- `data/bronze/raw_records.jsonl` — raw incoming events
- `data/silver/processed_records.jsonl` — accepted/enriched events
- `data/quarantine/rejected_records.jsonl` — invalid events and reasons
- `data/gold/patient_summary.jsonl` — patient-level aggregates

## Tests
```powershell
py -m pytest -q
```

## Cloud roadmap
The project synopsis also describes Google Cloud Pub/Sub, Apache Beam/Dataflow, Cloud Storage, BigQuery and Power BI. Those services are **not deployed by this local ZIP**; they require a configured GCP project, billing/IAM permissions and Power BI setup. Follow the accompanying `HealthFlow_Complete_Analytics_Engineering_Guide.md` for the staged cloud implementation.
