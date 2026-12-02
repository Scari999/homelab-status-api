import httpx2
from fastapi.testclient import TestClient

import main
from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "python_info" in response.text


def test_request_counter():
    client.get("/health")
    response = client.get("/metrics")
    assert (
        'http_requests_total{method="GET",path="/health",status="200"}' in response.text
    )


def test_status_ok(monkeypatch):
    fake_up = [
        {"metric": {"instance": "a:1"}, "value": [0, "1"]},
        {"metric": {"instance": "b:2"}, "value": [0, "0"]},
    ]
    monkeypatch.setattr(main, "query", lambda promql: fake_up)
    monkeypatch.setattr(main, "query_value", lambda promql: 1.0)
    response = client.get("/status")
    assert response.status_code == 200
    assert response.json() == {
        "targets": {"a:1": True, "b:2": False},
        "memory_used_percent": 1.0,
        "disk_used_percent": 1.0,
        "cpu_temp_celsius": 1.0,
        "uptime_seconds": 1.0,
    }


def test_status_prometheus_down(monkeypatch):
    def fail(promql):
        raise httpx2.ConnectError("refused")

    monkeypatch.setattr(main, "query", fail)
    response = client.get("/status")
    assert response.status_code == 503
