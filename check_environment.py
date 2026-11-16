"""Installation smoke check only: no fitting/tuning on the F1 test data."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
from pathlib import Path
import platform
import json
import importlib.metadata
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification, make_regression
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPClassifier
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "artifacts"
OUT.mkdir(exist_ok=True)
versions = {p: importlib.metadata.version(p) for p in (
    "numpy", "pandas", "scipy", "scikit-learn", "matplotlib", "joblib", "jupyterlab", "ipykernel")}
x, y = make_classification(n_samples=120, n_features=6, random_state=42)
model = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(8,),
    solver="lbfgs", max_iter=1000, random_state=42))
model.fit(x, y)
assert len(model.predict(x[:3])) == 3
xr, yr = make_regression(n_samples=120, n_features=6, random_state=42)
reg = RandomForestRegressor(n_estimators=8, n_jobs=1, random_state=42).fit(xr, yr)
assert np.isfinite(reg.predict(xr[:3])).all()
assert len(KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(x)) == 120
plt.plot([0, 1, 2], [0, 1, 4])
plt.savefig(OUT / "environment_check.png")
plt.close()
csv_path = ROOT / "data/processed/f1_laps_2018_2026.csv"
data_info = "Veri dosyasi henuz aktarilmamis."
if csv_path.exists():
    frame = pd.read_csv(csv_path, low_memory=False)
    assert frame.shape == (213132, 33), frame.shape
    assert not frame.duplicated(["race_id", "driver", "lap_number"]).any()
    data_info = {"rows": len(frame), "columns": len(frame.columns),
                 "memory_mb": round(frame.memory_usage(deep=True).sum() / 1024**2, 1)}
report = {"python": platform.python_version(), "platform": platform.platform(),
          "machine": platform.machine(), "packages": versions,
          "data": data_info, "smoke_check": "passed; synthetic data only"}
(OUT / "environment_check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))

