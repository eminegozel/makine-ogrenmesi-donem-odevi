"""Known configuration changes, keyed by event and venue, never by country.
Sources: https://www.formula1.com/en/racing/2020/sakhir
https://www.formula1.com/en/racing/2023/hungary
https://www.formula1.com/en/latest/article/circuit-de-barcelona-catalunya-to-feature-new-configuration-for-2023-spanish.6ZQgemg7eOlAJbBtu56PHE
https://www.formula1.com/en/latest/article/need-to-know-the-most-important-facts-stats-and-trivia-ahead-of-the-2023-singapore.361ZHWFD1aZr8opUZr70yJ
"""
def layout(venue,year,event):
    if event=='2020_Sakhir Grand Prix':
        assert venue=='bahrain'
        return venue+'_outer'
    if venue in ('catalunya','marina_bay'):
        return venue+('_2023on' if year>=2023 else '_pre2023')
    return venue

def attach_layout(races):
    data=races.copy()
    data['layout_id']=[layout(v,int(y),r) for v,y,r in zip(data.circuit_id,data.season,data.race_id)]
    return data

def map_valid(m,cols):
    import numpy as np
    ok=m.date.str[:10].lt(m.race_date)&np.isfinite(m[cols]).all(axis=1)
    # The archived 2023 Hungaroring distance (~4830 m) conflicts with the
    # published 4381 m. Quarantine instead of synthesizing measurements.
    ok &= ~m.race_id.eq('2023_Hungarian Grand Prix')
    return ok & m.length.gt(0)&m.corners.gt(0)&m.straight.between(0,100)
