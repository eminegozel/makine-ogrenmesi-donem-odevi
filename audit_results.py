"""Read-only source audit and candidate table construction; no model training."""
import json, math, hashlib, urllib.request, urllib.parse, unicodedata, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'data'/'processed'; RAW=ROOT/'data'/'raw_results'
RAW.mkdir(exist_ok=True)
def fetch(url):
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'course-audit'}),timeout=40).read()
        except Exception:
            if i==2: raise
            time.sleep(1)
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().replace('-',' ')
    return s.replace('sao paulo','brazilian').replace('mexico city','mexican').strip()
sha=json.loads(fetch('https://api.github.com/repos/TracingInsights-Archive/Stats/commits/main'))['sha']
tree=json.loads(fetch(f'https://api.github.com/repos/TracingInsights-Archive/Stats/git/trees/{sha}?recursive=1'))
paths={ (int(e['path'].split('/')[0]),norm(e['path'].split('/')[1])):e['path'] for e in tree['tree'] if e['path'].endswith('/results.json') and e['path'].split('/')[0] in ['2022','2023','2024','2025'] }
RAW.joinpath('LICENSE').write_bytes(fetch(f'https://raw.githubusercontent.com/TracingInsights-Archive/Stats/{sha}/LICENSE'))
manifest=json.loads((ROOT/'data'/'source_manifest.json').read_text(encoding='utf-8'))
jobs=[m for m in manifest if 2022<=m['year']<=2025]
def run(m):
    year,event=m['year'],m['event']; rec={'season':year,'event':event,'stats_commit':sha}
    try:
        path=paths[(year,norm(event))]
        url=f'https://raw.githubusercontent.com/TracingInsights-Archive/Stats/{sha}/{urllib.parse.quote(path)}'
        blob=fetch(url); obj=json.loads(blob)['MRData']['RaceTable']['Races'][0]
        assert int(obj['season'])==year and norm(obj['raceName'])==norm(event)
        dest=RAW/str(year)/event; dest.mkdir(parents=True,exist_ok=True)
        (dest/'results.json').write_bytes(blob)
        session_url=m['url'].replace('session_laptimes.json','session_info.json')
        info_blob=fetch(session_url); info=json.loads(info_blob)
        (dest/'session_info.json').write_bytes(info_blob)
        total=info['total_laps']; assert total and int(total)>0
        rows=[]
        for r in obj['Results']:
            rows.append({'season':year,'event':event,'race_id':f'{year}_{event}','driver':r['Driver'].get('code'), 'driver_number':str(r['number']), 'driver_id':r['Driver']['driverId'],'result_order':int(r['position']),'position_text':r.get('positionText'),'finish_status':r['status'],'race_date':obj['date'],'circuit_id':obj['Circuit']['circuitId'],'scheduled_laps':int(total),'midpoint_lap':math.ceil(int(total)/2)})
        rec.update(status='ok',url=url,session_url=session_url,sha256=hashlib.sha256(blob).hexdigest(),entries=len(rows))
        return rows,rec
    except Exception as e:
        rec.update(status='error',error=str(e));return [],rec
allrows=[]; logs=[]
with ThreadPoolExecutor(max_workers=6) as pool:
    for rows,log in pool.map(run,jobs):
        allrows+=rows;logs.append(log)
        print(log['season'],log['event'],log['status'],log.get('error',''),flush=True)
res=pd.DataFrame(allrows)
assert not res.duplicated(['race_id','driver']).any()
res.to_csv(OUT/'race_results_2022_2025.csv',index=False,encoding='utf-8-sig')
d=pd.read_csv(OUT/'f1_laps_2018_2026.csv',low_memory=False,dtype={'track_status':'string'})
d=d[d.season.between(2022,2025)].copy()
for k in ['generated_lap','accurate_lap','deleted_lap','fresh_tyre']:
    d[k]=d[k].astype('string').str.lower().map({'true':True,'false':False}).astype('boolean')
keys=d[['race_id','driver']].drop_duplicates()
match=keys.merge(res,on=['race_id','driver'],how='outer',indicator=True,validate='one_to_one')
match.to_csv(OUT/'result_matching_audit.csv',index=False,encoding='utf-8-sig')
j=d.merge(res.drop(columns=['season','event']),on=['race_id','driver'],how='left',validate='many_to_one')
# Every driver is observed at their own scheduled half-distance, not at a common leader timestamp.
candidate=j[j.lap_number.eq(j.midpoint_lap)&j.generated_lap.eq(False)&j.lap_end_session_s.notna()].copy()
assert not candidate.duplicated(['race_id','driver']).any()
candidate['finish_group']=pd.cut(candidate.result_order,[0,3,10,100],labels=['1-3','4-10','11+'])
candidate.to_csv(OUT/'midpoint_candidates_2022_2025.csv',index=False,encoding='utf-8-sig')
counts=[]
for year in range(2022,2026):
    a=d[d.season.eq(year)];b=candidate[candidate.season.eq(year)]
    counts.append({'season':year,'races':a.race_id.nunique(),'pilot_races':a.groupby(['race_id','driver']).ngroups,'midpoint_candidates':len(b),'missing_target':int(b.finish_group.isna().sum())})
audit={'source_commit':sha,'counts':counts,'matching':match['_merge'].value_counts().to_dict(),'failed_sources':[x for x in logs if x['status']!='ok'],'train_class_counts':candidate[candidate.season.le(2024)].finish_group.value_counts().to_dict(),'test_target_distribution_inspected':False,'definition':'Each driver completes ceil(scheduled_laps/2); not common-clock midpoint. No survival filter based on eventual result. Candidate table includes forbidden outcome columns for audit only; never feed all columns to a model.'}
(OUT/'midpoint_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
(RAW/'source_manifest.json').write_text(json.dumps(logs,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(audit,ensure_ascii=False),flush=True)
