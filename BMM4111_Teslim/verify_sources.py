"""Content-addressed checks. No write access to source tables."""
import csv,hashlib,json,time,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parent
D=ROOT/'data'
def checked(blob,item):
    if hashlib.sha256(blob).hexdigest()!=item['sha256']:raise ValueError(item['url'])
    return json.loads(blob)
def fetch(item):
    kind,r,m=item
    f=D/'verified_sources'/kind/(m['sha256']+'.json')
    if f.exists():obj=checked(f.read_bytes(),m)
    else:
        f.parent.mkdir(exist_ok=True,parents=True)
        for i in range(3):
            try:
                blob=urlopen(m['url'],timeout=12).read()
                obj=checked(blob,m)
                with f.open('xb') as out:out.write(blob)
                break
            except Exception:
                if i==2:raise
                time.sleep(1)
    if kind=='qual':
        q=obj['MRData']['RaceTable']['Races'][0]
        assert q['Circuit']['circuitId']==m['circuit'] and str(q['season'])==r[:4]
        assert {d['Driver']['driverId']:{k:d.get(k) for k in ('position','Q1','Q2','Q3')} for d in q['QualifyingResults']}==m['drivers']
    else:
        for a,b in [('meeting','LayoutMeetingName'),('session','LayoutLapSession'),('date','LayoutLapStartDate'),('race_date','LayoutRaceDate')]:
            assert m[a]==(obj.get(b) or ''),r
        assert int(m['corners'])==len(obj['CornerNumber'])
        if obj.get('SectionEndDistance'):
            assert float(m['length'])==obj['SectionEndDistance'][-1]
            seq=list(zip(obj['SectionStartPercent'],obj['SectionEndPercent'],obj['SectionType'],strict=True))
            assert math.isclose(float(m['straight']),sum(b-a for a,b,k in seq if k=='Straight'))
        else:assert not m['length'] and not m['straight']
def external():
    jobs=[('map',m['race_id'],m) for m in csv.DictReader((ROOT/'reports/geometry/inputs.csv').open(encoding='utf8'))]
    jobs.extend(('qual',k,v) for k,v in json.loads((D/'qualifying_2018_2025.json').read_bytes()).items())
    with ThreadPoolExecutor(5) as ex:list(ex.map(fetch,jobs))
    print('verified',len(jobs))
def laps():
    mapping = {'drv':'driver','team':'team','lap':'lap_number','time':'lap_time_s','compound':'tyre_compound','life':'tyre_age_laps','fresh':'fresh_tyre','stint':'stint','pos':'position','status':'track_status','pin':'pit_in_session_s','pout':'pit_out_session_s','lST':'lap_start_session_s','sesT':'lap_end_session_s','lSD':'lap_start_datetime','s1':'sector1_s','s2':'sector2_s','s3':'sector3_s','wT':'weather_session_s','wAT':'air_temp_c','wTT':'track_temp_c','wH':'humidity_pct','wP':'pressure_mbar','wR':'rainfall','wWS':'wind_speed_ms','wWD':'wind_direction_deg','del':'deleted_lap','iacc':'accurate_lap','ff1G':'generated_lap'}
    files={}; total=0
    for m in json.loads((D/'source_manifest.json').read_bytes()):
        if m['year']>2025:continue
        key=str(m['year'])+'_'+m['event']
        data=checked((D/'raw'/str(m['year'])/m['event']/'session_laptimes.json').read_bytes(),m)
        assert all(len(v)==m['rows'] for v in data.values())
        files[key]=(data,0)
        total+=m['rows']
    with (D/'processed/f1_laps_2018_2026.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            if int(row['season'])>2025:continue
            k=row['race_id'];data,i=files[k]
            assert k==row['season']+'_'+row['event']
            for a,b in mapping.items():
                value=data[a][i] if a in data else None
                expected='' if str(value).strip().lower() in ('none','nan','null','') else str(value)
                if row[b]!=expected:raise ValueError((k,i,b,expected,row[b]))
            files[k]=(data,i+1)
    assert sum(i for _,i in files.values())==total==189509
    print('matched',len(files),total,len(mapping),flush=True)
if __name__=='__main__':
    assert __debug__
    laps()
    external()
