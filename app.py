from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import streamlit as st

from src.pipeline import run_once, process_record
from src.simulator import generate_reading, PATIENT_IDS
from src.gold_builder import run_gold_builder, read_jsonl
from src.storage import BRONZE_FILE, SILVER_FILE
from src.validator import validate_record

ROOT=Path(__file__).resolve().parent
QUARANTINE_FILE=ROOT/'data/quarantine/rejected_records.jsonl'
GOLD_FILE=ROOT/'data/gold/patient_summary.jsonl'

st.set_page_config(page_title='HealthFlow | Healthcare Analytics',page_icon='💙',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif} .stApp{background:#f5f8fc}
.block-container{padding-top:1.7rem;max-width:1500px}.hero{background:linear-gradient(120deg,#102b4e,#155b78);padding:28px 32px;border-radius:18px;color:white;margin-bottom:20px}
.hero h1{font-family:Manrope,sans-serif;font-size:34px;margin:0;color:white}.hero p{color:#d5e8f4;margin:8px 0 0;font-size:14px}
.metric{background:white;border:1px solid #e6edf4;border-radius:14px;padding:16px 18px;box-shadow:0 4px 16px rgba(20,50,80,.04)}
.metric-label{color:#66788a;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.06em}.metric-value{font-size:27px;font-weight:800;color:#153654;margin-top:4px}
.section-note{color:#718096;font-size:13px}.stButton>button{border-radius:9px;font-weight:600}
</style>''',unsafe_allow_html=True)

def load(path): return read_jsonl(path)
def write_quarantine(record, errors):
    QUARANTINE_FILE.parent.mkdir(parents=True,exist_ok=True)
    with QUARANTINE_FILE.open('a',encoding='utf-8') as f:
        f.write(json.dumps({'record':record,'errors':errors,'processed_at':datetime.now(timezone.utc).isoformat()})+'\n')

def metric(label,value):
    st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div></div>',unsafe_allow_html=True)

st.markdown('''<div class="hero"><h1>💙 HealthFlow</h1><p>Healthcare Data Engineering & Analytics Platform · Synthetic data demonstration</p></div>''',unsafe_allow_html=True)
with st.sidebar:
    st.markdown('## HealthFlow')
    page=st.radio('NAVIGATION',['Overview','Patient Analytics','Data Pipeline','Data Quality','Project Info'],label_visibility='collapsed')
    st.divider()
    st.caption('ENVIRONMENT')
    st.success('Local demo running')
    st.caption('All records are synthetic. Not for diagnosis or clinical decisions.')

bronze=load(BRONZE_FILE); silver=load(SILVER_FILE); rejected=load(QUARANTINE_FILE)
if page=='Overview':
    st.subheader('Platform overview')
    st.markdown('<p class="section-note">A live view of the local synthetic-data pipeline and its medallion storage layers.</p>',unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    with c1: metric('Synthetic patients',len(PATIENT_IDS))
    with c2: metric('Raw events · Bronze',len(bronze))
    with c3: metric('Accepted · Silver',len(silver))
    with c4: metric('Rejected · Quarantine',len(rejected))
    st.write('')
    left,right=st.columns([1.35,1])
    with left:
        st.markdown('### Latest synthetic observations')
        if silver:
            df=pd.DataFrame(silver).sort_values('timestamp',ascending=False).head(12)
            cols=['timestamp','patient_id','heart_rate','spo2','systolic_bp','diastolic_bp','temperature','risk_score','risk_category']
            st.dataframe(df[cols],use_container_width=True,hide_index=True)
        else: st.info('No observations yet. Open Data Pipeline and generate your first batch.')
    with right:
        st.markdown('### Risk category distribution')
        if silver:
            counts=pd.Series([r.get('risk_category','UNKNOWN') for r in silver]).value_counts()
            st.bar_chart(counts)
        else: st.info('Risk distribution appears after events are generated.')
    st.markdown('### Medallion architecture')
    a,b,c=st.columns(3)
    with a: st.markdown('**🥉 Bronze**'); st.caption('Raw incoming JSON events, preserved unchanged.'); st.metric('Records',len(bronze))
    with b: st.markdown('**🥈 Silver**'); st.caption('Validated records enriched with demonstration risk scores.'); st.metric('Records',len(silver))
    with c: st.markdown('**🥇 Gold**'); st.caption('Patient-level aggregates for analytical reporting.'); st.metric('Patients summarized',len(load(GOLD_FILE)))

elif page=='Patient Analytics':
    st.subheader('Patient analytics')
    if not silver: st.info('Generate events in Data Pipeline to see analytics.')
    else:
        df=pd.DataFrame(silver); ids=sorted(df.patient_id.unique())
        selected=st.selectbox('Select synthetic patient', ['All patients']+ids)
        view=df if selected=='All patients' else df[df.patient_id==selected]
        x1,x2,x3,x4=st.columns(4)
        with x1: metric('Readings',len(view))
        with x2: metric('Avg heart rate',f"{view.heart_rate.mean():.1f}")
        with x3: metric('Avg SpO₂',f"{view.spo2.mean():.1f}%")
        with x4: metric('Avg temperature',f"{view.temperature.mean():.1f}°C")
        st.markdown('### Vital trends')
        chart=view.copy(); chart['timestamp']=pd.to_datetime(chart.timestamp,utc=True); chart=chart.sort_values('timestamp').set_index('timestamp')
        st.line_chart(chart[['heart_rate','spo2','temperature']])
        l,r=st.columns(2)
        with l:
            st.markdown('### Risk score distribution')
            st.bar_chart(view.set_index('timestamp')[['risk_score']])
        with r:
            st.markdown('### Average vitals by patient')
            summary=df.groupby('patient_id')[['heart_rate','spo2','temperature']].mean().round(2)
            st.dataframe(summary,use_container_width=True)
        st.markdown('### Gold patient summary')
        if st.button('Refresh Gold summaries'):
            run_gold_builder(); st.success('Gold layer refreshed.'); st.rerun()
        gold=load(GOLD_FILE)
        if gold: st.dataframe(pd.DataFrame(gold),use_container_width=True,hide_index=True)

elif page=='Data Pipeline':
    st.subheader('Synthetic data pipeline')
    st.markdown('<p class="section-note">Generate synthetic readings, validate them and route records into Bronze, Silver or Quarantine.</p>',unsafe_allow_html=True)
    st.warning('Educational simulation only — the values and risk categories are not medically calibrated.')
    col1,col2=st.columns([1,1])
    with col1:
        if st.button('▶ Generate one batch',type='primary',use_container_width=True):
            result=run_once(); run_gold_builder(); st.session_state['last_batch']=result
        if st.button('Generate 5 batches',use_container_width=True):
            totals={'processed':0,'rejected':0}
            for _ in range(5):
                result=run_once(); totals['processed']+=result['processed']; totals['rejected']+=result['rejected']
            run_gold_builder(); st.session_state['last_batch']=totals
    with col2:
        st.markdown('**Pipeline stages**')
        st.write('1. Generate synthetic patient readings')
        st.write('2. Preserve raw event in Bronze')
        st.write('3. Validate schema, types and value bounds')
        st.write('4. Enrich accepted events with risk score')
        st.write('5. Store accepted events in Silver; invalid in Quarantine')
        st.write('6. Aggregate patient summaries into Gold')
    if 'last_batch' in st.session_state:
        b=st.session_state['last_batch']; st.success(f"Latest run complete · Accepted: {b['processed']} · Rejected: {b['rejected']}")
    st.markdown('### Storage layer files')
    for label,path in [('Bronze raw records',BRONZE_FILE),('Silver processed records',SILVER_FILE),('Quarantine rejected records',QUARANTINE_FILE),('Gold patient summary',GOLD_FILE)]:
        st.write(f'**{label}:** `{path.relative_to(ROOT)}` · {len(load(path))} records')
    if st.button('Refresh Gold layer'):
        summaries=run_gold_builder(); st.success(f'Gold layer updated for {len(summaries)} patients.')

elif page=='Data Quality':
    st.subheader('Data quality monitoring')
    total=len(bronze); accepted=len(silver); bad=len(rejected)
    x,y,z=st.columns(3)
    with x: metric('Total received',total)
    with y: metric('Accepted',accepted)
    with z: metric('Quarantined',bad)
    if total:
        st.progress(min(accepted/total,1.0),text=f'Accepted share of Bronze events: {accepted/total:.1%}')
    st.markdown('### Validation rules')
    st.write('- Required fields and non-empty identifiers')
    st.write('- Expected data types and finite numeric values')
    st.write('- Broad technical value bounds')
    st.write('- ISO 8601 timestamp including timezone')
    st.write('- Systolic blood pressure must exceed diastolic pressure')
    st.write('- Allowed source: simulator')
    st.caption('These are software/data-quality checks, not medical thresholds.')
    if rejected:
        st.markdown('### Rejected records')
        rows=[]
        for item in rejected:
            rec=item.get('record',{})
            rows.append({'event_id':rec.get('event_id'),'patient_id':rec.get('patient_id'),'errors':'; '.join(item.get('errors',[]))})
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info('No rejected records so far.')
    with st.expander('Run a validation demonstration'):
        bad_record=generate_reading(PATIENT_IDS[0]); bad_record['spo2']=150
        st.json(bad_record)
        if st.button('Send invalid sample to quarantine'):
            result=validate_record(bad_record); write_quarantine(bad_record,result['errors']); st.error('Sample rejected and saved to Quarantine.')

else:
    st.subheader('About HealthFlow')
    st.write('HealthFlow is a student project demonstrating a healthcare data engineering and analytics workflow with synthetic patient readings.')
    st.markdown('### Current local implementation')
    st.write('- Python synthetic vitals simulator')
    st.write('- Data validation and demonstration risk scoring')
    st.write('- Bronze, Silver, Quarantine and Gold JSONL storage')
    st.write('- Patient-wise descriptive analytics and interactive charts')
    st.markdown('### Planned cloud extension')
    st.write('Google Cloud Pub/Sub → Apache Beam / Dataflow → Cloud Storage (Bronze) → BigQuery (Silver / Gold) → Power BI.')
    st.info('The uploaded project synopsis describes the GCP and Power BI architecture. This ZIP is a runnable local prototype; cloud deployment and Power BI connection still require your Google Cloud project, credentials/IAM setup and Power BI configuration.')
    st.markdown('### Technology stack')
    st.write('Python · Streamlit · Pandas · JSONL · SQL · pytest')
    st.markdown('### Team')
    st.write('Group 337 · B.Tech CSE · GLA University · Session 2026–27')

st.divider()
st.caption('HealthFlow · Synthetic data only · Not a diagnostic or clinical decision system')
