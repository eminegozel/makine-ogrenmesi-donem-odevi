"""Five-class retrospective experiment. Prior experiment files remain untouched."""
from forward_check import ROOT,verify_inputs,read,key,features,X,threadpool_limits
import pandas as pd,numpy as np,json
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold
from scipy.optimize import linear_sum_assignment
OUT=ROOT/'reports/five_class'
plan=json.loads((OUT/'plan.json').read_bytes())
models=plan['models']
stats=[];predictions=[];choices=[]
def target(order):
    assert order.notna().all() and order.gt(0).all()
    return np.searchsorted([1,2,3,10],order)
def splits(d,k):
    splitter=StratifiedGroupKFold(k,shuffle=True,random_state=42)
    seen=set()
    for a,b in splitter.split(d,target(d.result_order),d.race_id):
        fit,val=d.iloc[a],d.iloc[b]
        assert not set(val.race_id)&(set(fit.race_id)|seen)
        assert len(set(target(val.result_order)))==5
        seen.update(val.race_id)
        yield fit,val
    assert seen==set(d.race_id)
def score(d,p,name,scope,fold,role):
    actual=target(d.result_order)
    pred=np.asarray(p,dtype=int)
    cm=confusion_matrix(actual,pred,labels=range(5))
    pr,re,f,_=precision_recall_fscore_support(actual,pred,labels=range(5),average='macro',zero_division=0)
    stats.append(dict(scope=scope,fold=fold,role=role,model=name,n=len(d),accuracy=(actual==pred).mean(),macro_p=pr,macro_r=re,macro_f1=f,podium=cm[:3,:3].sum(),slots=cm[:3,:3].trace(),matrix=json.dumps(cm.tolist())))
    return f
def frame(q,labels):
    idx=lambda c:pd.MultiIndex.from_frame(q[['race_id','driver_'+c]])
    a,b=[labels.reindex(idx(c)).to_numpy() for c in ('a','b')]
    assert np.isfinite(a).all() and np.isfinite(b).all()
    keep=a!=b
    pairs=q[keep]
    return pairs[X],(b<a)[keep].astype(int),1/pairs.groupby('race_id').race_id.transform('size')
def direct(q):
    # One pre-start feature vector per driver, relative to the other entrants.
    return q.groupby(['race_id','driver_b'])[X].mean().rename_axis(index=key)
def predict(m,q,style):
    if style=='pair':
        s=q[['race_id','driver_b','grid_b']].copy()
        s['s']=(m.predict_proba(q[X])[:,1]+1-m.predict_proba(-q[X])[:,1])/2
        z=s.groupby(['race_id','driver_b'],as_index=False).agg(s=('s','mean'),grid=('grid_b','first'))
        z=z.sort_values(['race_id','s','grid','driver_b'],ascending=[True,False,True,True])
        z['p']=target(z.groupby('race_id').cumcount()+1)
        return z.rename(columns={'driver_b':'driver'}).set_index(key).p
    z=direct(q)
    logp=np.log(np.maximum(m.predict_proba(z),1e-100))
    assert list(m.classes_)==list(range(5))
    out=np.full(len(z),-1)
    for indices in z.groupby(level=0).indices.values():
        slots=target(pd.Series(range(1,len(indices)+1)))
        # Exactly one P1, P2 and P3, seven P4-10, remaining slots P11+.
        r,c=linear_sum_assignment(-logp[indices][:,slots])
        out[indices[r]]=slots[c]
    assert min(out)>=0
    return pd.Series(out,index=z.index)
