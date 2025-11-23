"""Prediction utilities for SmartSpends.
Provides functions to load model/vectorizer and predict with confidence and explanations.
"""
import os
import json
import time
import joblib
import pandas as pd
from typing import Dict, Any

ROOT = os.path.dirname(os.path.dirname(__file__))
MODEL_DIR = os.path.join(ROOT, "model")
ART_MODEL = os.path.join(MODEL_DIR, 'model.pkl')
ART_VECT = os.path.join(MODEL_DIR, 'vectorizer.pkl')
CATEGORIES_PATH = os.path.join(ROOT, 'config', 'categories.json')


class Predictor:
    def __init__(self, model_path=ART_MODEL, vect_path=ART_VECT, categories_path=CATEGORIES_PATH):
        self.model = joblib.load(model_path)
        self.vect = joblib.load(vect_path)
        with open(categories_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
        self.keywords = cfg.get('keywords', {})
        self.categories = cfg.get('categories', [])

    def explain_by_keywords(self, text: str) -> str:
        t = (text or '').lower()
        for cat, kws in self.keywords.items():
            for kw in kws:
                if kw in t:
                    return f"Matched keyword '{kw}' -> {cat}"
        return "No keyword match"

    def predict_row(self, text: str) -> Dict[str, Any]:
        Xv = self.vect.transform([text])
        start = time.time()
        proba = None
        try:
            probs = self.model.predict_proba(Xv)[0]
            top_idx = int(probs.argmax())
            pred = self.model.classes_[top_idx]
            conf = float(probs[top_idx])
        except Exception:
            pred = str(self.model.predict(Xv)[0])
            conf = 0.0
        latency = time.time() - start
        explain = self.explain_by_keywords(text)
        return {"predicted_category": pred, "confidence": conf, "explain_text": explain, "latency_s": latency}

    def predict_df(self, df: pd.DataFrame, text_col='text') -> pd.DataFrame:
        texts = df[text_col].fillna('').astype(str).tolist()
        Xv = self.vect.transform(texts)
        start = time.time()
        try:
            probs = self.model.predict_proba(Xv)
            idxs = probs.argmax(axis=1)
            preds = [self.model.classes_[i] for i in idxs]
            confs = [float(probs[i, idxs[i]]) for i in range(len(idxs))]
        except Exception:
            preds = list(self.model.predict(Xv))
            confs = [0.0] * len(preds)
        elapsed = time.time() - start
        throughput = len(texts) / elapsed if elapsed > 0 else float('inf')
        explains = [self.explain_by_keywords(t) for t in texts]
        res = df.copy()
        res['predicted_category'] = preds
        res['confidence'] = confs
        res['explain_text'] = explains
        res['inference_latency_s'] = elapsed
        res['throughput_rows_per_s'] = throughput
        return res


def quick_demo():
    import pandas as pd
    demo = pd.read_csv(os.path.join(ROOT, 'data', 'sample_transactions.csv'))
    demo['text'] = demo['merchant'].fillna(
        '') + ' ' + demo['description'].fillna('')
    pred = Predictor()
    out = pred.predict_df(demo.head(20), text_col='text')
    print(out[['merchant', 'amount', 'predicted_category',
          'confidence', 'explain_text']].head())


if __name__ == '__main__':
    quick_demo()
