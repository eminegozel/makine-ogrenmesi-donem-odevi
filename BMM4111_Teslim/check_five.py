from five_class import *
from sklearn.metrics import f1_score
def check():
    verify_inputs()
    p=pd.read_csv(OUT/'predictions.csv')
    rows=[]
    for scope in ['outer','held12','season25','chronological12']:
        d=p[p.scope.eq(scope)] if scope!='chronological12' else p[p.scope.eq('season25')&p.part.eq('test')]
        assert not d.duplicated(key).any()
        assert np.array_equal(d.actual,target(d.result_order))
        for c in models+['grid','majority']:
            if d[c].isna().any():continue
            cm=confusion_matrix(d.actual,d[c],labels=range(5))
            if c in models:
                assert np.array_equal(cm.sum(axis=0),cm.sum(axis=1))
            rows.append(dict(scope=scope,model=c,races=d.race_id.nunique(),n=len(d),accuracy=np.mean(d.actual==d[c]),macro_f1=f1_score(d.actual,d[c],average='macro'),podium=cm[:3,:3].sum(),slots=cm[:3,:3].trace(),exact=((d[c]==d.actual)&d.actual.lt(3)).groupby(d.race_id).sum().eq(3).sum()))
    pd.DataFrame(rows).to_csv(OUT/'comparison.csv',index=False)
    raw=pd.concat([read('classification'),read('classification',True)],ignore_index=True)
    t=raw[raw.season<2025]
    v=raw[raw.season==2025]
    assert t.race_date.max()<v.race_date.min()
    first=v[v.race_date.eq(v.race_date.min())]
    a=features(t,v)
    b=features(t,first)
    for q in [a,b]:
        assert set(X).isdisjoint({'result_order','position_text','finish_status'})
    pd.testing.assert_frame_equal(a[a.race_id.isin(first.race_id)].reset_index(drop=True),b[b.race_id.isin(first.race_id)].reset_index(drop=True))
    for name in ['held12','season25']:
        races=pd.read_csv(OUT/(name+'_races.csv'))
        print(name, (races.direct_ann16-races.grid).round(10).apply(np.sign).value_counts().to_dict())
    print('PASS')
if __name__=='__main__':check()
