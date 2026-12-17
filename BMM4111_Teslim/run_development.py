"""Read-only schema. Fitting is implemented in nested_course."""
from pathlib import Path
import json
SPEC=json.loads((Path(__file__).resolve().parent/'data/tasks/feature_spec.json').read_bytes())
