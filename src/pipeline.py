"""HealthFlow local medallion pipeline. Synthetic data only."""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone
from src.simulator import generate_all_patients
from src.validator import validate_record
from src.risk_engine import enrich_with_risk
from src.storage import save_bronze, save_silver, append_jsonl

ROOT = Path(__file__).resolve().parents[1]
QUARANTINE_FILE = ROOT / 'data' / 'quarantine' / 'rejected_records.jsonl'

def process_record(record):
    save_bronze(record)
    result = validate_record(record)
    if not result['is_valid']:
        rejected = {'record': record, 'errors': result['errors'], 'processed_at': datetime.now(timezone.utc).isoformat()}
        append_jsonl(QUARANTINE_FILE, rejected)
        return {'status': 'REJECTED', 'errors': result['errors'], 'record': record}
    enriched = enrich_with_risk(record)
    save_silver(enriched)
    return {'status': 'PROCESSED', 'record': enriched}

def run_once():
    """Generate and process one reading for each demo patient."""
    results = [process_record(record) for record in generate_all_patients()]
    return {'processed': sum(r['status'] == 'PROCESSED' for r in results),
            'rejected': sum(r['status'] == 'REJECTED' for r in results), 'results': results}

def run_pipeline(interval_seconds=2):
    import time
    print('HealthFlow local pipeline running. Press Ctrl+C to stop.')
    try:
        while True:
            result = run_once()
            print(f"Processed: {result['processed']} | Rejected: {result['rejected']}")
            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print('Pipeline stopped.')

if __name__ == '__main__':
    run_pipeline()
