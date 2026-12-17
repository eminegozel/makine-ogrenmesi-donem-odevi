"""Nested group CV for both supervised tasks. Test read after selection is pinned."""
import json,sqlite3
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from build_unified import ROOT,DB,OUT,GEOM
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
import run_development as base

def read(view,test=False):
    with sqlite3.connect(DB) as con:
        df=pd.read_sql_query(f"SELECT * FROM {view} WHERE part {'=' if test else '!='} 'test' ORDER BY race_date,race_id,driver",con)
    return df

def run(view,methods,metric,evaluate):
    plan=json.loads((OUT/'protocol.json').read_bytes())
    train=set(plan['training']);test=set(plan['test'])
    assert not train&test and len(train)==80 and len(test)==12
    raw=read(view)
    assert set(raw[raw.part.eq('train')].race_id)==train and not set(raw.race_id)&test
    stats=[];choices=[];preds=[];seen=set()
    def perform(ids,ids2,scope,fold,names,data):
        assert not ids&ids2 and ids<=train and (ids2<=train or (scope=='test' and ids2==test))
        fit=data[data.race_id.isin(ids)|data.part.eq('history')].copy()
        val=data[data.race_id.isin(ids2)].copy()
        assert set(val.race_id)==ids2 and not set(val.race_id)&set(fit.race_id)
        result,decisions=evaluate(fit,val,names,scope!='inner')
        for r in result:stats.append(dict(scope=scope,fold=fold,**r))
        if scope!='inner':
            preds.append(decisions.assign(scope=scope,fold=fold))
    def select(ids,folds,label):
        used=set()
        for j,hold in enumerate(folds):
            valid=set(hold)
            assert valid<=ids and not valid&used
            used.update(valid)
            perform(ids-valid,valid,'inner',f'{label}.{j+1}',methods,raw)
        assert used==ids
        s=pd.DataFrame(stats)
        x=s[(s.scope=='inner')&s.fold.str.startswith(label+'.')&(s.role=='validation')].groupby('model')[metric].mean()
        best=(min if metric=='rmse' else max)(methods,key=lambda k:round(x[k],10))
        choices.append(dict(fold=label,selected=best,**x.to_dict()))
        print(view,label,choices[-1],flush=True)
        return best
    for i,outer in enumerate(plan['outer'],1):
        hold=set(outer['validation']);ids=train-hold
        assert not seen&hold and hold<=train
        seen.update(hold)
        best=select(ids,outer['inner'],str(i))
        perform(ids,hold,'outer',str(i),[best],raw)
    assert seen==train
    chosen=select(train,plan['final_inner'],'final')
    pd.DataFrame(choices).to_csv(OUT/(view+'_selection.csv'),index=False)
    lock=OUT/(view+'_lock.json')
    pin=dict(selected=chosen,criterion=metric,methods=methods)
    if lock.exists():assert json.loads(lock.read_bytes())==pin
    else:lock.write_text(json.dumps(pin,indent=2),encoding='utf8')
    names=methods if view=='regression' else ['logistic',chosen if chosen!='logistic' else max(['ann8','ann16'],key=choices[-1].get)]
    perform(train,test,'test','final',names,pd.concat([raw,read(view,True)],ignore_index=True))
    s=pd.DataFrame(stats)
    s.to_csv(OUT/(view+'_metrics.csv'),index=False)
    z=pd.concat(preds,ignore_index=True)
    z.to_csv(OUT/(view+'_predictions.csv'),index=False)
    print(s[(s.scope=='test')].round(4).to_string(index=False))
    print(s[(s.scope=='outer')&(s.role=='validation')].groupby('model')[metric].agg(['mean','size']))

from sklearn.preprocessing import StandardScaler

def usable_map(d):
    return (np.isfinite(d[GEOM]).all(axis=1) & d.length.gt(0) &
            d.corners.gt(0) & d.corners.mod(1).eq(0) & d.straight.between(0,100))

