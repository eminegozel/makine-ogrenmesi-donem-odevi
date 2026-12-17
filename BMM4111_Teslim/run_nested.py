"""Reproduction entry point. python run_nested.py or python run_nested.py --summarize"""
import json,sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score,confusion_matrix
from nested_course import OUT,read,run,reg,threadpool_limits

from build_unified import build

def summarize():
    plan=json.loads((OUT/'protocol.json').read_bytes())
    for task,metric,baseline in [('regression','rmse','track')]:
        scores=pd.read_csv(OUT/(task+'_metrics.csv'))
        o=scores.query("scope=='outer' and role=='validation'")
        selected=o[~o.model.isin(['grid','majority','mean','track'])]
        assert len(selected)==5
        print(task,selected[metric].mean(),o[o.model==baseline][metric].mean())
        t=pd.read_csv(OUT/(task+'_predictions.csv'),dtype={'fold':str},low_memory=False)
        assert set(t.query("scope=='test'").race_id)==set(plan['test'])
        for i,fold in enumerate(plan['outer'],1):
            assert set(t[(t.scope=='outer')&(t.fold==str(i))].race_id)==set(fold['validation'])
        assert not t.duplicated(['race_id','driver']+(['lap_number'] if task=='regression' else [])).any()
        test=t[t.scope.eq('test')]
        if task=='regression':

            assert len(test)==12312
            x,y=test.lap_time_s,test.ridge
            fig,ax=plt.subplots(figsize=(6,5))
            ax.scatter(x,y,s=5,alpha=.25,color='#166874')
            low=min(x.min(),y.min())-2; high=max(x.max(),y.max())+2
            ax.plot([low,high],[low,high],'--',color='#a13b20')
            ax.set(xlabel='Gerçek tur süresi (s)',ylabel='Ridge tahmini (s)',title='12 yarış • 12.312 tur',xlim=(low,high),ylim=(low,high))
            fig.tight_layout();fig.savefig(OUT/'ridge.png',dpi=150);plt.close(fig)
            sample=test.sample(20,random_state=42).sort_values('lap_time_s')[['lap_time_s','ridge']].round(1)
            sample.to_csv(OUT/'draw.csv',index=False)
            print(sample.to_string(index=False))
    d=read('clustering').sort_values(['race_date','race_id','driver'])
    assert len(d)==1192 and set(d.race_id)<=set(plan['training'])
    cols=[c for c in d if (c.startswith('ratio_') or c in ['stint_count','new_tyre_stint_ratio']) and d[c].nunique()>1]
    assert len(cols)==7
    x=StandardScaler().fit_transform(d[cols])
    labels={k:KMeans(n_clusters=k,n_init=20,random_state=42).fit_predict(x) for k in range(2,9)}
    scores={k:silhouette_score(x,v) for k,v in labels.items()}
    d['cluster']=labels[max(scores,key=scores.get)]
    d.to_csv(OUT/'clusters.csv',index=False)
    profiles=d.groupby('cluster')[cols].mean()
    profiles['count']=d.groupby('cluster').size()
    profiles.to_csv(OUT/'profiles.csv')
    (OUT/'silhouette.json').write_text(json.dumps(scores,indent=2))
    print(profiles.round(3).to_string())

if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with threadpool_limits(limits=2):
        if '--summarize' not in sys.argv:
            build()
            import five_class, check_five
            five_class.main()
            check_five.check()
            run('regression',['ridge','forest'],'rmse',reg)
        summarize()
        print('PASS',OUT)

