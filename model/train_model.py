"""Train TF-IDF + Logistic Regression model and save artifacts.
Saves: model/model.pkl, model/vectorizer.pkl, eval/confusion_matrix.png, eval/metrics.json
"""
import os
import json
import argparse
import joblib
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix

ROOT = os.path.dirname(os.path.dirname(__file__))
MODEL_DIR = os.path.join(ROOT, "model")
EVAL_DIR = os.path.join(ROOT, "eval")
DATA_PATH = os.path.join(ROOT, "data", "sample_transactions.csv")
CATEGORIES_PATH = os.path.join(ROOT, "config", "categories.json")

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(EVAL_DIR, exist_ok=True)


def load_data(path=DATA_PATH):
    df = pd.read_csv(path)
    # create text field
    df['text'] = (df.get('merchant', '').fillna('') + ' ' +
                  df.get('description', '').fillna('')).str.lower()
    return df


def label_with_keywords(df, categories_cfg):
    # If 'label' or 'category' present, use it; otherwise use keyword lookup
    if 'category' in df.columns:
        return df['category'].astype(str)
    if 'label' in df.columns:
        return df['label'].astype(str)
    keywords = categories_cfg.get('keywords', {})

    def pick(text):
        for cat, kws in keywords.items():
            for kw in kws:
                if kw.lower() in text:
                    return cat
        return 'Other'
    return df['text'].apply(pick)


def main(out_model=os.path.join(MODEL_DIR, 'model.pkl'), out_vect=os.path.join(MODEL_DIR, 'vectorizer.pkl')):
    df = load_data()
    with open(CATEGORIES_PATH, 'r', encoding='utf-8') as f:
        categories_cfg = json.load(f)

    y = label_with_keywords(df, categories_cfg)
    X = df['text']

    vect = TfidfVectorizer(ngram_range=(1, 2), max_features=5000)
    Xv = vect.fit_transform(X)

    X_train, X_test, y_train, y_test = train_test_split(
        Xv, y, test_size=0.2, random_state=42, stratify=y)

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_train, y_train)

    # metrics
    preds = clf.predict(X_test)
    report = classification_report(y_test, preds, output_dict=True)
    cm = confusion_matrix(y_test, preds, labels=list(report.keys())[:-3])

    # save
    joblib.dump(clf, out_model)
    joblib.dump(vect, out_vect)

    # save metrics and confusion matrix
    metrics_path = os.path.join(EVAL_DIR, 'metrics.json')
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)

    plt.figure(figsize=(8, 6))
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title('Confusion matrix')
    plt.colorbar()
    tick_marks = range(len(report.keys())-3)
    labels = list(report.keys())[:-3]
    plt.xticks(tick_marks, labels, rotation=45, ha='right')
    plt.yticks(tick_marks, labels)
    plt.tight_layout()
    plt.ylabel('True label')
    plt.xlabel('Predicted label')
    cm_path = os.path.join(EVAL_DIR, 'confusion_matrix.png')
    plt.savefig(cm_path, bbox_inches='tight')

    print('Training complete. Model and vectorizer saved.')
    print('Metrics written to', metrics_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--model-out', default=os.path.join(MODEL_DIR, 'model.pkl'))
    parser.add_argument(
        '--vect-out', default=os.path.join(MODEL_DIR, 'vectorizer.pkl'))
    args = parser.parse_args()
    main(out_model=args.model_out, out_vect=args.vect_out)