class GuardedRegressor:
    """Two fits per training fold. Never impute physical measurements."""
    def __init__(self,name):
        if name not in ('ridge','forest'): raise ValueError(name)
        self.name=name
        spec=base.SPEC['regression']
        self.cols=spec['numeric']+spec['categorical']
        assert len(self.cols)==23 and set(self.cols).isdisjoint(GEOM)

    def _fit(self,d,geometry,omit=()):
        from sklearn.compose import ColumnTransformer
        from sklearn.preprocessing import OneHotEncoder
        spec=base.SPEC['regression']
        nums=[c for c in spec['numeric'] if c not in omit]
        cats=spec['categorical']
        blocks=[('numeric',StandardScaler(),nums),
                ('categorical',OneHotEncoder(handle_unknown='ignore',sparse_output=False),cats)]
        cols=nums+cats
        if geometry:
            if not usable_map(d).all():raise ValueError('Invalid geometry')
            cols=cols+GEOM
            blocks.append(('geometry',StandardScaler(),GEOM))
        if self.name=='ridge':
            d=d.dropna(subset=nums)
        if not len(d): raise ValueError('No training support')
        learner=Ridge(alpha=10.) if self.name=='ridge' else RandomForestRegressor(
            n_estimators=40,max_depth=14,min_samples_leaf=5,max_samples=.5,n_jobs=4,random_state=42)
        return make_pipeline(ColumnTransformer(blocks),learner).fit(d[cols],d.lap_time_s)

    def fit(self,d):
        if not d.part.eq('train').all(): raise ValueError('Training races only')
        self.training=d[self.cols+GEOM+['lap_time_s']].copy()
        good=self.training[usable_map(self.training)]
        self.no_support=set(d.circuit_id)-set(good.circuit_id)
        self.basic=self._fit(self.training,False)
        self.full=self._fit(good,True) if len(good) else None
        self.models={(False,()):self.basic,(True,()):self.full}
        return self

    def route(self,d):
        return usable_map(d) & ~d.circuit_id.isin(self.no_support) & (self.full is not None)

    def predict(self,d):
        # Only the availability mask determines the columns. Fit on training rows only.
        y=np.empty(len(d))
        flags=self.route(d).to_numpy()
        nums=base.SPEC['regression']['numeric']
        masks=d[nums].isna().to_numpy() if self.name=='ridge' else np.zeros((len(d),0),bool)
        patterns,ix=np.unique(np.column_stack([flags,masks]),axis=0,return_inverse=True)
        for i,pattern in enumerate(patterns):
            geo=bool(pattern[0])
            omit=tuple(c for c,missing in zip(nums,pattern[1:]) if missing)
            if (geo,omit) not in self.models:
                train=self.training
                if geo:train=train[usable_map(train)]
                self.models[geo,omit]=self._fit(train,geo,omit)
            model=self.models[geo,omit]
            mask=ix.ravel()==i
            y[mask]=model.predict(d.loc[mask,model.feature_names_in_])
        return y

def reg(fit,val,names,report):
    from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score,mean_absolute_percentage_error
    spec=base.SPEC['regression']
    cols=spec['numeric']+spec['categorical']+GEOM
    assert len(cols)==26 and not set(cols)&{'result_order','lap_time_s','position','sector1_s','sector2_s','sector3_s'}
    pred=val[['race_id','driver','lap_number','lap_time_s']].copy()
    pred['missing_numeric']=val[spec['numeric']].isna().sum(axis=1)
    pred['unknown_compound']=val.tyre_compound.isna()
    rows=[]
    for name in list(names)+['mean','track']:
        if name in names:
            pipe=GuardedRegressor(name).fit(fit)
            pred['uses_geometry']=pipe.route(val).to_numpy()
        for role,d in [('train',fit),('validation',val)]:
            if role=='train' and not report:continue
            if name=='mean':y=np.full(len(d),fit.lap_time_s.mean())
            elif name=='track':y=d.circuit_id.map(fit.groupby('circuit_id').lap_time_s.mean()).fillna(fit.lap_time_s.mean()).to_numpy()
            else:y=pipe.predict(d[cols])
            if role=='validation':pred[name]=y
            t=d.lap_time_s
            mse=mean_squared_error(t,y)
            rows.append(dict(model=name,role=role,n=len(d),mae=mean_absolute_error(t,y),mse=mse,rmse=np.sqrt(mse),r2=r2_score(t,y),mape=100*mean_absolute_percentage_error(t,y)))
    return rows,pred
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with threadpool_limits(limits=2):run('regression',['ridge','forest'],'rmse',reg)
