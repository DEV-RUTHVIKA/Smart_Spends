"""Flask app for SmartSpends prototype.
Endpoints:
 - / (GET) dashboard
 - /upload (POST) CSV upload
 - /predict (POST) single or batch JSON
 - /explain (POST) {id} or re-run explanation
 - /feedback (POST) submit corrected category
 - /insights (GET) generate monthly insights
 - /admin/categories (GET/POST) view/edit categories.json
"""
import os
import io
import json
import sqlite3
from datetime import datetime
from flask import Flask, request, render_template, jsonify, send_from_directory
import pandas as pd

from model.predict import Predictor

BASE = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE, 'data', 'smartspends.db')
CAT_PATH = os.path.join(BASE, 'config', 'categories.json')

app = Flask(__name__)
predictor = None


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    cur = conn.cursor()
    cur.executescript(
        open(os.path.join(BASE, 'db', 'schema.sql'), 'r', encoding='utf-8').read())
    conn.commit()
    conn.close()


def save_predictions(df: pd.DataFrame):
    # Clear previous transactions to show only latest upload
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM transactions')
    cur.execute('DELETE FROM feedback')
    ids = []
    upload_time = datetime.utcnow().isoformat()
    for _, row in df.iterrows():
        cur.execute(
            '''INSERT INTO transactions(date, merchant, description, amount, currency, predicted_category, confidence, explain_text, user_corrected_category, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (row.get('date'), row.get('merchant'), row.get('description'), float(row.get('amount') or 0), row.get('currency'), row.get(
                'predicted_category'), float(row.get('confidence') or 0), row.get('explain_text'), None, upload_time)
        )
        ids.append(cur.lastrowid)
    conn.commit()
    conn.close()
    return ids


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    global predictor
    if predictor is None:
        predictor = Predictor()
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'No file uploaded'}), 400
    try:
        content = f.read()
        filename = f.filename.lower()
        if not filename.endswith('.csv'):
            return jsonify({'error': 'Only CSV files are supported at this time. More formats coming soon!'}), 400
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        return jsonify({'error': 'Invalid CSV file', 'details': str(e)}), 400

    # Ensure required columns exist
    required_cols = ['merchant', 'description']
    for col in required_cols:
        if col not in df.columns:
            return jsonify({'error': f'Missing required column: {col}. Expected columns: date, merchant, description, amount, currency'}), 400

    df['text'] = df['merchant'].fillna('').astype(
        str) + ' ' + df['description'].fillna('').astype(str)
    res = predictor.predict_df(df, text_col='text')
    ids = save_predictions(res)
    res['id'] = ids
    # return rows and simple stats
    return jsonify({'rows': res.to_dict(orient='records')})


@app.route('/predict', methods=['POST'])
def predict_api():
    global predictor
    if predictor is None:
        predictor = Predictor()
    data = request.get_json() or {}
    # Accept either single item or list
    if isinstance(data, dict) and 'merchant' in data:
        text = (data.get('merchant', '') + ' ' +
                data.get('description', '')).lower()
        out = predictor.predict_row(text)
        return jsonify(out)
    elif isinstance(data, dict) and 'rows' in data:
        df = pd.DataFrame(data['rows'])
        df['text'] = df.get('merchant', '').fillna(
            '') + ' ' + df.get('description', '').fillna('')
        out = predictor.predict_df(df, text_col='text')
        return jsonify({'rows': out.to_dict(orient='records')})
    else:
        return jsonify({'error': 'Invalid payload'}), 400


@app.route('/explain', methods=['POST'])
def explain():
    payload = request.get_json() or {}
    tx_id = payload.get('id')
    if tx_id:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            'SELECT id, merchant, description, explain_text FROM transactions WHERE id = ?', (tx_id,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return jsonify({'error': 'not found'}), 404
        return jsonify({'id': row['id'], 'merchant': row['merchant'], 'description': row['description'], 'explain_text': row['explain_text']})
    else:
        return jsonify({'error': 'id required'}), 400


@app.route('/feedback', methods=['POST'])
def feedback():
    payload = request.get_json() or {}
    tx_id = payload.get('id')
    corrected = payload.get('corrected_category')
    if not tx_id or not corrected:
        return jsonify({'error': 'id and corrected_category required'}), 400
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'UPDATE transactions SET user_corrected_category = ? WHERE id = ?', (corrected, tx_id))
    cur.execute('INSERT INTO feedback(transaction_id, corrected_category, created_at) VALUES (?, ?, ?)',
                (tx_id, corrected, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})


@app.route('/insights', methods=['GET'])
def insights():
    try:
        # simple template-based insights: totals per category, top merchants
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            'SELECT date, merchant, amount, predicted_category, user_corrected_category FROM transactions')
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return jsonify({'insight': 'No transactions found. Upload a CSV to see insights!'}), 200
        # Convert sqlite Row objects to dict properly
        df = pd.DataFrame([{k: row[k] for k in row.keys()} for row in rows])
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df = df.dropna(subset=['date'])
        if len(df) == 0:
            return jsonify({'insight': 'No valid dates found in transactions.'}), 200
        df['month'] = df['date'].dt.to_period('M')
        recent_month = df['month'].max()
        recent_month_str = str(recent_month)
        cur_df = df[df['month'] == recent_month]
        if len(cur_df) == 0:
            return jsonify({'insight': 'No transactions in recent month.'}), 200
        totals = cur_df.groupby('predicted_category')[
            'amount'].sum().sort_values(ascending=False)
        top_cat = totals.index[0] if len(totals) > 0 else 'None'
        top_amt = float(totals.iloc[0]) if len(totals) > 0 else 0
        top_merchants = cur_df.groupby('merchant')['amount'].sum(
        ).abs().sort_values(ascending=False).head(3).index.tolist()
        total_spent = float(cur_df[cur_df['amount'] > 0]['amount'].sum())
        insight = f"In {recent_month_str}, you spent ${total_spent:.2f} total. Top category: {top_cat} (${abs(top_amt):.2f}). Top merchants: {', '.join(top_merchants)}."
        return jsonify({'insight': insight})
    except Exception as e:
        return jsonify({'insight': f'Error generating insights: {str(e)}'}), 200


@app.route('/admin/categories', methods=['GET', 'POST'])
def admin_categories():
    if request.method == 'GET':
        with open(CAT_PATH, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    else:
        payload = request.get_json() or {}
        with open(CAT_PATH, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2)
        # reload predictor
        global predictor
        predictor = Predictor()
        return jsonify({'status': 'ok'})


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--init-db', action='store_true',
                        help='Initialize sqlite DB')
    args = parser.parse_args()
    if args.init_db:
        init_db()
        print('DB initialized at', DB_PATH)
    else:
        # start server
        # ensure model exists
        try:
            predictor = Predictor()
        except Exception:
            print(
                'Model not found. Run python model/train_model.py first to create artifacts.')
        from waitress import serve
        print('Starting production server on http://127.0.0.1:5000')
        serve(app, host='127.0.0.1', port=5000, threads=4)
