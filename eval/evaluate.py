"""Evaluation script for SmartSpends model.
Computes confusion matrix, per-class F1, macro F1 and saves images/metrics.
"""
import os
import json
import joblib
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, confusion_matrix

ROOT = os.path.dirname(os.path.dirname(__file__))
MODEL_DIR = os.path.join(ROOT, 'model')
EVAL_DIR = os.path.join(ROOT, 'eval')
DATA_PATH = os.path.join(ROOT, 'data', 'sample_transactions.csv')
CAT_PATH = os.path.join(ROOT, 'config', 'categories.json')

os.makedirs(EVAL_DIR, exist_ok=True)


def load():
    df = pd.read_csv(DATA_PATH)
    df['text'] = df.get('merchant', '').fillna('') + ' ' + \
        df.get('description', '').fillna('')
    return df


def label_with_keywords(df, categories_cfg):
    keywords = categories_cfg.get('keywords', {})

    def pick(text):
        for cat, kws in keywords.items():
            for kw in kws:
                if kw.lower() in text.lower():
                    return cat
        return 'Other'
    return df['text'].apply(pick)


def main():
    with open(CAT_PATH, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    df = load()
    y_true = label_with_keywords(df, cfg)
    vect = joblib.load(os.path.join(MODEL_DIR, 'vectorizer.pkl'))
    clf = joblib.load(os.path.join(MODEL_DIR, 'model.pkl'))
    Xv = vect.transform(df['text'])
    y_pred = clf.predict(Xv)
    report = classification_report(y_true, y_pred, output_dict=True)
    with open(os.path.join(EVAL_DIR, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    labels = list(report.keys())[:-3]
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    plt.figure(figsize=(8, 6))
    plt.imshow(cm, cmap='Blues')
    plt.xticks(range(len(labels)), labels, rotation=45, ha='right')
    plt.yticks(range(len(labels)), labels)
    plt.colorbar()
    plt.tight_layout()
    plt.savefig(os.path.join(EVAL_DIR, 'confusion_matrix.png'))
    print('Saved metrics and confusion matrix to eval/')


if __name__ == '__main__':
    main()
