# SmartSpends 2.0 — GenAI-Powered Financial Insights & Categorisation Assistant

Prototype SmartSpends 2.0 — local-first financial transaction categorisation, explainability, and insights.

Quick start (Linux / macOS / WSL):

```bash
# create venv and install
python -m venv .venv; .venv/bin/pip install -U pip
.venv/bin/pip install -r requirements.txt

# generate sample data, init DB, train model, start server
python data/generate_sample.py --rows 1000
python app.py --init-db
python model/train_model.py
python app.py

# open http://127.0.0.1:5000
```

Quick start (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\pip.exe install -U pip
.\.venv\Scripts\pip.exe install -r requirements.txt

python data\generate_sample.py --rows 1000
python app.py --init-db
python model\train_model.py
python app.py

# open http://127.0.0.1:5000
```

What is included:
- Flask web UI with upload, prediction, explanation, feedback, insights, and admin category editor.
- TF-IDF vectorizer + Logistic Regression training pipeline (`model/train_model.py`).
- Keyword-based explainability + optional SHAP integration (documented). 
- SQLite persistence for transactions, predictions, and feedback.
- Evaluation script `eval/evaluate.py` that outputs `confusion_matrix.png` and `metrics.json`.
- Sample data generator at `data/generate_sample.py` and `data/sample_transactions.csv`.

See `demo_recording_instructions.txt` for how to demo for judges.
