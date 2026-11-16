#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v python3.12 >/dev/null 2>&1; then
  echo "Once python.org uzerinden Python 3.12 universal2 kurun. README.md dosyasina bakin."
  exit 1
fi
python3.12 -c 'import platform; print("Python mimarisi:", platform.machine()); assert platform.machine() == "arm64", "M1 icin Terminal Rosetta olmadan calismali."'
if [ ! -x .venv/bin/python ]; then
  python3.12 -m venv .venv
fi
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python check_environment.py
echo "Kurulum tamamlandi. Acmak icin: bash start_mac.command"

