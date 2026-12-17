"""Offline raw-to-model consistency checks. No changes to processed inputs."""
import contextlib, io, tempfile, sqlite3, json, hashlib
from pathlib import Path
import pandas as pd
import build_task_data as prep
from build_unified import ROOT,DB,OUT,GEOM,verify_inputs
import run_podium_assignment as p
from verify_sources import external,laps
def compare(a,b,k):
    assert len(a)==len(b) and not a.duplicated(k).any() and not b.duplicated(k).any()
    a=a.where(a.notna(),float("nan"))
    b=b.where(b.notna(),float("nan"))
    pd.testing.assert_frame_equal(a.set_index(k).sort_index().sort_index(axis=1),
        b.set_index(k).sort_index().sort_index(axis=1),check_dtype=False,rtol=1e-13,atol=1e-13)
def check():
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    verify_inputs()
    laps()
    external()
    k=['race_id','driver'];lk=k+['lap_number']
    raw=p.source()
    results=pd.read_csv(ROOT/'data/processed/race_results_2018_2025.csv')
    common=sorted(set(results)&set(raw))
    compare(raw[common],results[common],k)
    with tempfile.TemporaryDirectory() as tmp:
        old=prep.OUT
        try:
            prep.OUT=Path(tmp)
            with contextlib.redirect_stdout(io.StringIO()):prep.main()
        finally:prep.OUT=old
        for name,keys in [('regression',lk),('clustering',k),('cluster_eligibility',k)]:
            compare(pd.read_csv(Path(tmp)/(name+'.csv')),pd.read_csv(old/(name+'.csv')),keys)
    with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as con:
        def read(table):return pd.read_sql_query('SELECT * FROM '+table,con)
        orig=pd.read_csv(ROOT/'data/processed/f1_laps_2018_2026.csv',low_memory=False).query('season<=2025')
        compare(orig.drop(columns=['season','period_role']),read('laps'),lk)
        compare(raw.drop(columns=['season','race_date','circuit_id']),read('entries'),k)
        maps=read('original_maps')
        source=pd.read_csv(ROOT/'reports/geometry/inputs.csv').rename(columns={'race_date':'layout_day'})
        compare(source,maps[source.columns],['race_id'])
        races=read('races').query('season>=2022')
        compare(races[['race_id']+GEOM].dropna(),maps.loc[maps.reason.eq('accepted'),['race_id']+GEOM],['race_id'])
        reg=read('regression')
        ref=pd.read_csv(old/'regression.csv').query('season>=2022')
        compare(ref.drop(columns='circuit_id'),reg.drop(columns=GEOM+['part','circuit_id']),lk)
        compare(read('clustering').drop(columns='part'),pd.read_csv(old/'clustering.csv').query('2022<=season<=2024'),k)
        assert reg.weather_missing.eq(reg.weather_age_s.isna()).all()
        assert reg.weather_age_s.dropna().between(0,120).all()
        assert reg.groupby('race_id').part.nunique().max()==1
        for name in ('classification','regression','clustering'):
            d=read(name)
            counts=d.groupby('part').agg(lambda x:x.isna().sum()).T
            counts.to_csv(OUT/(name+'_missing.csv'))
        flags=reg[lk+['part']].copy()
        flags['missing_fields']=reg.isna().apply(lambda x:','.join(x[x].index),axis=1)
        flags[flags.missing_fields.ne('')].to_csv(OUT/'incomplete_laps.csv',index=False)
        print('SQLite + regenerated tables verified',len(raw),len(reg),len(read('clustering')))
if __name__=='__main__':check()
