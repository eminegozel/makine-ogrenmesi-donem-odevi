"""Pairwise features, used directly or averaged per driver. Only earlier fit events update history."""
import numpy as np,pandas as pd
from collections import defaultdict
X=['grid_cost','grid_zero_edge','qual_edge','q3_edge','form_edge','form_on_open_track']
def features(fit,val):
    cols=['season','race_date','race_id','driver','driver_id','constructor_id','circuit_id','qual','q3_gap','grid']
    fit=fit.copy()
    fit['hit']=fit.result_order.le(3).astype(int)
    # Only permitted training results update history. Test outcomes never passed here.
    h=pd.concat([fit[cols],val[cols]],ignore_index=True)
    assert h.grid.ge(0).all()
    h['weekend']=np.log(h.qual).groupby([h.race_id,h.constructor_id]).transform('mean')
    for entity,name in [('driver_id','dr'),('constructor_id','tm')]:
        keys=['season',entity]
        t=fit.groupby(keys+['race_date'],as_index=False).hit.mean().sort_values(keys+['race_date'])
        t[name]=t.groupby(keys).hit.transform(lambda x:x.ewm(halflife=2).mean())
        left=h[keys].assign(date=pd.to_datetime(h.race_date),idx=h.index)
        right=t.assign(date=pd.to_datetime(t.race_date))
        h[name]=pd.merge_asof(left.sort_values('date'),right.sort_values('date'),on='date',by=keys,allow_exact_matches=False).set_index('idx')[name]
    h['rate']=h[['dr','tm']].mean(axis=1)
    opened=defaultdict(lambda:[3,9])
    past=fit[fit.grid.between(1,3)].groupby('race_id').hit.sum()
    turn={}
    for date,day in h[['race_id','circuit_id','race_date']].drop_duplicates().groupby('race_date'):
        for r in day.itertuples():
            lost,n=opened[r.circuit_id]
            turn[r.race_id]=lost/n
        for r in day.itertuples():
            if r.race_id in past:
                opened[r.circuit_id][0]+=3-past[r.race_id]
                opened[r.circuit_id][1]+=3
    h=h[h.season.ge(2022)]
    q=h.merge(h,on='race_id',suffixes=('_a','_b'))
    q=q[q.driver_a.ne(q.driver_b)].copy()
    q['grid_zero_edge']=q.grid_a.eq(0).astype(int)-q.grid_b.eq(0).astype(int)
    q['grid_cost']=np.log(q.grid_b.where(q.grid_b.gt(0))/q.grid_a.where(q.grid_a.gt(0)))
    q['qual_edge']=np.log(q.qual_a/q.qual_b)
    q['q3_edge']=q.q3_gap_a-q.q3_gap_b
    q['form_edge']=(q.rate_b-q.rate_a).fillna(0)+.2*(q.weekend_a-q.weekend_b).fillna(0)
    q['form_on_open_track']=q.form_edge*(q.race_id.map(turn)-1/3)
    # No head-to-head evidence -> neutral contribution. Never create a raw time.
    for edge in ('grid_cost','qual_edge','q3_edge'):
        q[edge]=q[edge].fillna(0.)
    q['grid_b']=q.grid_b.where(q.grid_b.gt(0))
    assert np.isfinite(q[X]).all().all()
    return q[['race_id','driver_a','driver_b','grid_b']+X].reset_index(drop=True)

