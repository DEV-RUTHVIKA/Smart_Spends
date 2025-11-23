import io
import json
from app import app


def test_index():
    client = app.test_client()
    resp = client.get('/')
    assert resp.status_code == 200


def test_upload_csv():
    client = app.test_client()
    data = 'date,merchant,description,amount,currency\n2025-11-01,TestShop,Test purchase,12.34,USD\n'
    resp = client.post('/upload', data={'file': (io.BytesIO(
        data.encode('utf-8')), 'test.csv')}, content_type='multipart/form-data')
    assert resp.status_code == 200
    body = json.loads(resp.get_data(as_text=True))
    assert 'rows' in body
