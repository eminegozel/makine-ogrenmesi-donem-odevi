"""Load pinned result records."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'data/dynamic'
PRIOR_WEIGHT = 5.0  # provisional development setting, not chosen using final test


def load_results(manifest_path=None, raw_root=None):
    manifest = json.loads((manifest_path or ROOT / 'data/raw_results/source_manifest_2018_2025.json').read_text(encoding='utf-8'))
    rows = []
    for m in manifest:
        path = (raw_root / m['event'] / 'results.json') if raw_root else ROOT / 'data/raw_results' / str(m['season']) / m['event'] / 'results.json'
        blob = path.read_bytes()
        assert hashlib.sha256(blob).hexdigest() == m['sha256']
        race = json.loads(blob)['MRData']['RaceTable']['Races'][0]
        recovered = {r['driver_id']: r['code_from_lap_source'] for r in m.get('recovered_driver_codes', [])}
        for r in race['Results']:
            rows.append({'season': int(race['season']), 'race_date': race['date'],
                'race_id': f"{m['season']}_{m['event']}", 'driver': r['Driver'].get('code') or recovered[r['Driver']['driverId']],
                'driver_id': r['Driver']['driverId'], 'constructor_id': r['Constructor']['constructorId'],
                'circuit_id': race['Circuit']['circuitId'], 'grid': int(r['grid']),
                'result_order': int(r['position']), 'position_text': r.get('positionText'),
                'finish_status': r['status']})
    return pd.DataFrame(rows).sort_values(['race_date', 'race_id', 'driver_id']).reset_index(drop=True)


