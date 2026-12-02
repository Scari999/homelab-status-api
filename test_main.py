import httpx2
import main
from main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_status_ok(monkeypatch):
    fake_result = [
        {"metric": {"instance": "a:1"}, "value": [0, "1"]},
        {"metric": {"instance": "b:2"}, "value": [0, "0"]},
    ]
    monkeypatch.setattr(main, "query", lambda promql: fake_result)
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json() == {"targets": {"a:1": True, "b:2": False}}


def test_status_prometheus_down(monkeypatch):
    def fail(promql):
        raise httpx2.ConnectError("refused")

    monkeypatch.setattr(main, "query", fail)
    response = client.get("/status")
    assert response.status_code == 503
