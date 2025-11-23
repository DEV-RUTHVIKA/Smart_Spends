#!/usr/bin/env bash
# Quick demo script (bash)
set -e
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt

python data/generate_sample.py --rows 1000
python app.py --init-db
python model/train_model.py
python app.py
