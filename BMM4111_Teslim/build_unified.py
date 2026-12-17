"""Build the offline relational coursework dataset. Sources are pinned local snapshots."""
from pathlib import Path
import sqlite3,json
import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
import run_podium_assignment as p
from circuit_layout import attach_layout,map_valid
ROOT=Path(__file__).resolve().parent
DB=ROOT/'data/F1_2018_2025.sqlite'
OUT=ROOT/'reports/nested_verified'
GEOM=['length','corners','straight']
def groups(x,n):
    y=np.select([x.result_order<=3,x.result_order<=10],[0,1],2)
    cv=StratifiedGroupKFold(n,shuffle=True,random_state=42)
    ids=set(x.race_id);seen=set();result=[]
    for i,j in cv.split(x,y,x.race_id):
        a=set(x.iloc[i].race_id);b=set(x.iloc[j].race_id)
        assert not a&b and a|b==ids and not b&seen and set(y[j])=={0,1,2}
        result.append(sorted(b));seen.update(b)
    assert seen==ids
    return result
def verify_inputs(root=ROOT):
    import hashlib
    for path,digest in json.loads((root/'data/verified_inputs.json').read_bytes()).items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
            raise ValueError('Input changed since audit: '+path)
def build():
    verify_inputs()
    OUT.mkdir(parents=True,exist_ok=True)
    r=p.source().sort_values(['race_date','driver_id'])
    k=['race_id','driver'];lk=k+['lap_number']
    races=r[['race_id','season','race_date','circuit_id']].drop_duplicates()
    races=attach_layout(races)
    races['part']=np.select([races.race_id.isin(p.TRAIN),races.race_id.isin(p.TEST)],['train','test'],'history')
    m=pd.read_csv(ROOT/'reports/geometry/inputs.csv').rename(columns={'race_date':'layout_day'})
    m=m.merge(races,on='race_id',validate='one_to_one')
    assert len(m)==92
    assert (m.meeting.isna() | m.meeting.eq(m.race_id.str[5:])).all()
    ok=map_valid(m,GEOM)
    m['reason']=np.select([m.date.str[:10].ge(m.race_date),m[GEOM].isna().any(axis=1),m.race_id.eq('2023_Hungarian Grand Prix')],['future_map','incomplete','conflicting_length'],default='accepted')
    assert ok.eq(m.reason.eq('accepted')).all()
    m.to_csv(OUT/'map_audit.csv',index=False)
    assert ok.sum()==84
    races=races.merge(m[ok][['race_id','date','url','sha256']+GEOM],on='race_id',how='left',validate='one_to_one')
    laps=pd.read_csv(ROOT/'data/processed/f1_laps_2018_2026.csv',low_memory=False).query('season<=2025')
    reg=pd.read_csv(ROOT/'data/tasks/regression.csv').query('season>=2022')
    profiles=pd.read_csv(ROOT/'data/tasks/clustering.csv').query('2022<=season<=2024')
    entries=r.drop(columns=['season','race_date','circuit_id'])
    assert len(laps)==189509 and len(entries)==3458 and len(reg)==86319 and len(profiles)==1192
    z=reg.merge(laps[lk+['lap_time_s']],on=lk,validate='one_to_one')
    assert len(z)==len(reg) and z.lap_time_s_x.eq(z.lap_time_s_y).all()
    db=DB.with_suffix('.building')
    with sqlite3.connect(db) as con:
        for name,table,keys in [('original_maps',m,['race_id']),('races',races,['race_id']),('entries',entries,k),('laps',laps.drop(columns=['season','period_role']),lk),('eligible',reg.drop(columns=['season','race_date','circuit_id','lap_time_s']),lk),('profiles',profiles.drop(columns=['season','race_date']),k)]:
            assert not table.duplicated(keys).any() and not table[keys].isna().any().any()
            table.to_sql(name,con,index=False,if_exists='replace',chunksize=2000)
            con.execute(f"CREATE UNIQUE INDEX idx_{name} ON {name}({','.join(keys)})")
        con.executescript("""
        CREATE VIEW classification AS SELECT r.season,r.race_date,r.layout_id AS circuit_id,r.part,e.* FROM entries e JOIN races r USING(race_id);
        CREATE VIEW regression AS SELECT r.part,r.season,r.race_date,r.layout_id AS circuit_id,r.length,r.corners,r.straight,t.*,l.lap_time_s
        FROM eligible t JOIN laps l USING(race_id,driver,lap_number) JOIN entries e USING(race_id,driver) JOIN races r USING(race_id);
        CREATE VIEW clustering AS SELECT r.season,r.race_date,r.part,s.* FROM profiles s JOIN entries e USING(race_id,driver) JOIN races r USING(race_id);
        """)
        for view,count in [('classification',3458),('regression',86319),('clustering',1192),('laps JOIN entries USING(race_id,driver)',189509)]:
            assert con.execute('SELECT COUNT(*) FROM '+view).fetchone()[0]==count
        assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    con.close()
    db.replace(DB)
    tr=r[r.race_id.isin(p.TRAIN)]
    plan=dict(seed=42,training=sorted(p.TRAIN),test=sorted(p.TEST),outer=[],final_inner=groups(tr,3),
        classification='see reports/five_class/plan.json; splits here apply to regression',
        regression='mean RMSE; Ridge alpha 10 vs RF 40 trees depth 14 leaf 5 half-sample. Layout-aware. No numeric imputation. Ridge uses available columns, RF routes missing values natively. Complete geometry only; fallback if missing or known only without maps. Post-hoc correction.',
        scope='Fixed historical split. Previously examined races. No claim of independent prospective test.')
    for val in groups(tr,5):
        plan['outer'].append(dict(validation=val,inner=groups(tr[~tr.race_id.isin(val)],3)))
    dest=OUT/'protocol.json'
    if dest.exists(): assert json.loads(dest.read_bytes())==plan
    else:dest.write_text(json.dumps(plan,indent=2),encoding='utf8')
    print(DB,DB.stat().st_size,[len(z['validation']) for z in plan['outer']])
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    build()
