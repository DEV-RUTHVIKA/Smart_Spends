# PowerShell demo script
Set-StrictMode -Version Latest
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -r requirements.txt

python data\generate_sample.py --rows 1000
python app.py --init-db
python model\train_model.py
python app.py
