#!/usr/bin/env bash
set -euo pipefail

# Create and activate virtualenv, install dependencies, run script
PYTHON=${PYTHON:-python3}

if [ ! -d .venv ]; then
  $PYTHON -m venv .venv
fi

# shellcheck source=/dev/null
source .venv/bin/activate

python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements.txt

python runwikidata.py
