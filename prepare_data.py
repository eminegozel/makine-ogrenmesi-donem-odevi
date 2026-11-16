import json, csv, urllib.request, urllib.parse, time, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'data' / 'raw'
OUT = ROOT / 'data' / 'processed'
RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'course-dataset-audit'}), timeout=45) as r:
                return r.read()
        except Exception:
            if attempt == 2: raise
            time.sleep(1)

mapping = {'drv':'driver','team':'team','lap':'lap_number','time':'lap_time_s','compound':'tyre_compound','life':'tyre_age_laps','fresh':'fresh_tyre','stint':'stint','pos':'position','status':'track_status','pin':'pit_in_session_s','pout':'pit_out_session_s','lST':'lap_start_session_s','sesT':'lap_end_session_s','lSD':'lap_start_datetime','s1':'sector1_s','s2':'sector2_s','s3':'sector3_s','wT':'weather_session_s','wAT':'air_temp_c','wTT':'track_temp_c','wH':'humidity_pct','wP':'pressure_mbar','wR':'rainfall','wWS':'wind_speed_ms','wWD':'wind_direction_deg','del':'deleted_lap','iacc':'accurate_lap','ff1G':'generated_lap'}
def clean(v):
    return None if v is None or (isinstance(v,str) and v.strip().lower() in ('none','nan','null','')) else v

jobs=[]
for year in range(2018,2027):
    meta=json.loads(fetch(f'https://api.github.com/repos/TracingInsights/{year}/commits/main'))
    sha=meta['sha']
    entries=json.loads(fetch(f'https://api.github.com/repos/TracingInsights/{year}/contents?ref={sha}'))
    for e in entries:
        if e['type']=='dir' and 'Grand Prix' in e['name']:
            jobs.append((year,e['name'],sha))
    license_path=RAW/str(year)/'LICENSE'
    license_path.parent.mkdir(parents=True,exist_ok=True)
    try: license_path.write_bytes(fetch(f'https://raw.githubusercontent.com/TracingInsights/{year}/{sha}/LICENSE'))
    except Exception: pass
    print(f'Discovered {year}',flush=True)

def process(job):
    year,event,sha=job
    url=f'https://raw.githubusercontent.com/TracingInsights/{year}/{sha}/{urllib.parse.quote(event)}/Race/session_laptimes.json'
    entry={'year':year,'event':event,'commit':sha,'url':url}
    try:
        blob=fetch(url)
        dest=RAW/str(year)/event/'session_laptimes.json'
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(blob)
        data=json.loads(blob)
        n=len(data['lap'])
        if any(not isinstance(v,list) or len(v)!=n for v in data.values()):
            raise ValueError('Unequal column lengths')
        rows=[]
        for i in range(n):
            row={'season':year,'event':event,'race_id':f'{year}_{event}','period_role':('historical' if year<2022 else 'train_candidate' if year<=2024 else 'test_candidate' if year==2025 else 'external_2026')}
            row.update({name:clean(data.get(key,[None]*n)[i]) for key,name in mapping.items()})
            rows.append(row)
        entry.update(rows=n,bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest(),fields=list(data),status='ok')
        return rows,entry
    except Exception as exc:
        entry.update(status='error',error=str(exc))
        return [],entry

rows=[]; manifest=[]
with ThreadPoolExecutor(max_workers=6) as pool:
    for batch,entry in pool.map(process,jobs):
        rows.extend(batch); manifest.append(entry)
        print(f"{entry['year']} {entry['event']}: {entry.get('rows',entry.get('error'))}",flush=True)

seen=set(); unique=[]; duplicates=0; conflicts=[]
for row in rows:
    key=(row['race_id'],row['driver'],row['lap_number'])
    if key in seen:
        conflicts.append(row)
        continue
    seen.add(key); unique.append(row)
# Keep conflicting records visible rather than silently choosing a replacement.
def write_csv(path,records):
    if not records:return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
write_csv(OUT/'f1_laps_2018_2026.csv',unique)
write_csv(OUT/'duplicate_keys_review.csv',conflicts)
counts=Counter(r['season'] for r in unique)
missing={k:sum(r[k] is None for r in unique) for k in unique[0]} if unique else {}
audit={'rows':len(unique),'columns':len(unique[0]) if unique else 0,'rows_by_season':dict(counts),'successful_races':sum(e['status']=='ok' for e in manifest),'failed_sources':[e for e in manifest if e['status']!='ok'],'duplicate_key_rows':len(conflicts),'missing_counts':missing,'raw_bytes':sum(e.get('bytes',0) for e in manifest),'nonpositive_lap_times':sum(isinstance(r['lap_time_s'],(int,float)) and r['lap_time_s']<=0 for r in unique),'laps_over_300s':sum(isinstance(r['lap_time_s'],(int,float)) and r['lap_time_s']>300 for r in unique)}
(ROOT/'data'/'source_manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
(OUT/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False),flush=True)
