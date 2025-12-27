from fastapi.testclient import TestClient
from scripts.web_helpful_assistant import api as app


def test_index_save_and_load(tmp_path, monkeypatch):
    client = TestClient(app)
    # save should succeed even if nothing indexed
    r = client.post('/index/save', data={'name': 'testidx'})
    assert r.status_code == 200
    body = r.json()
    assert body.get('saved') is True

    r2 = client.post('/index/load', data={'name': 'testidx'})
    assert r2.status_code == 200
    assert r2.json().get('loaded') in (True, False)


def test_documents_list_and_delete(tmp_path):
    client = TestClient(app)
    r = client.get('/documents/list')
    assert r.status_code == 200
    data = r.json()
    assert 'documents' in data

    # deleting a non-existent doc should return deleted=0
    r2 = client.post('/documents/delete', data={'doc_id': 'no-such-doc'})
    assert r2.status_code == 200
    assert r2.json().get('deleted') == 0
