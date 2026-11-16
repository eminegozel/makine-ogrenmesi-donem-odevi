#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=2
export OPENBLAS_NUM_THREADS=2
export VECLIB_MAXIMUM_THREADS=2
if [ ! -x .venv/bin/python ]; then
  echo "Once bash setup_mac.command komutunu calistirin."
  exit 1
fi
exec .venv/bin/python -m jupyterlab

