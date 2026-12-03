"""Append-only JSONL storage for HealthFlow medallion layers."""
import json
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BRONZE_FILE = PROJECT_ROOT / 'data' / 'bronze' / 'raw_records.jsonl'
SILVER_FILE = PROJECT_ROOT / 'data' / 'silver' / 'processed_records.jsonl'

def append_jsonl(file_path, record):
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(record, ensure_ascii=False) + '\n')

def save_bronze(record): append_jsonl(BRONZE_FILE, record)
def save_silver(record): append_jsonl(SILVER_FILE, record)
