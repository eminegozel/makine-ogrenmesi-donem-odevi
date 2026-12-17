"""Join qualifying times and official season records on event and driver."""
import json,numpy as np,pandas as pd
from build_race_history import ROOT,load_results
PLAN = json.loads((ROOT/'data/evaluation_protocol/protocol.json').read_bytes())
TEST = set(PLAN['test_races'])
TRAIN = set(PLAN['development_races']) - set(PLAN['historical_training_races'])

def seconds(t):
    return sum(float(v)*60**i for i,v in enumerate(reversed(t.split(':')))) if t else np.nan


def source():
    raw=load_results()
    assert raw.season.max()==2025
    assert set(raw.loc[raw.season.ge(2022),'race_id'])==TRAIN|TEST
    assert not raw.duplicated(['race_id','driver_id']).any()
    q=json.loads((ROOT/'data/qualifying_2018_2025.json').read_bytes())
    rows=[]
    for race,b in raw.groupby('race_id'):
        event=q[race]
        assert b.circuit_id.eq(event['circuit']).all()
        for driver,rec in event['drivers'].items():
            rows.append([race,driver,int(rec['position'])]+[seconds(rec[k]) for k in ['Q1','Q2','Q3']])
    times=['Q1','Q2','Q3']
    a=pd.DataFrame(rows,columns=['race_id','driver_id','qual']+times)
    # Own-session comparisons are known before the start. Never use race lap times.
    relative=(100*(a[times]/a.groupby('race_id')[times].transform('min')-1)).clip(0,3)
    a['pace']=relative.mean(axis=1)
    a['q3_gap']=relative.Q3
    return raw.merge(a,on=['race_id','driver_id'],how='left',validate='one_to_one')