def experiment(train,val,scope,fold,methods,save=False):
    assert set(train.race_id).isdisjoint(val.race_id)
    assert train.part.eq('train').all()
    fit=pd.concat([history,train],ignore_index=True)
    blind=val.drop(columns=['result_order','finish_status','position_text'])
    q=features(fit,blind)
    if save:
        pd.testing.assert_frame_equal(q,features(fit,blind.assign(result_order=-99,finish_status='?')))
    a=q[q.race_id.isin(train.race_id)]
    b=q[q.race_id.isin(val.race_id)]
    labels=pd.Series(target(train.result_order),index=pd.MultiIndex.from_frame(train[key]))
    xp,yp,w=frame(a,labels)
    xd=direct(a)
    yd=labels.reindex(xd.index).to_numpy()
    assert np.isfinite(yd).all()
    majority=int(labels.mode()[0])
    result={}
    out=val[key+['season','part','result_order']].copy()
    out['actual']=target(val.result_order)
    for name in methods+['grid','majority']:
        if name in methods:
            style,kind=name.split('_')
            pair=style=='pair'
            clf=LogisticRegression(C=1,fit_intercept=not pair,max_iter=1500) if kind=='logistic' else MLPClassifier(hidden_layer_sizes=(int(kind[3:]),),activation='tanh',solver='lbfgs',alpha=1 if pair else 10,max_iter=2000,random_state=42)
            m=make_pipeline(StandardScaler(with_mean=not pair),clf)
            if pair:m.fit(xp,yp,**{m.steps[-1][0]+'__sample_weight':w})
            else:m.fit(xd,yd)
            assert np.max(clf.n_iter_)<clf.max_iter
        for role,d,rows in [('train',train,a),('validation',val,b)]:
            if role=='train' and not save:continue
            if name=='grid':
                p=np.full(len(d),majority)
                ok=d.grid.gt(0)
                p[ok]=target(d.loc[ok,'grid'])
            elif name=='majority':p=np.full(len(d),majority)
            else:
                p=predict(m,rows,style).reindex(pd.MultiIndex.from_frame(d[key])).to_numpy()
                assert np.isfinite(p).all()
                for race,ix in d.groupby('race_id').indices.items():
                    assert np.bincount(p[ix]).tolist()==[1,1,1,7,len(ix)-10]
            f=score(d,p,name,scope,fold,role)
            if role=='validation':
                result[name]=f
                out[name]=p
    if save:predictions.append(out.assign(scope=scope,fold=fold))
    return result
def select(folds,scope):
    s=pd.DataFrame([experiment(t,v,scope,i,models) for i,(t,v) in enumerate(folds,1)]).mean()
    best=max(models,key=lambda name:round(s[name],10))
    choices.append(dict(scope=scope,selected=best,**s.to_dict()))
    print(scope,best,s.round(4).to_dict(),flush=True)
    return best
def main():
    global history
    stats.clear();predictions.clear();choices.clear()
    verify_inputs()
    raw=read('classification')
    history=raw[raw.part.eq('history')]
    dev=raw[raw.part.eq('train')]
    assert dev.race_id.nunique()==80
    forward=select([(dev[dev.season<y],dev[dev.season==y]) for y in (2023,2024)],'time_cv')
    for i,(t,v) in enumerate(splits(dev,5),1):
        best=select(splits(t,3),'inner'+str(i))
        experiment(t,v,'outer',i,[best],True)
    grouped=select(splits(dev,3),'final_cv')
    lock=OUT/'selection.json'
    if lock.exists():assert json.loads(lock.read_bytes())==choices
    else:lock.write_text(json.dumps(choices,indent=2))
    test=read('classification',True)
    assert len(test)==239 and test.race_id.nunique()==12
    experiment(dev,test,'held12',0,models,True)
    all25=pd.concat([dev[dev.season==2025],test],ignore_index=True)
    t=dev[dev.season<2025]
    assert t.race_date.max()<all25.race_date.min()
    experiment(t,all25,'season25',0,models,True)
    metrics=pd.DataFrame(stats)
    metrics.to_csv(OUT/'metrics.csv',index=False)
    pr=pd.concat(predictions,ignore_index=True)
    assert not pr.duplicated(['scope']+key).any()
    pr.to_csv(OUT/'predictions.csv',index=False)
    for scope,best in [('held12',grouped),('season25',forward)]:
        z=pr[pr.scope==scope]
        rows=[]
        for race,g in z.groupby('race_id'):
            row={'race_id':race}
            for c in ['grid',best]:
                row[c]=precision_recall_fscore_support(g.actual,g[c],average='macro',zero_division=0)[2]
                row[c+'_exact']=int(((g[c]==g.actual)&g.actual.lt(3)).sum()==3)
            rows.append(row)
        r=pd.DataFrame(rows)
        r.to_csv(OUT/(scope+'_races.csv'),index=False)
        diff=r[best]-r.grid
        print(scope,best,np.quantile(np.random.default_rng(42).choice(diff,(10000,len(r))).mean(1),[.025,.975]),r.filter(like='_exact').sum().to_dict())
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with threadpool_limits(limits=2):main()
