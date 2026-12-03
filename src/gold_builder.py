"""Build patient-level Gold summaries from accepted Silver events."""
import json
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SILVER_FILE = ROOT / 'data/silver/processed_records.jsonl'
GOLD_FILE = ROOT / 'data/gold/patient_summary.jsonl'

def read_jsonl(path):
    if not path.exists(): return []
    rows=[]
    with path.open(encoding='utf-8') as f:
        for line in f:
            if line.strip():
                try: rows.append(json.loads(line))
                except json.JSONDecodeError: continue
    return rows

def calculate_patient_summary(records):
    groups=defaultdict(list)
    for r in records: groups[r.get('patient_id')].append(r)
    summaries=[]
    for pid, rows in sorted(groups.items()):
        def avg(key): return round(sum(float(r[key]) for r in rows)/len(rows),2)
        counts={k:sum(r.get('risk_category')==k for r in rows) for k in ('LOW','MODERATE','HIGH')}
        latest=max(rows,key=lambda r:r.get('timestamp',''))
        summaries.append({'patient_id':pid,'total_readings':len(rows),'average_heart_rate':avg('heart_rate'),
          'average_spo2':avg('spo2'),'average_temperature':avg('temperature'),
          'average_risk_score':avg('risk_score'),'risk_category_counts':counts,
          'latest_reading_timestamp':latest.get('timestamp')})
    return summaries

def run_gold_builder():
    summaries=calculate_patient_summary(read_jsonl(SILVER_FILE))
    GOLD_FILE.parent.mkdir(parents=True,exist_ok=True)
    with GOLD_FILE.open('w',encoding='utf-8') as f:
        for row in summaries: f.write(json.dumps(row,ensure_ascii=False)+'\n')
    return summaries

if __name__=='__main__':
    print(f'Gold summaries created: {len(run_gold_builder())}')
