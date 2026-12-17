import unittest,sqlite3
import pandas as pd
import numpy as np
from nested_course import DB,GEOM,read,GuardedRegressor,threadpool_limits

class TestCircuit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with sqlite3.connect(DB) as con:
            cls.r=pd.read_sql_query('SELECT * FROM races',con).set_index('race_id')
        cls.a=read('regression').groupby('race_id').head(4).reset_index(drop=True)
    def test_countries(self):
        for races in [['Italian','Emilia Romagna'],['Miami','United States','Las Vegas']]:
            self.assertEqual(len(set(self.r.loc['2025_'+n+' Grand Prix','layout_id'] for n in races)),len(races))
    def test_reconfigured(self):
        for a,b in [('2020_Bahrain','2020_Sakhir'),('2022_Spanish','2023_Spanish'),('2022_Singapore','2023_Singapore')]:
            part=self.r.loc[[a+' Grand Prix',b+' Grand Prix']]
            self.assertEqual(part.circuit_id.nunique(),1)
            self.assertEqual(part.layout_id.nunique(),2)
        self.assertEqual(self.r.loc['2020_Austrian Grand Prix','layout_id'],self.r.loc['2020_Styrian Grand Prix','layout_id'])
    def test_map_dates(self):
        r=self.r[self.r.season>=2022]
        self.assertEqual(r.length.count(),84)
        self.assertTrue(r.loc['2023_Hungarian Grand Prix',GEOM].isna().all())
        self.assertTrue((r.dropna(subset=GEOM).date.str[:10]<r.dropna(subset=GEOM).race_date).all())
    def test_fallback(self):
        for name in ['ridge','forest']:
            m=GuardedRegressor(name).fit(self.a)
            self.assertFalse(m.route(self.a[self.a.circuit_id.eq('suzuka')]).any())
            self.assertTrue(m.route(self.a).any())
            self.assertFalse(set(m.basic.feature_names_in_)&set(GEOM))
            self.assertFalse(set(m.full[0].transformers_[0][2])&set(GEOM))
            row=self.a.loc[m.route(self.a)].iloc[:1].copy()
            for col in GEOM:
                tmp=row.copy()
                tmp[col]=np.nan
                self.assertFalse(m.route(tmp).any())
                np.testing.assert_allclose(m.predict(tmp),m.basic.predict(tmp[m.cols]))
            np.testing.assert_allclose(m.predict(row),m.predict(row.assign(lap_time_s=-1000)))
            with self.assertRaises(ValueError):m.fit(self.a.assign(part='test'))
    def test_missing_signals(self):
        from sklearn.impute import SimpleImputer
        for name in ('ridge','forest'):
            m=GuardedRegressor(name).fit(self.a)
            d=self.a[m.route(self.a)].iloc[:3].copy()
            d.loc[d.index[0],'tyre_age_laps']=np.nan
            d.loc[d.index[1],'track_temp_c']=np.nan
            d.loc[d.index[2],'tyre_compound']=np.nan
            before=d.copy(deep=True)
            pred=m.predict(d)
            assert np.isfinite(pred).all()
            pd.testing.assert_frame_equal(before,d)
            for (geom,omit),model in m.models.items():
                assert not any(isinstance(v,SimpleImputer) for v in model.get_params().values())
                assert not set(omit)&set(model.feature_names_in_)
            if name=='ridge':
                assert (True,('tyre_age_laps',)) in m.models
                assert (True,('track_temp_c',)) in m.models
    def test_raw_retained(self):
        with sqlite3.connect(DB) as con:
            a=pd.read_sql_query('SELECT * FROM original_maps',con)
        self.assertEqual(a.reason.value_counts().to_dict(),dict(accepted=84,future_map=4,incomplete=3,conflicting_length=1))
        self.assertGreater(a.loc[a.reason.eq('conflicting_length'),'length'].item(),4800)
    def test_locks(self):
        from build_unified import verify_inputs
        verify_inputs()
    def test_all_missing(self):
        x=self.a.copy()
        x[GEOM]=np.nan
        m=GuardedRegressor('ridge').fit(x)
        self.assertIsNone(m.full)
        self.assertFalse(m.route(self.a).any())

if __name__=='__main__':
    with threadpool_limits(limits=2):unittest.main()
