"""Build task-specific tables without fitting anything or scoring the 2025 test."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data/tasks'
WEATHER = ['air_temp_c', 'track_temp_c', 'humidity_pct', 'pressure_mbar',
           'rainfall', 'wind_speed_ms', 'wind_direction_deg']
COMPOUNDS = ['HARD', 'MEDIUM', 'SOFT', 'INTERMEDIATE', 'WET',
             'SUPERSOFT', 'ULTRASOFT', 'HYPERSOFT']
PREDICTION_LAP = 20
MAX_WEATHER_AGE_S = 120
KEYS = ['season', 'race_id', 'driver', 'race_date']


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def backward_weather(rows, all_laps, when="lap_end_session_s"):
    """Latest recorded measurement at/before each observation, within same race."""
    observations = all_laps[['race_id', 'weather_session_s'] + WEATHER].dropna(subset=['weather_session_s']).drop_duplicates()
    assert not observations.duplicated(['race_id', 'weather_session_s']).any(), 'Conflicting weather readings'
    pieces = []
    for race, block in rows.groupby('race_id', sort=False):
        readings = observations[observations.race_id.eq(race)].drop(columns='race_id').sort_values('weather_session_s')
        base = block.drop(columns=['weather_session_s'] + WEATHER).sort_values(when)
        part = pd.merge_asof(base, readings, left_on=when, right_on='weather_session_s',
                             direction='backward', tolerance=MAX_WEATHER_AGE_S)
        pieces.append(part)
    result = pd.concat(pieces, ignore_index=True)
    age = result[when] - result.weather_session_s
    assert age.dropna().between(0, MAX_WEATHER_AGE_S).all()
    result['weather_age_s'] = age
    result['weather_missing'] = result.weather_session_s.isna().astype(int)
    return result


def features(rows):
    x = rows.copy()
    status = x.track_status.fillna('').astype(str).str.replace(r'\.0$', '', regex=True)
    assert status.str.fullmatch('[124567]*').all(), 'Unknown track status code'
    for code, name in [('2', 'yellow'), ('4', 'safety_car'), ('5', 'red'), ('6', 'vsc'), ('7', 'vsc_ending')]:
        x['track_' + name] = status.str.contains(code, regex=False).astype(int)
    x['track_status_missing'] = status.eq('').astype(int)
    x['tyre_compound'] = x.tyre_compound.replace('UNKNOWN', np.nan)
    angle = np.deg2rad(x.wind_direction_deg)
    x['wind_direction_sin'], x['wind_direction_cos'] = np.sin(angle), np.cos(angle)
    return x


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lap_path = ROOT / 'data/processed/f1_laps_2018_2026.csv'
    result_path = ROOT / 'data/processed/race_results_2018_2025.csv'
    laps = pd.read_csv(lap_path, low_memory=False, dtype={'track_status': 'string'})
    laps = laps[laps.season.between(2018, 2025)].copy()
    for col in ['accurate_lap', 'deleted_lap', 'generated_lap', 'fresh_tyre', 'rainfall']:
        laps[col] = laps[col].astype('string').str.lower().map({'true': 1., 'false': 0.})
    results = pd.read_csv(result_path)
    race_meta = results[['race_id', 'race_date', 'circuit_id']].drop_duplicates()
    assert not race_meta.race_id.duplicated().any()
    laps = laps.merge(race_meta, on='race_id', how='left', validate='many_to_one')
    assert laps.race_date.notna().all()
    audit = {'prediction_lap': PREDICTION_LAP, 'weather_max_age_s': MAX_WEATHER_AGE_S,
             'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [lap_path, result_path]}}
    categorical = ['team', 'circuit_id', 'tyre_compound']
    numeric = ['tyre_age_laps', 'fresh_tyre', 'stint', 'air_temp_c', 'track_temp_c',
               'humidity_pct', 'pressure_mbar', 'rainfall', 'wind_speed_ms',
               'wind_direction_sin', 'wind_direction_cos', 'weather_age_s', 'weather_missing',
               'track_yellow', 'track_safety_car', 'track_red', 'track_vsc',
               'track_vsc_ending', 'track_status_missing']

    # No final-result condition is allowed in observation selection.
    cls = laps[laps.lap_number.eq(PREDICTION_LAP) & laps.generated_lap.eq(0) & laps.lap_end_session_s.notna()].copy()
    audit['classification_original_future_weather'] = int(cls.weather_session_s.gt(cls.lap_end_session_s).sum())
    cls = features(backward_weather(cls, laps))
    cls = cls.merge(results[['race_id', 'driver', 'result_order']], on=['race_id', 'driver'], validate='one_to_one')
    cls['finish_group'] = pd.cut(cls.result_order, [0, 3, 10, 100], labels=['1-3', '4-10', '11+'])
    assert cls.finish_group.notna().all()
    audit['classification_weather_missing_after_alignment'] = int(cls.weather_missing.sum())
    cls_table = cls[KEYS + categorical + numeric + ['finish_group']].copy()

    # Filters are only for conditional clean-lap regression, not for other tasks.
    reg = laps.copy()
    steps = [{'filter': '2018-2025 input', 'remaining': len(reg)}]
    rules = [
        ('positive target and observed end time', lambda d: d.lap_time_s.gt(0) & d.lap_end_session_s.notna()),
        ('not generated', lambda d: d.generated_lap.eq(0)),
        ('accurate timing flag', lambda d: d.accurate_lap.eq(1)),
        ('not deleted (unknown excluded)', lambda d: d.deleted_lap.eq(0)),
        ('no pit entry or exit in lap', lambda d: d.pit_in_session_s.isna() & d.pit_out_session_s.isna()),
    ]
    for name, rule in rules:
        before = len(reg)
        reg = reg[rule(reg)].copy()
        steps.append({'filter': name, 'remaining': len(reg), 'removed': before - len(reg)})
    reg = features(backward_weather(reg, laps, "lap_start_session_s"))
    reg_numeric = ['lap_number'] + numeric
    reg_table = reg[KEYS + categorical + reg_numeric + ['lap_time_s']].copy()
    audit['regression_filters'] = steps
    audit['regression_weather_missing_after_alignment'] = int(reg.weather_missing.sum())

    # Race-level tyre profiles. No timing/regression target or final order used.
    cluster_rows, cluster_review = [], []
    observed = laps[laps.generated_lap.eq(0)].copy()
    race_max = observed.groupby('race_id').lap_number.max()
    for (race, driver), group in observed.groupby(['race_id', 'driver'], sort=True):
        first = group.iloc[0]
        meta = {k: first[k] for k in KEYS}
        maximum = race_max[race]
        coverage = group.lap_number.max() / maximum
        valid = group.tyre_compound.isin(COMPOUNDS) & group.stint.notna()
        quality = float(valid.mean())
        reason = ''
        if maximum < PREDICTION_LAP:
            reason = 'race_fewer_than_20_observed_laps'
        elif coverage < .8:
            reason = 'less_than_80pct_observed_race_distance'
        elif quality < .95:
            reason = 'less_than_95pct_known_tyre_and_stint'
        known = group[valid]
        stints = known.groupby('stint')
        if not reason and (stints.tyre_compound.nunique().gt(1).any() or stints.fresh_tyre.nunique().gt(1).any()):
            reason = 'inconsistent_compound_or_fresh_flag_within_stint'
        if not reason and stints.fresh_tyre.first().isna().any():
            reason = 'missing_stint_fresh_flag'
        cluster_review.append({**meta, 'distance_coverage': coverage, 'tyre_record_coverage': quality,
                               'included': not bool(reason), 'reason': reason})
        if reason:
            continue
        proportions = known.tyre_compound.value_counts(normalize=True)
        profile = {**meta, **{f'ratio_{c.lower()}': float(proportions.get(c, 0)) for c in COMPOUNDS},
                   'stint_count': int(stints.ngroups), 'new_tyre_stint_ratio': float(stints.fresh_tyre.first().mean())}
        cluster_rows.append(profile)
    cluster = pd.DataFrame(cluster_rows)
    cluster_features = [f'ratio_{c.lower()}' for c in COMPOUNDS] + ['stint_count', 'new_tyre_stint_ratio']
    assert np.allclose(cluster[[f'ratio_{c.lower()}' for c in COMPOUNDS]].sum(axis=1), 1.)
    pd.DataFrame(cluster_review).to_csv(OUT / 'cluster_eligibility.csv', index=False)
    # All tables retain metadata for grouping, but only allow-listed columns become X.
    feature_spec = {
        'classification': {'categorical': categorical, 'numeric': numeric, 'target': 'finish_group'},
        'regression': {'categorical': categorical, 'numeric': reg_numeric, 'target': 'lap_time_s'},
        'clustering': {'categorical': [], 'numeric': cluster_features, 'target': None},
        'metadata_not_features': KEYS,
    }
    tables = {'classification': cls_table, 'regression': reg_table, 'clustering': cluster}
    audit['tables'] = {}
    for name, table in tables.items():
        unique = ['race_id', 'driver'] + (['lap_number'] if name == 'regression' else [])
        assert not table.duplicated(unique).any()
        table = table.sort_values(['race_date', 'race_id', 'driver'] + (['lap_number'] if name == 'regression' else []))
        table.to_csv(OUT / f'{name}.csv', index=False)
        audit['tables'][name] = {'rows_by_year': table.groupby('season').size().to_dict(),
                                'columns': list(table.columns), 'total_rows': len(table)}
    audit['cluster_exclusions'] = pd.DataFrame(cluster_review).query('included == False').reason.value_counts().to_dict()
    audit['test_scored'] = False
    save_json(OUT / 'feature_spec.json', feature_spec)
    splits = {'test_year': 2025, 'external_year_excluded': 2026, 'folds': [
        {'validation_year': 2023, 'long_train_years': list(range(2018, 2023)), 'recent_train_years': [2022]},
        {'validation_year': 2024, 'long_train_years': list(range(2018, 2024)), 'recent_train_years': [2022, 2023]}]}
    save_json(OUT / 'splits.json', splits)
    races = laps[['race_id', 'season', 'race_date']].drop_duplicates().sort_values('race_date')
    races['role'] = np.where(races.season.eq(2025), 'held_out_test', 'development')
    races.to_csv(OUT / 'race_splits.csv', index=False)
    assert races[races.season.le(2024)].race_date.max() < races[races.season.eq(2025)].race_date.min()
    for fold in splits['folds']:
        assert max(fold['long_train_years']) < fold['validation_year'] < 2025
        assert max(fold['recent_train_years']) < fold['validation_year']
    save_json(OUT / 'preparation_audit.json', audit)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
