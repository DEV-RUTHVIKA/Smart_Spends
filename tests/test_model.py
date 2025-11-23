import os
import pytest
import pandas as pd

from model.predict import Predictor


def test_predictor_loads():
    # smoke test: Predictor can be instantiated after training artifacts exist
    # If model files are missing, this test should be adapted by running training first.
    p = Predictor()
    assert hasattr(p, 'predict_row')


def test_batch_predict_sample():
    p = Predictor()
    df = pd.read_csv(os.path.join('data', 'sample_transactions.csv'))
    df['text'] = df['merchant'].fillna('') + ' ' + df['description'].fillna('')
    out = p.predict_df(df.head(5), text_col='text')
    assert 'predicted_category' in out.columns
